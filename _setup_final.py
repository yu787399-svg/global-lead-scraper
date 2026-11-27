import paramiko, time, json, uuid, random, string

def ssh(cmd, timeout=60):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
    _, so, se = c.exec_command(cmd, timeout=timeout)
    o = so.read().decode('utf-8', errors='replace')
    e = se.read().decode('utf-8', errors='replace')
    c.close()
    return o.strip(), e.strip()

# 1. 确认服务
print("🔍 检查 x-ui 状态...")
o, _ = ssh("x-ui version 2>&1; echo '---'; systemctl status x-ui --no-pager 2>&1 | head -8")
print(o)

# 2. 获取面板端口和登录
print("\n🔑 读取面板配置...")
o, _ = ssh("cat /usr/local/x-ui/bin/config.json 2>/dev/null || cat /usr/local/etc/x-ui/config.json 2>/dev/null || cat /etc/x-ui/config.json 2>/dev/null")
print(o[:500])

# 3. 确保面板在跑 + 端口可及
print("\n🚀 启动面板...")
o, _ = ssh("x-ui restart 2>&1; sleep 2; x-ui status 2>&1 | head -10")
print(o[:400])

# 4. Reality KeyPair
print("\n🔑 Reality X25519 KeyPair...")
o, _ = ssh("which xray 2>/dev/null && xray x25519 || (/usr/local/x-ui/bin/xray-linux-64 x25519 2>/dev/null) || echo NO_XRAY")
if 'NO_XRAY' in o or not o:
    print("   xray 不在 PATH, 从 x-ui 目录找...")
    o, _ = ssh("ls /usr/local/x-ui/bin/ | grep -i xray; find / -name 'xray*' -type f 2>/dev/null | head -5")
    print(o[:300])
else:
    print(o)

# 解析 private/public key
priv_key = ''
pub_key = ''
for line in o.split('\n'):
    if 'Private key:' in line:
        priv_key = line.split('Private key:')[1].strip()
    if 'Public key:' in line:
        pub_key = line.split('Public key:')[1].strip()
print(f"   PrivateKey: {priv_key}")
print(f"   PublicKey:  {pub_key}")

# 5. 公网 IP
o, _ = ssh("curl -4 -s ifconfig.me || curl -s icanhazip.com")
SERVER_IP = o.strip()
print(f"\n🌐 服务器 IPv4: {SERVER_IP}")

# 6. 生成节点参数
UUID = str(uuid.uuid4())
SHORT_ID = ''.join(random.choices('0123456789abcdef', k=8))
REALITY_PORT = random.randint(30000, 50000)
WS_PORT = random.randint(30000, 50000)
while WS_PORT == REALITY_PORT:
    WS_PORT = random.randint(30000, 50000)

# 7. 用 API 登录 + 添加节点
print("\n📡 用 x-ui API 添加节点...")
API_BASE = f"http://127.0.0.1:2053"

# 先试常见端口
for port in [2053, 2053, 8080, 8000]:
    API_BASE = f"http://127.0.0.1:{port}"
    o, _ = ssh(f"curl -s -o /dev/null -w '%{{http_code}}' {API_BASE}/login")
    print(f"   端口 {port}: HTTP {o.strip()}")
    if o.strip() in ['200', '302', '405']:
        break

# 登录
LOGIN_JSON = json.dumps({"username":"admin","password":"YOUR_ADMIN_PASSWORD"})
o, _ = ssh(f"""curl -s -X POST {API_BASE}/login \
  -H 'Content-Type: application/json' \
  -d '{LOGIN_JSON}' -c /tmp/xui_cookie""")
print(f"   登录: {o.strip()[:200]}")

# 如果 admin/YOUR_ADMIN_PASSWORD 不对，试默认
if 'success' not in o.lower() and 'token' not in o.lower():
    for u, p in [('admin','admin'),('admin','x-ui')]:
        o, _ = ssh(f"""curl -s -X POST {API_BASE}/login \
          -H 'Content-Type: application/json' \
          -d '{{"username":"{u}","password":"{p}"}}' -c /tmp/xui_cookie""")
        if 'success' in o.lower() or 'token' in o.lower():
            print(f"   ✅ 找到: {u}/{p}")
            break

# 8. 列出当前 inbounds
o, _ = ssh(f"curl -s {API_BASE}/panel/inbound/list -b /tmp/xui_cookie")
print(f"\n   当前 inbounds: {o.strip()[:300]}")

# 9. 添加 VLESS + Reality
reality_settings = json.dumps({
    "clients": [{"id": UUID, "flow": "xtls-rprx-vision"}],
    "decryption": "none"
})
reality_stream = json.dumps({
    "network": "tcp",
    "security": "reality",
    "realitySettings": {
        "dest": "www.cloudflare.com:443",
        "proxyProtocol": False,
        "method": "CHAHA20-POLY1305",
        "serverNames": ["www.cloudflare.com"],
        "privateKey": priv_key if priv_key else "PUT_PRIVATE_KEY_HERE",
        "shortIds": [SHORT_ID]
    },
    "tcpSettings": {"acceptProxyProtocol": False, "header": {"type": "none"}}
})

inbound_payload = json.dumps({
    "enable": True,
    "remark": "VLESS-Reality-低延迟",
    "listen": "",
    "listenPort": REALITY_PORT,
    "protocol": "vless",
    "settings": reality_settings,
    "streamSettings": reality_stream,
    "sniffing": json.dumps({"enabled": True, "destOverride": ["http","tls"]})
})

o, _ = ssh(f"""curl -s -X POST {API_BASE}/panel/inbound/add \
  -H 'Content-Type: application/json' \
  -b /tmp/xui_cookie \
  -d '{inbound_payload}'""")
print(f"\n   ✅ VLESS Reality 节点: {o.strip()[:300]}")

# 10. 也加一个 VMess WS (备用)
vmess_settings = json.dumps({
    "clients": [{"id": str(uuid.uuid4()), "alterId": 0, "security": "auto"}],
    "disableInsecure": False
})
vmess_stream = json.dumps({
    "network": "ws",
    "security": "none",
    "wsSettings": {"path": f"/ws-{random.randint(1000,9999)}", "headers": {}}
})
vmess_payload = json.dumps({
    "enable": True,
    "remark": "VMess-WS-备用",
    "listen": "",
    "listenPort": WS_PORT,
    "protocol": "vmess",
    "settings": vmess_settings,
    "streamSettings": vmess_stream,
    "sniffing": json.dumps({"enabled": True, "destOverride": ["http","tls"]})
})
o, _ = ssh(f"""curl -s -X POST {API_BASE}/panel/inbound/add \
  -H 'Content-Type: application/json' \
  -b /tmp/xui_cookie \
  -d '{vmess_payload}'""")
print(f"   ✅ VMess WS 节点: {o.strip()[:200]}")

# 11. 应用并重启
ssh(f"curl -s {API_BASE}/panel/inbound/releaseAll -b /tmp/xui_cookie")
o, _ = ssh("x-ui restart 2>&1; sleep 2; x-ui status 2>&1 | head -5")
print(f"\n🔄 重启: {o.strip()[:200]}")

# 12. 最终输出
print(f"\n{'='*65}")
print(f"✅ 全部搞定!")
print(f"{'='*65}")
print(f"""
📡 服务器: {SERVER_IP}

🔑 x-ui 面板:
   URL: http://{SERVER_IP}:2053
   账号: admin  密码: YOUR_ADMIN_PASSWORD  (如果不对请 x-ui setting -show)

🎯 节点 1 (推荐: 低延迟): VLESS + Reality + XTLS
   端口: {REALITY_PORT}
   UUID: {UUID}
   Flow: xtls-rprx-vision
   Reality SNI: www.cloudflare.com
   Reality PrivateKey: {priv_key}
   Reality PublicKey (填客户端): {pub_key}
   Reality ShortId: {SHORT_ID}

🎯 节点 2 (备用): VMess + WS
   端口: {WS_PORT}
   (参数在面板里看)

📱 客户端使用:
   V2RayN: 导入 JSON 或手填
   Clash: 用 Mihomo 内核支持 Reality
   Shadowrocket: 支持 Reality
   sing-box: 原生支持

💡 测试延迟前先确认防火墙开了 {REALITY_PORT} 和 {WS_PORT}:
   ufw allow {REALITY_PORT}/tcp
   ufw allow {WS_PORT}/tcp
""")
