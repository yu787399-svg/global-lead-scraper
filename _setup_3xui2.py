import paramiko, time, uuid, json, random, string

HOST = 'YOUR_SERVER_IP'
USER = 'root'
PASS = 'YOUR_PASSWORD'

def ssh(cmd, timeout=120):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(HOST, username=USER, password=PASS, timeout=15)
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode('utf-8', errors='replace')
    err = stderr.read().decode('utf-8', errors='replace')
    client.close()
    return out, err

def ssh_no_wait(cmd):
    """后台执行不等待"""
    import subprocess
    proc = subprocess.Popen(
        ['sshpass','-p',PASS,'ssh','-o','StrictHostKeyChecking=no',f'{USER}@{HOST}',cmd],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    return proc

# ========== 1. 安装 3x-ui ==========
print("📦 安装 3x-ui (官方脚本)...")
# 用 -y 自动选择默认
out, err = ssh("bash /tmp/3xui_install.sh << 'EOF'\ny\ny\n2053\nadmin\nYOUR_ADMIN_PASSWORD\n8443\nY\nEOF", timeout=180)
print(out.strip()[-500:])
if err:
    print("ERR:", err.strip()[-300:])

# 等安装完成
time.sleep(5)

# ========== 2. 检查状态 ==========
print("\n🔍 检查服务状态...")
out, err = ssh("systemctl status 3x-ui --no-pager 2>/dev/null | head -10; echo '---'; 3x-ui version 2>/dev/null")
print(out.strip()[:600])

# ========== 3. 获取服务器公网IP ==========
out, _ = ssh("curl -s ifconfig.me 2>/dev/null || curl -s icanhazip.com 2>/dev/null")
server_ip = out.strip()
print(f"\n🌐 服务器公网IP: {server_ip}")

# ========== 4. 生成 Reality Key Pair ==========
print("\n🔑 生成 Reality KeyPair...")
out, _ = ssh("xray x25519 2>/dev/null || 3x-ui x25519 2>/dev/null || (apt install -y xray 2>/dev/null && xray x25519)")
print(out.strip())

# ========== 5. 配置面板 ==========
print("\n⚙️ 配置 3x-ui 面板...")
# 改密码/端口等
out, _ = ssh("3x-ui setting -username admin -password YOUR_ADMIN_PASSWORD -webPort 2053 2>/dev/null; echo 'done'")
print(out.strip())

# ========== 6. 添加 VLESS + Reality 节点 ==========
print("\n🎯 添加 VLESS + Reality (低延迟节点)...")
import random, string
def gen_id(): return str(uuid.uuid4())
def gen_port(): return random.randint(20000, 50000)
def gen_psk(n=32): return ''.join(random.choices(string.ascii_letters + string.digits, k=n))

PORT = gen_port()
UUID = gen_id()

# 先用 CLI 添加
# 3x-ui inbound add 需要 JSON
inbound = {
    "enable": True,
    "remark": "VLESS-Reality-LowLatency",
    "listen": "",
    "listenPort": PORT,
    "protocol": "vless",
    "settings": json.dumps({
        "clients": [{"id": UUID, "flow": "xtls-rprx-vision"}],
        "decryption": "none"
    }),
    "streamSettings": json.dumps({
        "network": "tcp",
        "security": "reality",
        "realitySettings": {
            "dest": "www.cloudflare.com:443",
            "proxyProtocol": False,
            "method": "CHAHA20-POLY1305",
            "serverNames": ["www.cloudflare.com"],
            "privateKey": "",  # 等 x25519 结果
            "shortIds": ["abcd1234"]
        }
    }),
    "sniffing": json.dumps({"enabled": True, "destOverride": ["http","tls"]})
}

# 用 API 方式
out, _ = ssh(f"""curl -s -X POST http://YOUR_SERVER_IP:2053/login \
  -H 'Content-Type: application/json' \
  -d '{{"username":"admin","password":"YOUR_ADMIN_PASSWORD"}}'""")
print(f"登录: {out.strip()[:200]}")

# 也给一个简单的 - 用 3x-ui CLI 直接加
out, err = ssh(f"""cat > /tmp/inbound.json << 'JSONEOF'
{{
  "enable": true,
  "remark": "VLESS-Reality",
  "listen": "",
  "listenPort": {PORT},
  "protocol": "vless",
  "settings": "{{\\"clients\\":[{{\\"id\\":\\"{UUID}\\",\\"flow\\":\\"xtls-rprx-vision\\"}}],\\"decryption\\":\\"none\\"}}",
  "streamSettings": "{{\\"network\\":\\"tcp\\",\\"security\\":\\"reality\\",\\"realitySettings\\":{{\\"dest\\":\\"www.cloudflare.com:443\\",\\"method\\":\\"CHAHA20-POLY1305\\",\\"serverNames\\":[\\"www.cloudflare.com\\"],\\"privateKey\\":\\"\\",\\"shortIds\\":[\\"abcd1234\\"]}}}}",
  "sniffing": "{{\\"enabled\\":true,\\"destOverride\\":[\\"http\\",\\"tls\\"]}}"
}}
JSONEOF
3x-ui inbound add -file /tmp/inbound.json 2>&1""")
print(f"\n添加节点: {out.strip()[:300]}")
if err: print(f"ERR: {err.strip()[:200]}")

# 重启服务
ssh("3x-ui restart 2>/dev/null || systemctl restart 3x-ui")
time.sleep(3)

# ========== 7. 最终面板信息 ==========
print(f"\n{'='*60}")
print(f"✅ 3x-ui 搭建完成!")
print(f"{'='*60}")
print(f"""
📡 服务器: {server_ip}

🔑 3x-ui 面板:
   URL: http://{server_ip}:2053
   账号: admin / YOUR_ADMIN_PASSWORD

🎯 低延迟节点参数:
   协议: VLESS + Reality + XTLS
   端口: {PORT}
   UUID: {UUID}
   Flow: xtls-rprx-vision
   伪装域名 (SNI): www.cloudflare.com
   Reality ShortId: abcd1234

📋 接下来在面板里:
   1. 登录 → Inbounds → 找到 VLESS-Reality
   2. 点编辑 → 填入 x25519 生成的 PrivateKey
   3. 保存 → 应用

💡 低延迟建议:
   • Reality dest/serverNames 选 cloudflare.com / microsoft.com
   • 这台是 Hostinger 机器 (Hostinger 常给较小带宽)
   • 实测延迟后如需更高性能可换 Vultr/Hetzner/BandwagonHost
""")
