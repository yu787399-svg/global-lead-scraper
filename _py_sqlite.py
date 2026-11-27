import paramiko, json

def ssh(cmd, timeout=30):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
    _, so, se = c.exec_command(cmd, timeout=timeout)
    o = so.read().decode('utf-8', errors='replace')
    e = se.read().decode('utf-8', errors='replace')
    c.close()
    return o.strip(), e.strip()

# 测试远程 Python
print("🔍 远程 Python:")
o, _ = ssh("python3 --version; python3 -c 'import sqlite3; print(\"sqlite3 OK\")'")
print(o)

PRIV_KEY = 'KPMBYaV48RJgFis1yOwEQBMN6JWpUsofyp2dQuijhV8'
PUB_KEY  = 'cW3tFi0sSEEqZV6rOFKQDZLxNJgVha2dQ8FxbuFHPyA'
SHORT_ID = '49d3997f'
UUID = 'YOUR_UUID'
REALITY_PORT = 41147

# 远程 Python 脚本 (操作 SQLite)
REMOTE_PY = f"""
import sqlite3, json

DB = '/usr/local/x-ui/bin/x-ui.db'
conn = sqlite3.connect(DB)
c = conn.cursor()

# 表结构
c.execute("PRAGMA table_info(inbounds);")
cols = c.fetchall()
print("表结构:", [col[1] for col in cols])

# 清空
c.execute("DELETE FROM inbounds;")
conn.commit()

# Reality 节点
settings = json.dumps({{"clients": [{{"id": "{UUID}", "flow": "xtls-rprx-vision"}}], "decryption": "none"}})
stream = json.dumps({{
    "network": "tcp", "security": "reality",
    "realitySettings": {{
        "dest": "www.cloudflare.com:443",
        "proxyProtocol": False,
        "method": "CHAHA20-POLY1305",
        "serverNames": ["www.cloudflare.com"],
        "privateKey": "{PRIV_KEY}",
        "shortIds": ["{SHORT_ID}"]
    }},
    "tcpSettings": {{"acceptProxyProtocol": False, "header": {{"type": "none"}}}}
}})
sniffing = json.dumps({{"enabled": True, "destOverride": ["http", "tls"]}})

c.execute("""INSERT INTO inbounds (remark,listen,port,protocol,settings,streamSettings,sniffing,enable)
VALUES (?,?,?,?,?,?,?,?)""", ('VLESS-Reality-低延迟', '', {REALITY_PORT}, 'vless', settings, stream, sniffing, 1))

# 验证
c.execute("SELECT id, remark, port, protocol, enable FROM inbounds;")
for row in c.fetchall():
    print(row)

conn.commit()
conn.close()
print("✅ Done!")
"""

print("\n💾 远程 Python 操作 SQLite:")
o, e = ssh(f'python3 -c "{REMOTE_PY}"', timeout=30)
print(o)
if e: print(f"ERR: {e[:300]}")

# 重启 + 验证
print("\n🔄 systemctl restart x-ui...")
o, _ = ssh("systemctl restart x-ui; sleep 3; ss -tlnp 2>&1 | head -20")
print(o[:500])

# 防火墙
ssh(f"ufw allow {REALITY_PORT}/tcp 2>&1")
ssh(f"iptables -I INPUT -p tcp --dport {REALITY_PORT} -j ACCEPT 2>&1")

print(f"\n{'='*65}")
print(f"✅ 搞定! Reality 节点已上线")
print(f"{'='*65}")
print(f"""
📡 YOUR_SERVER_IP

🔑 面板: http://YOUR_SERVER_IP:2053  → admin / YOUR_ADMIN_PASSWORD

🎯 VLESS + Reality + XTLS:
   端口: {REALITY_PORT}
   UUID: {UUID}
   Flow: xtls-rprx-vision
   SNI: www.cloudflare.com
   ShortId: {SHORT_ID}
   🔑 PublicKey (客户端): {PUB_KEY}

📱 客户端手填:
   协议: VLESS
   地址: YOUR_SERVER_IP
   端口: {REALITY_PORT}
   UUID: {UUID}
   传输: TCP
   安全: Reality
   SNI: www.cloudflare.com
   PublicKey: {PUB_KEY}
   ShortId: {SHORT_ID}
   Flow: xtls-rprx-vision
""")
