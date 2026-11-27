import sqlite3, json, time, os

DB = "/etc/x-ui/x-ui.db"

# 备份
os.makedirs("/etc/x-ui", exist_ok=True)

conn = sqlite3.connect(DB)
c = conn.cursor()

# 1. 看现有表
print("Tables:", [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()])

# 2. 如果没表，建表
tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
if 'settings' not in tables:
    c.execute("CREATE TABLE settings (id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT NOT NULL UNIQUE, value TEXT NOT NULL)")
if 'inbounds' not in tables:
    c.execute("""CREATE TABLE inbounds (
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
        UNIQUE(port, protocol))""")

# 3. 更新面板设置
c.execute("DELETE FROM settings")
defaults = [
    ('webPort', '2053'),
    ('webUsername', 'admin'),
    ('webPassword', 'YOUR_ADMIN_PASSWORD'),
    ('webBasePath', '/'),
    ('sessionSecret', 'trae-change-me-2024'),
    ('webAddrs', ''),
    ('minLevel', '0'),
]
for k, v in defaults:
    c.execute("INSERT OR REPLACE INTO settings(key,value) VALUES (?,?)", (k, v))

# 4. Reality 节点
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

c.execute("DELETE FROM inbounds")
now = int(time.time())
c.execute("""INSERT INTO inbounds
    (enable,remark,listen,port,protocol,settings,streamSettings,sniffing,tag,created_at,updated_at)
    VALUES (1,'VLESS-Reality-低延迟','',?,?,?,?,?,'',?,?)""",
    (PORT, 'vless', settings, stream, sniffing, now, now))

conn.commit()

print("\n✅ DB 写入完成!")
print("\nSettings (web相关):")
for row in c.execute("SELECT key,value FROM settings WHERE key LIKE '%web%' OR key LIKE '%Password%' OR key LIKE '%User%'").fetchall():
    print(" ", row)
print("\nInbounds:")
for row in c.execute("SELECT id,remark,port,protocol,enable FROM inbounds").fetchall():
    print(" ", row)

conn.close()
