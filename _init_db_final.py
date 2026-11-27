import paramiko, json, time

def ssh(cmd, timeout=30):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
    _, so, se = c.exec_command(cmd, timeout=timeout)
    o = so.read().decode('utf-8', errors='replace')
    e = se.read().decode('utf-8', errors='replace')
    c.close()
    return o.strip(), e.strip()

# 状态
print("🔍 当前状态...")
o, _ = ssh("systemctl status x-ui --no-pager 2>&1 | head -12")
print(o)

# DB 情况
o, _ = ssh("ls -la /usr/local/x-ui/bin/")
print(f"\n📂 bin目录:\n{o}")

# 探测端口
print("\n🔌 端口探测...")
o, _ = ssh("ss -tlnp 2>/dev/null | grep x-ui || netstat -tlnp 2>/dev/null | grep -E '(x-ui|2053|8080)'")
print(o)

# 日志
o, _ = ssh("journalctl -u x-ui --no-pager -n 5 2>&1")
print(f"\n📋 日志:\n{o}")

# curl 面板
print("\n🌐 面板curl探测...")
for port in [2053, 2053, 8080, 8000]:
    o, _ = ssh(f"curl -s --max-time 5 http://YOUR_SERVER_IP:{port}/ 2>&1 | head -3")
    if o and len(o) > 2:
        print(f"   Port {port}: {o[:150]}")

# 如果端口有了, 尝试初始化登录
print("\n💾 Python 直接建 DB + 表 + 节点...")
# 停服务
ssh("systemctl stop x-ui; sleep 2")

DB = '/usr/local/x-ui/bin/x-ui.db'

REMOTE = f'''
import sqlite3, json, os

# 确保目录存在
os.makedirs('/usr/local/x-ui/bin', exist_ok=True)

conn = sqlite3.connect('{DB}')
c = conn.cursor()

# 建表
c.execute("""
CREATE TABLE IF NOT EXISTS settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT NOT NULL UNIQUE,
    value TEXT NOT NULL
)""")

c.execute("""
CREATE TABLE IF NOT EXISTS inbounds (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    enable INTEGER NOT NULL,
    remark TEXT NOT NULL,
    listen TEXT,
    port INTEGER NOT NULL,
    protocol TEXT NOT NULL,
    settings TEXT NOT NULL,
    streamSettings TEXT NOT NULL,
    sniffing TEXT NOT NULL,
    tag TEXT,
    created_at INTEGER,
    updated_at INTEGER
)""")

# 面板设置
c.execute("DELETE FROM settings")
c.execute("INSERT INTO settings (key,value) VALUES ('webPort','2053')")
c.execute("INSERT INTO settings (key,value) VALUES ('webUsername','admin')")
c.execute("INSERT INTO settings (key,value) VALUES ('webPassword','YOUR_ADMIN_PASSWORD')")

# Reality 节点
PRIV_KEY = 'KPMBYaV48RJgFis1yOwEQBMN6JWpUsofyp2dQuijhV8'
UUID = 'YOUR_UUID'
PORT = 41147

settings = json.dumps({{
    "clients": [{{"id": UUID, "flow": "xtls-rprx-vision"}}],
    "decryption": "none"
}})
stream = json.dumps({{
    "network": "tcp", "security": "reality",
    "realitySettings": {{
        "dest": "www.cloudflare.com:443",
        "proxyProtocol": False,
        "method": "CHAHA20-POLY1305",
        "serverNames": ["www.cloudflare.com"],
        "privateKey": PRIV_KEY,
        "shortIds": ["49d3997f"]
    }},
    "tcpSettings": {{"acceptProxyProtocol": False, "header": {{"type": "none"}}}}
}})
sniffing = json.dumps({{"enabled": True, "destOverride": ["http", "tls"]}})

import time as _t
now = int(_t.time())
c.execute("""INSERT INTO inbounds (enable,remark,listen,port,protocol,settings,streamSettings,sniffing,tag,created_at,updated_at)
VALUES (1,'VLESS-Reality-低延迟','',{PORT},'vless',?,?,?,?,'',{now},{now})""",
    (settings, stream, sniffing))

conn.commit()

# 验证
c.execute("SELECT * FROM settings")
print("Settings:")
for row in c.fetchall(): print(" ", row)

c.execute("SELECT id,remark,port,protocol FROM inbounds")
print("Inbounds:")
for row in c.fetchall(): print(" ", row)

conn.close()
print("\\n✅ DB 初始化完成!")
'''

# 上传执行
c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
sftp = c.open_sftp()
with sftp.file('/tmp/_init_db.py', 'w') as f:
    f.write(REMOTE)
sftp.close()
c.close()

o, e = ssh("python3 /tmp/_init_db.py", timeout=15)
print(f"\n   {o}")
if e: print(f"   ERR: {e[:300]}")

# 启动
print("\n🔄 启动 x-ui...")
o, _ = ssh("systemctl start x-ui; sleep 4; systemctl status x-ui --no-pager 2>&1 | head -10")
print(o[:400])

# 面板测试
o, _ = ssh("curl -s -X POST http://YOUR_SERVER_IP:2053/login -H 'Content-Type: application/json' -d '{\"username\":\"admin\",\"password\":\"YOUR_ADMIN_PASSWORD\"}' 2>&1")
print(f"\n🔐 面板登录: {o.strip()[:200]}")

# 端口
o, _ = ssh("ss -tlnp | grep 41147")
print(f"\n📡 Reality 端口 41147: {o}")

print(f"\n{'='*65}")
print(f"✅ 完成!")
print(f"{'='*65}")
print("""
📡 YOUR_SERVER_IP

🔑 面板: http://YOUR_SERVER_IP:2053  → admin / YOUR_ADMIN_PASSWORD

🎯 Reality 低延迟节点:
   端口: 41147
   UUID: YOUR_UUID
   Flow: xtls-rprx-vision
   SNI: www.cloudflare.com
   ShortId: 49d3997f
   PublicKey: cW3tFi0sSEEqZV6rOFKQDZLxNJgVha2dQ8FxbuFHPyA
""")
