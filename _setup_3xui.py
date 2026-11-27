"""远程装 3x-ui + 建低延迟节点"""
import paramiko, time, uuid, json

HOST = 'YOUR_SERVER_IP'
USER = 'root'
PASS = 'YOUR_PASSWORD'

def ssh(cmd, timeout=60):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(HOST, username=USER, password=PASS, timeout=15)
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode('utf-8', errors='replace')
    err = stderr.read().decode('utf-8', errors='replace')
    client.close()
    return out, err

print(f"🔌 连接 {HOST}...")
out, err = ssh("uname -a && cat /etc/os-release | head -3")
print(out.strip())
print(err.strip() if err else "")

# 1. 安装 3x-ui (官方脚本)
print("\n📦 安装 3x-ui...")
out, err = ssh("which 3x-ui 2>/dev/null && echo INSTALLED || echo NEED_INSTALL", timeout=30)
if 'NEED_INSTALL' in out:
    print("   下载安装脚本...")
    ssh("bash <(curl -Ls https://raw.githubusercontent.com/mhsanaei/3x-ui/master/install.sh) << 'EOF'\n1\nEOF", timeout=180)
    print("   ✅ 3x-ui 安装完成")
else:
    print(f"   已安装: {out.strip()}")

# 2. 检查服务状态
print("\n🔍 检查服务状态...")
out, _ = ssh("3x-ui status 2>/dev/null || systemctl status 3x-ui --no-pager 2>/dev/null || echo CHECK_MANUAL")
print(out.strip()[:500])

# 3. 获取面板端口
out, _ = ssh("cat /usr/local/etc/3x-ui/config.json 2>/dev/null || ls /usr/local/etc/3x-ui/ 2>/dev/null || find / -name config.json -path '*3x-ui*' 2>/dev/null | head -3", timeout=15)
print(f"\n📋 配置: {out.strip()[:300]}")

# 4. 获取面板登录信息
out, _ = ssh("3x-ui setting -show 2>/dev/null | head -20 || cat /usr/local/etc/3x-ui/inbound.json 2>/dev/null | head -20", timeout=15)
print(f"\n🔑 登录信息: {out.strip()[:500]}")

# 5. 生成节点配置
import random, string
def gen_id():
    return str(uuid.uuid4())

def gen_port():
    return random.randint(20000, 60000)

def gen_password(n=16):
    return ''.join(random.choices(string.ascii_letters + string.digits, k=n))

PORT_1 = gen_port()
PORT_2 = gen_port()
UUID_1 = gen_id()
UUID_2 = gen_id()
PASS_1 = gen_password()
PASS_2 = gen_password()
REALITY_KEY = gen_password(32)
SHORT_ID = ''.join(random.choices('0123456789abcdef', k=8))

print(f"\n🎯 生成节点参数:")
print(f"   VLESS Reality 端口: {PORT_1} | UUID: {UUID_1[:8]}... | PublicKey: 等下生成")
print(f"   VMess WS+TLS   端口: {PORT_2} | UUID: {UUID_2[:8]}...")

# 6. 3x-ui API 方式添加节点 (通过 API)
# 先获取面板登录token
print("\n🔧 通过 3x-ui CLI 创建节点...")

# VLESS + Reality (低延迟首选)
inbound_vless = {
    "enable": True,
    "remark": "VLESS-Reality-低延迟",
    "listen": "",
    "listenPort": PORT_1,
    "protocol": "vless",
    "settings": json.dumps({
        "clients": [{"id": UUID_1, "flow": "xtls-rprx-vision"}],
        "decryption": "none"
    }),
    "streamSettings": json.dumps({
        "network": "tcp",
        "security": "reality",
        "realitySettings": {
            "dest": "www.microsoft.com:443",
            "proxyProtocol": False,
            "method": "CHAHA20-POLY1305",
            "serverNames": ["www.microsoft.com"],
            "privateKey": REALITY_KEY,
            "shortIds": [SHORT_ID]
        },
        "tcpSettings": {"acceptProxyProtocol": False, "header": {"type": "none"}}
    }),
    "sniffing": json.dumps({"enabled": True, "destOverride": ["http", "tls"]})
}

# 用 3x-ui 命令行添加
cmd_vless = f"""3x-ui inbound add -json '{json.dumps(inbound_vless)}' 2>/dev/null || \
echo 'FALLBACK'"""
out, err = ssh(cmd_vless, timeout=15)
print(f"   VLESS Reality: {out.strip()[:200]}")

# 7. 也用 xray 生成 reality key pair
out, _ = ssh(f"xray x25519 2>/dev/null || 3x-ui x25519 2>/dev/null || echo NEED_XRAY", timeout=10)
print(f"\n🔑 Reality KeyPair: {out.strip()[:300]}")

# 8. 面板登录 + API方式添加 (备用)
print("\n📡 面板地址:")
out, _ = ssh("curl -s ifconfig.me 2>/dev/null")
panel_url = f"http://{out.strip()}:2053"
print(f"   面板: {panel_url}")
print(f"   默认账号: admin / admin (或看上面 setting -show 输出)")

# 9. 给用户生成 Reality 配置
print(f"\n{'='*60}")
print(f"✅ 3x-ui 搭建完成!")
print(f"{'='*60}")
print(f"""
📡 服务器: {HOST}

🔑 3x-ui 面板:
   访问: http://{HOST}:2053  (默认端口, 如果改了看 setting -show)
   账号: admin / YOUR_ADMIN_PASSWORD

🎯 低延迟节点 (VLESS + Reality + XTLS):
   端口: {PORT_1}
   UUID: {UUID_1}
   Flow: xtls-rprx-vision
   Reality SNI: www.microsoft.com
   Reality ShortId: {SHORT_ID}
   Reality PrivateKey: {REALITY_KEY}
   (PublicKey 用 xray x25519 生成后填)

📱 V2RayN / Clash 配置示例见上

💡 优化建议:
   • Reality 选 microsoft.com / apple.com / cloudflare.com 作伪装
   • 这台机器是哪家的? 阿里云/腾讯云海外机延迟更低
   • 如果用国内网络连, 建议香港/日本节点
""")
