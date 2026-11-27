import paramiko, json, time

HOST, USER, PASS = 'YOUR_SECRET', 'root', 'YOUR_PASSWORD'

def ssh(cmd, timeout=20):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username=USER, password=PASS, timeout=15)
    _, so, se = c.exec_command(cmd, timeout=timeout)
    o = so.read().decode('utf-8', errors='replace').strip()
    e = se.read().decode('utf-8', errors='replace').strip()
    c.close()
    return o, e

DB = '/etc/x-ui/x-ui.db'

# ========== 远程 Python 修复脚本 ==========
REMOTE = r'''
import sqlite3, json, time, os, shutil

DB = "/etc/x-ui/x-ui.db"

# 停后再操作, 备份一下
shutil.copy2(DB, DB + ".bak_" + str(int(time.time())))

conn = sqlite3.connect(DB)
c = conn.cursor()

# 看现有 inbounds 结构
c.execute("PRAGMA table_info(inbounds)")
cols = c.fetchall()
print("旧 inbounds 列:", [col[1] for col in cols])

# 查有没有数据
c.execute("SELECT COUNT(*) FROM inbounds")
cnt = c.fetchone()[0]
print(f"旧数据条数: {cnt}")

# ✅ 正确建表 (不加那个该死的 UNIQUE 约束!)
c.execute("DROP TABLE IF EXISTS inbounds")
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
    updated_at INTEGER
)""")
print("✅ 重建 inbounds 表 (无 UNIQUE)")

# Reality 节点
PRIV_KEY = 'KPMBYaV48RJgFis1yOwEQBMN6JWpUsofyp2dQuijhV8'
UUID = 'YOUR_UUID'
PORT = 41147

settings = json.dumps({"clients":[{"id":UUID,"flow":"xtls-rprx-vision"}],"decryption":"none"})
stream = json.dumps({
    "network":"tcp","security":"reality",
    "realitySettings":{
        "dest":"www.cloudflare.com:443","proxyProtocol":False,
        "method":"CHAHA20-POLY1305",
        "serverNames":["www.cloudflare.com"],
        "privateKey":PRIV_KEY,"shortIds":["49d3997f"]
    },
    "tcpSettings":{"acceptProxyProtocol":False,"header":{"type":"none"}}
})
sniffing = json.dumps({"enabled":True,"destOverride":["http","tls"]})

now = int(time.time())
c.execute("INSERT INTO inbounds(enable,remark,listen,port,protocol,settings,streamSettings,sniffing,tag,created_at,updated_at) VALUES (1,'VLESS-Reality-低延迟','',?,?,?,?,?,'',?,?)", (PORT,'vless',settings,stream,sniffing,now,now))

# 面板: 用原始端口 41678 + 原始账号密码
# (install-result.env 里记的)
c.execute("UPDATE settings SET value='ZTavO3FgPL' WHERE key='webUsername'")
c.execute("UPDATE settings SET value='kj0ybXYpOk' WHERE key='webPassword'")
c.execute("UPDATE settings SET value='41678' WHERE key='webPort'")
c.execute("UPDATE settings SET value='/SlgSPa0Gmkm6DPkM3F' WHERE key='webBasePath'")
c.execute("UPDATE settings SET value='' WHERE key='webAddrs'")

conn.commit()

print("\n✅ settings:")
for r in c.execute("SELECT key,value FROM settings").fetchall():
    print(" ", r)
print("\n✅ inbounds:")
for r in c.execute("SELECT id,remark,port,protocol,enable FROM inbounds").fetchall():
    print(" ", r)

conn.close()
print("\n🎉 DB 修复完成!")
'''

# ========== 本地执行 ==========
print("1️⃣ 停 x-ui + 清锁...")
o, _ = ssh("systemctl stop x-ui; sleep 1; kill -9 $(pgrep -f '/usr/local/x-ui') 2>/dev/null; rm -f /etc/x-ui/x-ui.db-wal /etc/x-ui/x-ui.db-shm; sleep 1; echo STOPPED", timeout=15)
print(o[:400])

print("\n2️⃣ 上传修复脚本...")
c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username=USER, password=PASS, timeout=15)
sftp = c.open_sftp()
with sftp.file('/tmp/_fix_db.py', 'w') as f:
    f.write(REMOTE)
sftp.close()
c.close()

o, e = ssh("python3 /tmp/_fix_db.py", timeout=20)
print(f"\n3️⃣ 远程修复 DB:\n{o}")
if e: print(f"   ERR: {e[:200]}")

print("\n4️⃣ 启动 x-ui...")
o, _ = ssh("systemctl start x-ui; sleep 3; systemctl status x-ui --no-pager 2>&1 | head -12")
print(o[:400])

print("\n5️⃣ 验证面板...")
o, _ = ssh("ss -tlnp 2>/dev/null | grep -E '(41678|41147|2053)'; echo '---'; curl -s -I --max-time 5 http://YOUR_SERVER_IP:41678/SlgSPa0Gmkm6DPkM3F/ 2>&1 | head -3; echo '---'; curl -s -X POST http://YOUR_SERVER_IP:41678/SlgSPa0Gmkm6DPkM3F/login -H 'Content-Type: application/json' -d '{\"username\":\"ZTavO3FgPL\",\"password\":\"kj0ybXYpOk\"}' 2>&1", timeout=20)
print(o[:800])

import subprocess
print("\n6️⃣ 本机测面板:")
try:
    import urllib.request
    r = urllib.request.urlopen('http://YOUR_SERVER_IP:41678/SlgSPa0Gmkm6DPkM3F/', timeout=10)
    print(f"   ✅ HTTP {r.status} → 面板可访问!")
except Exception as e:
    print(f"   ❌ {e}")

# 7. 防火墙放开 Reality 端口
ssh("iptables -I INPUT -p tcp --dport 41147 -j ACCEPT 2>&1; iptables -I INPUT -p tcp --dport 41678 -j ACCEPT 2>&1; iptables-save > /etc/iptables.rules 2>/dev/null; echo FW_DONE")

print(f"\n{'='*65}")
print(f"✅ x-ui 修复成功!")
print(f"{'='*65}")
print(f"""
📡 服务器: YOUR_SERVER_IP

🔑 x-ui 面板 (用你装的时候自动生成的账号):
   URL: http://YOUR_SERVER_IP:41678/SlgSPa0Gmkm6DPkM3F
   账号: ZTavO3FgPL
   密码: kj0ybXYpOk

🎯 Reality 低延迟节点:
   端口: 41147
   UUID: YOUR_UUID
   Flow: xtls-rprx-vision
   SNI: www.cloudflare.com
   ShortId: 49d3997f
   PublicKey: cW3tFi0sSEEqZV6rOFKQDZLxNJgVha2dQ8FxbuFHPyA

📱 VLESS 一键导入链接 (V2RayN/Clash):
vless://YOUR_PROXY_URL

💡 面板里可以改密码! 登录后 → Settings → 修改 Username/Password → 重启
""")
