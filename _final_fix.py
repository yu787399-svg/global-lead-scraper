import paramiko, json, time

def ssh(cmd, timeout=15):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
    _, so, se = c.exec_command(cmd, timeout=timeout)
    o = so.read().decode('utf-8', errors='replace')
    e = se.read().decode('utf-8', errors='replace')
    c.close()
    return o.strip(), e.strip()

# 1. 检查 /etc/x-ui
print("1️⃣ 检查 /etc/x-ui/...")
o, _ = ssh("ls -la /etc/x-ui/ 2>&1")
print(o[:500])

# 2. 停服务
ssh("systemctl stop x-ui 2>/dev/null; sleep 1; echo stopped")

# 3. 用 Python 直接建 DB 在 /etc/x-ui/x-ui.db
REMOTE_SCRIPT = r'''
import sqlite3, json, os, time

# 正确路径!
DB = "/etc/x-ui/x-ui.db"
os.makedirs("/etc/x-ui", exist_ok=True)

conn = sqlite3.connect(DB)
c = conn.cursor()

# v3.7.0 需要的所有表
c.executescript("""
CREATE TABLE IF NOT EXISTS settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT NOT NULL UNIQUE,
    value TEXT NOT NULL
);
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
    updated_at INTEGER,
    UNIQUE(port, protocol)
);
""")

# 面板设置
c.execute("DELETE FROM settings")
defaults = {
    'webPort': '2053',
    'webUsername': 'admin',
    'webPassword': 'YOUR_ADMIN_PASSWORD',
    'webBasePath': '/',
    'sessionSecret': 'change-me',
    'minLevel': '0',
    'webAddrs': '',
}
for k, v in defaults.items():
    c.execute("INSERT OR REPLACE INTO settings(key,value) VALUES (?,?)", (k, v))

# Reality 节点
PRIV_KEY = 'KPMBYaV48RJgFis1yOwEQBMN6JWpUsofyp2dQuijhV8'
UUID = 'YOUR_UUID'
PORT = 41147

settings = json.dumps({
    "clients": [{"id": UUID, "flow": "xtls-rprx-vision"}],
    "decryption": "none"
})
stream = json.dumps({
    "network": "tcp",
    "security": "reality",
    "realitySettings": {
        "dest": "www.cloudflare.com:443",
        "proxyProtocol": False,
        "method": "CHAHA20-POLY1305",
        "serverNames": ["www.cloudflare.com"],
        "privateKey": PRIV_KEY,
        "shortIds": ["49d3997f"]
    },
    "tcpSettings": {"acceptProxyProtocol": False, "header": {"type": "none"}}
})
sniffing = json.dumps({"enabled": True, "destOverride": ["http", "tls"]})

now = int(time.time())
c.execute("""INSERT INTO inbounds (enable,remark,listen,port,protocol,settings,streamSettings,sniffing,tag,created_at,updated_at)
VALUES (1,'VLESS-Reality-低延迟','',?,?,?,?,?,'',?,?)""",
    (PORT, 'vless', settings, stream, sniffing, now, now))

conn.commit()

# 验证
print("Settings:")
for row in c.execute("SELECT * FROM settings").fetchall():
    print(" ", row)

print("\nInbounds:")
for row in c.execute("SELECT id,remark,port,protocol,enable FROM inbounds").fetchall():
    print(" ", row)

# 检查表
print("\nAll tables:")
for row in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
    print(" ", row[0])

conn.close()
print("\n✅ DB 初始化完成!")
'''

# 上传执行
c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
sftp = c.open_sftp()
with sftp.file('/tmp/_init_v37.py', 'w') as f:
    f.write(REMOTE_SCRIPT)
sftp.close()
c.close()

o, e = ssh("python3 /tmp/_init_v37.py", timeout=20)
print(f"\n2️⃣ Python 初始化 DB:\n{o}")
if e: print(f"   ERR: {e[:300]}")

# 4. 启动
print("\n3️⃣ 启动 x-ui...")
o, _ = ssh("systemctl start x-ui 2>&1; sleep 3; systemctl status x-ui --no-pager 2>&1 | head -12")
print(o[:400])

# 5. 面板 + 端口
o, _ = ssh("curl -s -X POST http://YOUR_SERVER_IP:2053/login -H 'Content-Type: application/json' -d '{\"username\":\"admin\",\"password\":\"YOUR_ADMIN_PASSWORD\"}' 2>&1; echo; ss -tlnp | grep -E '(2053|41147)' 2>&1")
print(f"\n4️⃣ 面板 + Reality端口:\n{o.strip()[:400]}")

# 6. 防火墙
ssh("ufw allow 41147/tcp 2>&1; ufw allow 2053/tcp 2>&1")

print(f"\n{'='*65}")
print(f"✅ 3x-ui 面板 + Reality 低延迟节点!")
print(f"{'='*65}")
print("""
📡 YOUR_SERVER_IP

🔑 面板: http://YOUR_SERVER_IP:2053
   admin / YOUR_ADMIN_PASSWORD

🎯 Reality 低延迟节点 (已配置):
   端口: 41147
   UUID: YOUR_UUID
   Flow: xtls-rprx-vision
   SNI: www.cloudflare.com
   ShortId: 49d3997f
   PublicKey: cW3tFi0sSEEqZV6rOFKQDZLxNJgVha2dQ8FxbuFHPyA

📱 客户端 V2RayN / Clash.Meta:
   协议: VLESS
   传输: TCP
   安全: Reality
   地址: YOUR_SERVER_IP
   端口: 41147
   UUID: YOUR_UUID
   PublicKey: cW3tFi0sSEEqZV6rOFKQDZLxNJgVha2dQ8FxbuFHPyA
   ShortId: 49d3997f
   Flow: xtls-rprx-vision
""")
