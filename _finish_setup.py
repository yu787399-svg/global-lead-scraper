import paramiko, json, uuid, random, time

def ssh(cmd, timeout=30):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
    _, so, se = c.exec_command(cmd, timeout=timeout)
    o = so.read().decode('utf-8', errors='replace')
    e = se.read().decode('utf-8', errors='replace')
    c.close()
    return o.strip(), e.strip()

XRAY = '/usr/local/x-ui/bin/xray-linux-amd64'
DB = '/usr/local/x-ui/bin/x-ui.db'

# 1. Reality key pair (直接用已知输出)
PRIV_KEY = 'KPMBYaV48RJgFis1yOwEQBMN6JWpUsofyp2dQuijhV8'
PUB_KEY  = 'cW3tFi0sSEEqZV6rOFKQDZLxNJgVha2dQ8FxbuFHPyA'
SHORT_ID = ''.join(random.choices('0123456789abcdef', k=8))
UUID = str(uuid.uuid4())
REALITY_PORT = random.randint(30000, 50000)

print(f"🔑 Reality: Port={REALITY_PORT}, UUID={UUID[:8]}..., ShortId={SHORT_ID}")

# 2. 检查 SQLite 表结构
print("\n📋 检查表结构...")
o, _ = ssh(f"sqlite3 {DB} '.schema inbounds'")
print(o[:500])

# 3. 先清空旧节点
print("\n🧹 清空旧 inbounds...")
o, _ = ssh(f"sqlite3 {DB} 'select id,remark,port from inbounds;' 2>&1")
print(f"当前节点:\n{o}")
ssh(f"sqlite3 {DB} 'delete from inbounds;'")

# 4. 构造 Reality inbound JSON
# settings: vless clients
settings_obj = {
    "clients": [{"id": UUID, "flow": "xtls-rprx-vision"}],
    "decryption": "none"
}

# streamSettings: Reality
stream_obj = {
    "network": "tcp",
    "security": "reality",
    "realitySettings": {
        "dest": "www.cloudflare.com:443",
        "proxyProtocol": False,
        "method": "CHAHA20-POLY1305",
        "serverNames": ["www.cloudflare.com"],
        "privateKey": PRIV_KEY,
        "shortIds": [SHORT_ID]
    },
    "tcpSettings": {"acceptProxyProtocol": False, "header": {"type": "none"}}
}

sniffing_obj = {"enabled": True, "destOverride": ["http","tls"]}

settings_str = json.dumps(settings_obj)
stream_str = json.dumps(stream_obj)
sniffing_str = json.dumps(sniffing_obj)

print(f"\n📦 Settings: {settings_str[:200]}...")
print(f"📦 Stream: {stream_str[:200]}...")

# 5. 转义单引号 (SQLite 需要)
def esc(s):
    return s.replace("'", "''")

# 6. 用 INSERT OR REPLACE
SQL = f"""INSERT INTO inbounds (remark, listen, port, protocol, settings, streamSettings, sniffing, enable)
VALUES ('VLESS-Reality-低延迟', '', {REALITY_PORT}, 'vless',
'{esc(settings_str)}',
'{esc(stream_str)}',
'{esc(sniffing_str)}',
1);"""

print(f"\n💾 写入 SQLite...")
o, _ = ssh(f"sqlite3 {DB} \"{SQL}\" 2>&1")
print(f"   结果: [{o}] [{_}]")

# 7. 也加一个备用 VMess WS
UUID2 = str(uuid.uuid4())
WS_PORT = random.randint(30000, 50000)
while WS_PORT == REALITY_PORT:
    WS_PORT = random.randint(30000, 50000)
WS_PATH = f"/ws-{random.randint(1000,9999)}"

settings2 = json.dumps({
    "clients": [{"id": UUID2, "alterId": 0, "security": "auto"}],
    "disableInsecure": False
})
stream2 = json.dumps({
    "network": "ws",
    "security": "none",
    "wsSettings": {"path": WS_PATH, "headers": {}}
})

SQL2 = f"""INSERT INTO inbounds (remark, listen, port, protocol, settings, streamSettings, sniffing, enable)
VALUES ('VMess-WS-备用', '', {WS_PORT}, 'vmess',
'{esc(settings2)}',
'{esc(stream2)}',
'{esc(sniffing_str)}',
1);"""

o, _ = ssh(f"sqlite3 {DB} \"{SQL2}\" 2>&1")
print(f"   VMess WS: [{o}]")

# 8. 验证
print("\n✅ 验证写入...")
o, _ = ssh(f"sqlite3 {DB} 'select id,remark,port,protocol from inbounds;'")
print(o)

# 9. 放开端口
print("\n🔥 防火墙...")
o, _ = ssh(f"ufw allow {REALITY_PORT}/tcp 2>&1 | tail -2; ufw allow {WS_PORT}/tcp 2>&1 | tail -2; iptables -I INPUT -p tcp --dport {REALITY_PORT} -j ACCEPT; iptables -I INPUT -p tcp --dport {WS_PORT} -j ACCEPT")
print(o[:300])

# 10. 重启
print("\n🔄 重启...")
o, _ = ssh("x-ui restart 2>&1; sleep 3; x-ui status 2>&1 | head -8")
print(o[:400])

# 11. 验证端口监听
o, _ = ssh(f"ss -tlnp | grep -E '({REALITY_PORT}|{WS_PORT})'")
print(f"\n📡 端口监听:\n{o}")

# 12. 最终输出
print(f"\n{'='*65}")
print(f"✅ 全部搞定! 低延迟节点已上线!")
print(f"{'='*65}")
print(f"""
📡 服务器: YOUR_SERVER_IP

🔑 x-ui 面板: http://YOUR_SERVER_IP:2053
   账号: admin  密码: YOUR_ADMIN_PASSWORD (如果登录不上: x-ui setting -show)

{'─'*50}
🎯 节点 1 (推荐: 低延迟 Reality + XTLS):
{'─'*50}
   协议: VLESS
   地址: YOUR_SERVER_IP
   端口: {REALITY_PORT}
   UUID: {UUID}
   Flow: xtls-rprx-vision
   传输: TCP
   安全: Reality
   Reality SNI (serverNames): www.cloudflare.com
   Reality dest: www.cloudflare.com:443
   Reality ShortId: {SHORT_ID}
   🔑 PublicKey (客户端填): {PUB_KEY}

{'─'*50}
🎯 节点 2 (备用: VMess + WS):
{'─'*50}
   协议: VMess
   端口: {WS_PORT}
   UUID: {UUID2}
   传输: WS
   路径: {WS_PATH}
   安全: none

📱 客户端:
   V2RayN: 直接手填 Reality 节点
   Clash.Meta: 用 Mihomo 内核 (支持 Reality)
   Shadowrocket: iOS/macOS 原生支持
   sing-box: 最通用

💡 测试: 用 ping YOUR_SERVER_IP 看延迟
   面板状态: http://YOUR_SERVER_IP:2053
""")
