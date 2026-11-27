import sqlite3, json

DB = '/usr/local/x-ui/bin/x-ui.db'
PRIV_KEY = 'KPMBYaV48RJgFis1yOwEQBMN6JWpUsofyp2dQuijhV8'
PUB_KEY  = 'cW3tFi0sSEEqZV6rOFKQDZLxNJgVha2dQ8FxbuFHPyA'
SHORT_ID = '49d3997f'
UUID = 'YOUR_UUID'
REALITY_PORT = 41147

conn = sqlite3.connect(DB)
c = conn.cursor()

# 表结构
c.execute("PRAGMA table_info(inbounds);")
cols = c.fetchall()
print("表结构:", [col[1] for col in cols])

# 清空旧节点
c.execute("DELETE FROM inbounds;")
conn.commit()

# Reality 节点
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
        "shortIds": [SHORT_ID]
    },
    "tcpSettings": {
        "acceptProxyProtocol": False,
        "header": {"type": "none"}
    }
})

sniffing = json.dumps({"enabled": True, "destOverride": ["http", "tls"]})

c.execute("""INSERT INTO inbounds
    (remark, listen, port, protocol, settings, streamSettings, sniffing, enable)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
    ('VLESS-Reality-低延迟', '', REALITY_PORT, 'vless', settings, stream, sniffing, 1))

# 验证
c.execute("SELECT id, remark, port, protocol, enable FROM inbounds;")
for row in c.fetchall():
    print("  ", row)

conn.commit()
conn.close()
print("\n✅ SQLite 写入完成!")
print(f"   Reality 节点已配置: port={REALITY_PORT}")
print(f"   PrivateKey: {PRIV_KEY}")
print(f"   PublicKey: {PUB_KEY}")
print(f"   ShortId: {SHORT_ID}")
