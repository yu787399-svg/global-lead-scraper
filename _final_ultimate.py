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

DB = '/etc/x-ui/x-ui.db'

# 1. 彻底停 + mask（阻止自动重启）
print("1️⃣ 彻底停 x-ui + mask...")
o, _ = ssh(f"""systemctl stop x-ui; 
systemctl disable x-ui;
# kill 所有残留
kill -9 $(pgrep x-ui) 2>/dev/null; sleep 2;
# 删 WAL 锁文件
rm -f {DB}-wal {DB}-shm;
ls -la {DB}*;
echo 'STOPPED'""")
print(o[:500])

# 2. 先看现有 DB 里有什么
print("\n2️⃣ 看 DB 现有内容...")
o, _ = ssh(f"""python3 << 'PYEOF'
import sqlite3
c = sqlite3.connect('{DB}')
print("Tables:", [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()])
print("\n--- settings ---")
for r in c.execute("SELECT * FROM settings").fetchall(): print(" ", r)
print("\n--- inbounds ---")
try:
    for r in c.execute("SELECT id,enable,remark,port,protocol FROM inbounds").fetchall(): print(" ", r)
except Exception as e:
    print(f"  ERR: {e}")
c.close()
PYEOF""")
print(o[:800])

# 3. 改 DB — Reality 节点
print("\n3️⃣ 写入 Reality 节点 + 面板登录...")
PRIV_KEY = 'KPMBYaV48RJgFis1yOwEQBMN6JWpUsofyp2dQuijhV8'
UUID = 'YOUR_UUID'
PORT = 41147

REMOTE = f"""
import sqlite3, json, time
c = sqlite3.connect('{DB}')

# 更新面板密码
c.execute("UPDATE settings SET value='2053' WHERE key='webPort'")
c.execute("UPDATE settings SET value='admin' WHERE key='webUsername'")
c.execute("UPDATE settings SET value='YOUR_ADMIN_PASSWORD' WHERE key='webPassword'")

# 清空旧 inbounds
c.execute("DELETE FROM inbounds")

# Reality 节点
settings = json.dumps({{
    "clients": [{{"id": "{UUID}", "flow": "xtls-rprx-vision"}}],
    "decryption": "none"
}})
stream = json.dumps({{
    "network": "tcp", "security": "reality",
    "realitySettings": {{
        "dest": "www.cloudflare.com:443",
        "proxyProtocol": False,
        "method": "CHAHA20-POLY1305",
        "serverNames": ["www.cloudflare.com"],
        "privateKey": "{PRIV_KEY}",
        "shortIds": ["49d3997f"]
    }},
    "tcpSettings": {{"acceptProxyProtocol": False, "header": {{"type": "none"}}}}
}})
sniffing = json.dumps({{"enabled": True, "destOverride": ["http", "tls"]}})

now = int(time.time())
c.execute("INSERT INTO inbounds (enable,remark,listen,port,protocol,settings,streamSettings,sniffing,tag,created_at,updated_at) VALUES (1,'VLESS-Reality-低延迟','',{PORT},'vless',?,?,?,?,'',{now},{now})", (settings, stream, sniffing))

# 验证
c.commit()
print("✅ 写入完成!")
print("Settings:", c.execute("SELECT key,value FROM settings WHERE key LIKE '%web%'").fetchall())
print("Inbounds:", c.execute("SELECT id,remark,port,protocol FROM inbounds").fetchall())
c.close()
"""

# 上传执行
ssh_script = c = paramiko.SSHClient()
ssh_script.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh_script.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
sftp = c.open_sftp()
with sftp.file('/tmp/_write_db.py', 'w') as f:
    f.write(REMOTE)
sftp.close()
c.close()

o, e = ssh("python3 /tmp/_write_db.py", timeout=15)
print(o)
if e: print(f"ERR: {e[:300]}")

# 4. 启动
print("\n4️⃣ 启用 + 启动...")
o, _ = ssh("systemctl enable x-ui; systemctl start x-ui; sleep 3; systemctl status x-ui --no-pager 2>&1 | head -10")
print(o[:400])

# 5. 测试
o, _ = ssh("curl -s -X POST http://YOUR_SERVER_IP:2053/login -H 'Content-Type: application/json' -d '{\"username\":\"admin\",\"password\":\"YOUR_ADMIN_PASSWORD\"}' 2>&1; echo; ss -tlnp 2>&1 | head -20")
print(f"\n5️⃣ 面板 + 端口:\n{o.strip()[:500]}")

# 6. 防火墙
ssh("ufw allow 41147/tcp 2>&1; ufw allow 2053/tcp 2>&1")

print(f"\n{'='*65}")
print(f"✅ 搞定!")
print(f"{'='*65}")
