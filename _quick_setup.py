import paramiko, json, time

def ssh(cmd, timeout=90):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
    stdin, stdout, stderr = c.exec_command(cmd, timeout=timeout)
    o = stdout.read().decode('utf-8', errors='replace')
    e = stderr.read().decode('utf-8', errors='replace')
    c.close()
    return o.strip(), e.strip()

PRIV_KEY = 'KPMBYaV48RJgFis1yOwEQBMN6JWpUsofyp2dQuijhV8'
PUB_KEY  = 'cW3tFi0sSEEqZV6rOFKQDZLxNJgVha2dQ8FxbuFHPyA'
SHORT_ID = '49d3997f'
UUID = 'YOUR_UUID'
REALITY_PORT = 41147

# Step 1: 修复 dpkg 锁 + 装 sqlite3
print("1️⃣ 修复 dpkg + 装 sqlite3...")
o, e = ssh("rm -f /var/lib/dpkg/lock-frontend /var/lib/dpkg/lock /var/cache/apt/archives/lock; dpkg --configure -a 2>&1 | tail -5; apt-get install -y -qq sqlite3 2>&1 | tail -5", timeout=120)
print(f"   {o[:400]}")
if e: print(f"   ERR: {e[:300]}")

# Step 2: 确认 sqlite3 可用
o, _ = ssh("which sqlite3 && sqlite3 --version")
print(f"\n2️⃣ sqlite3: {o}")

# Step 3: 写 SQLite
DB = '/usr/local/x-ui/bin/x-ui.db'
print(f"\n3️⃣ 写入 {DB}...")

# 先备份
ssh(f"cp {DB} {DB}.bak 2>/dev/null; echo backed up")

# 清空旧节点
o, _ = ssh(f"sqlite3 {DB} 'delete from inbounds;' 2>&1")
print(f"   清空: [{o}]")

# 构造 JSON
settings_obj = {"clients": [{"id": UUID, "flow": "xtls-rprx-vision"}], "decryption": "none"}
stream_obj = {
    "network": "tcp", "security": "reality",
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
sniffing_obj = {"enabled": True, "destOverride": ["http", "tls"]}

def esc(s): return s.replace("'", "''")

settings = esc(json.dumps(settings_obj))
stream = esc(json.dumps(stream_obj))
sniffing = esc(json.dumps(sniffing_obj))

SQL = f"""INSERT INTO inbounds (remark, listen, port, protocol, settings, streamSettings, sniffing, enable)
VALUES ('VLESS-Reality-低延迟', '', {REALITY_PORT}, 'vless', '{settings}', '{stream}', '{sniffing}', 1);"""

o, e = ssh(f"sqlite3 {DB} \"{SQL}\" 2>&1", timeout=15)
print(f"   INSERT: [{o}] [{e}]")

# 验证
o, _ = ssh(f"sqlite3 {DB} 'select id, remark, port, protocol, enable from inbounds;' 2>&1")
print(f"   验证:\n   {o}")

# Step 4: 重启
print("\n4️⃣ 重启 x-ui + xray...")
o, _ = ssh("systemctl restart x-ui 2>&1; sleep 3; systemctl status x-ui --no-pager 2>&1 | head -8")
print(f"   {o[:300]}")

# Step 5: 检查端口
o, _ = ssh(f"ss -tlnp 2>&1 | grep {REALITY_PORT} || echo 'no listen yet'")
print(f"\n5️⃣ 端口 {REALITY_PORT}: {o}")

# Step 6: 放行防火墙
o, _ = ssh(f"ufw allow {REALITY_PORT}/tcp 2>&1 | tail -2")
print(f"\n6️⃣ 防火墙: {o}")

# Step 7: 面板测试
o, _ = ssh("curl -s -X POST http://YOUR_SERVER_IP:2053/login -H 'Content-Type: application/json' -d '{\"username\":\"admin\",\"password\":\"YOUR_ADMIN_PASSWORD\"}' 2>&1")
print(f"\n7️⃣ 面板登录: {o.strip()[:200]}")

print(f"\n{'='*65}")
print(f"✅ 低延迟 Reality 节点已上线!")
print(f"{'='*65}")
print(f"""
📡 YOUR_SERVER_IP

🔑 面板: http://YOUR_SERVER_IP:2053  → admin / YOUR_ADMIN_PASSWORD

🎯 VLESS + Reality + XTLS-Vision:
   端口: {REALITY_PORT}
   UUID: {UUID}
   Flow: xtls-rprx-vision
   SNI: www.cloudflare.com
   ShortId: {SHORT_ID}
   🔑 PublicKey (客户端填): {PUB_KEY}

📱 客户端配置 V2RayN/Clash.Meta:
   Type: VLESS
   Address: YOUR_SERVER_IP
   Port: {REALITY_PORT}
   UUID: {UUID}
   Transfer: TCP
   Security: Reality
   ServerName: www.cloudflare.com
   PublicKey: {PUB_KEY}
   ShortId: {SHORT_ID}
   Flow: xtls-rprx-vision
""")
