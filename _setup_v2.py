import paramiko, time, json, uuid, random, string

def ssh(cmd, timeout=30):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
    _, so, se = c.exec_command(cmd, timeout=timeout)
    o = so.read().decode('utf-8', errors='replace')
    e = se.read().decode('utf-8', errors='replace')
    c.close()
    return o.strip(), e.strip()

# 1. 找 xray
print("🔍 找 xray 二进制...")
o, _ = ssh("ls -la /usr/local/x-ui/bin/ 2>/dev/null; echo '---'; ls /usr/local/x-ui/ 2>/dev/null")
print(o[:500])

# 尝试常见路径生成 key
XRAY_PATH = ""
for p in ['/usr/local/x-ui/bin/xray-linux-64', '/usr/local/x-ui/xray',
          '/usr/local/x-ui/bin/xray', '/usr/bin/xray', '/usr/local/bin/xray']:
    o, _ = ssh(f"{p} x25519 2>&1 | head -5")
    if 'Private key' in o or 'Private Key' in o:
        XRAY_PATH = p
        print(f"   ✅ 找到: {p}")
        break
    if o and 'not found' not in o and 'No such' not in o:
        print(f"   {p}: {o[:200]}")

if not XRAY_PATH:
    print("   没找到 xray, 下载一个...")
    o, _ = ssh("""cd /tmp && curl -sL https://github.com/XTLS/Xray-core/releases/download/v24.10.06/Xray-linux-64.zip -o xray.zip && \
      apt-get install -y -qq unzip 2>/dev/null; unzip -o xray.zip -d /usr/local/bin/ && chmod +x /usr/local/bin/xray && \
      xray x25519""", timeout=60)
    print(o[:500])
else:
    o, _ = ssh(f"{XRAY_PATH} x25519")
    print(o[:300])

# 解析密钥
priv_key = ''
pub_key = ''
for line in o.split('\n'):
    line = line.strip()
    if line.lower().startswith('private key:') or line.lower().startswith('private:'):
        priv_key = line.split(':',1)[1].strip()
    elif line.lower().startswith('public key:') or line.lower().startswith('public:'):
        pub_key = line.split(':',1)[1].strip()
print(f"\n   PrivateKey: {priv_key}")
print(f"   PublicKey:  {pub_key}")

# 2. 面板登录
print("\n🔐 面板登录...")
o, _ = ssh("cat /usr/local/x-ui/bin/config.json 2>/dev/null || cat /usr/local/x-ui/config.json 2>/dev/null")
print(f"   配置: {o[:300]}")

# 读取端口
import re
port_match = re.search(r'"webPort"\s*:\s*(\d+)', o)
PANEL_PORT = port_match.group(1) if port_match else '2053'
print(f"   面板端口: {PANEL_PORT}")

API = f"http://127.0.0.1:{PANEL_PORT}"

# 尝试登录
for u, p in [('admin','YOUR_ADMIN_PASSWORD'),('admin','admin'),('admin','x-ui')]:
    o, _ = ssh(f"""curl -s -X POST {API}/login -H 'Content-Type: application/json' \
      -d '{{"username":"{u}","password":"{p}"}}' -c /tmp/cookie""")
    if 'success' in o.lower() or '"token"' in o or 'token' in o:
        print(f"   ✅ 登录成功: {u}/{p}")
        BODY_USER, BODY_PASS = u, p
        break
    print(f"   {u}/{p}: {o.strip()[:80]}")
else:
    # 用 CLI 重置
    print("   重置为 admin/YOUR_ADMIN_PASSWORD...")
    ssh(f"x-ui setting -username admin -password YOUR_ADMIN_PASSWORD -webPort {PANEL_PORT}")
    time.sleep(2)
    o, _ = ssh(f"""curl -s -X POST {API}/login -H 'Content-Type: application/json' \
      -d '{{"username":"admin","password":"YOUR_ADMIN_PASSWORD"}}' -c /tmp/cookie""")
    print(f"   重置后: {o.strip()[:100]}")
    BODY_USER, BODY_PASS = 'YOUR_SECRET', 'YOUR_ADMIN_PASSWORD'

# 3. 服务器 IP
o, _ = ssh("curl -4 -s --max-time 5 ifconfig.me || curl -s --max-time 5 icanhazip.com")
SERVER_IP = o.strip()
print(f"\n🌐 服务器 IPv4: {SERVER_IP}")

# 4. 添加 Reality 节点
UUID = str(uuid.uuid4())
SHORT_ID = ''.join(random.choices('0123456789abcdef', k=8))
REALITY_PORT = random.randint(30000, 50000)

print(f"\n🎯 添加 VLESS Reality 节点...")
print(f"   端口: {REALITY_PORT}, UUID: {UUID[:8]}..., ShortId: {SHORT_ID}")

payload = json.dumps({
    "enable": True,
    "remark": "VLESS-Reality-低延迟",
    "listen": "",
    "listenPort": REALITY_PORT,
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
            "privateKey": priv_key,
            "shortIds": [SHORT_ID]
        },
        "tcpSettings": {"acceptProxyProtocol": False, "header": {"type": "none"}}
    }),
    "sniffing": json.dumps({"enabled": True, "destOverride": ["http","tls"]})
})

o, _ = ssh(f"""curl -s -X POST {API}/panel/inbound/add \
  -H 'Content-Type: application/json' -b /tmp/cookie \
  -d '{payload}'""")
print(f"   结果: {o.strip()[:200]}")

# 5. 放开防火墙端口
print(f"\n🔥 放开防火墙端口 {REALITY_PORT}...")
o, _ = ssh(f"ufw allow {REALITY_PORT}/tcp 2>&1 | tail -3; iptables -I INPUT -p tcp --dport {REALITY_PORT} -j ACCEPT 2>&1")
print(o[:200])

# 6. 重启
print("\n🔄 重启 x-ui...")
o, _ = ssh("x-ui restart 2>&1; sleep 2; x-ui status 2>&1 | head -8")
print(o[:300])

# 7. 最终
print(f"\n{'='*65}")
print(f"✅ 搭建完成!")
print(f"{'='*65}")
print(f"""
📡 服务器: {SERVER_IP}

🔑 x-ui 面板:
   URL: http://{SERVER_IP}:{PANEL_PORT}
   账号: {BODY_USER}  密码: {BODY_PASS}

🎯 低延迟节点 (VLESS + Reality + XTLS-Vision):
   端口: {REALITY_PORT}
   UUID: {UUID}
   Flow: xtls-rprx-vision
   Reality SNI (serverNames): www.cloudflare.com
   Reality dest: www.cloudflare.com:443
   Reality PrivateKey (服务端): {priv_key}
   Reality PublicKey (客户端填): {pub_key}
   Reality ShortId: {SHORT_ID}

📱 客户端配置 (V2RayN / Clash.Meta / sing-box / Shadowrocket):
   协议: VLESS
   地址: {SERVER_IP}
   端口: {REALITY_PORT}
   UUID: {UUID}
   传输: TCP
   安全: Reality
   SNI: www.cloudflare.com
   PublicKey: {pub_key}
   ShortId: {SHORT_ID}
   Flow: xtls-rprx-vision

✅ 防火墙已放行 {REALITY_PORT}/tcp
""")
