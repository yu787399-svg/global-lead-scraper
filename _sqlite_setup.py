import paramiko, json, uuid, random

def ssh(cmd, timeout=60):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
    _, so, se = c.exec_command(cmd, timeout=timeout)
    o = so.read().decode('utf-8', errors='replace')
    e = se.read().decode('utf-8', errors='replace')
    c.close()
    return o.strip(), e.strip()

PRIV_KEY = 'KPMBYaV48RJgFis1yOwEQBMN6JWpUsofyp2dQuijhV8'
PUB_KEY  = 'cW3tFi0sSEEqZV6rOFKQDZLxNJgVha2dQ8FxbuFHPyA'
SHORT_ID = '49d3997f'
UUID = 'YOUR_UUID'
REALITY_PORT = 41147

# 1. 装 sqlite3
print("📦 装 sqlite3...")
o, _ = ssh("apt-get install -y -qq sqlite3 2>&1 | tail -3")
print(o)

# 2. 试 x-ui CLI
print("\n🔧 x-ui CLI 看看有没有添加节点的方法...")
o, _ = ssh("x-ui 2>&1 | grep -i inbound")
print(f"inbound 子命令: {o}")

# 3. 用 panel API 添加
API = "http://127.0.0.1:2053"
print("\n🔐 Panel API...")

# 登录 (先试试能不能直接登录, 不行就先装sqlite然后改)
o, _ = ssh(f"""curl -s -X POST {API}/login \
  -H 'Content-Type: application/json' \
  -d '{{"username":"admin","password":"YOUR_ADMIN_PASSWORD"}}' -v 2>&1 | tail -10""")
print(f"登录: {o.strip()[:300]}")

# 4. 试 API 直接加
if 'success' in o.lower() or 'token' in o.lower() or '200' in o:
    print("\n📡 用 API 添加 Reality 节点...")
    settings_str = json.dumps({"clients": [{"id": UUID, "flow": "xtls-rprx-vision"}], "decryption": "none"})
    stream_str = json.dumps({
        "network": "tcp",
        "security": "reality",
        "realitySettings": {
            "dest": "www.cloudflare.com:443",
            "method": "CHAHA20-POLY1305",
            "serverNames": ["www.cloudflare.com"],
            "privateKey": PRIV_KEY,
            "shortIds": [SHORT_ID]
        },
        "tcpSettings": {"header": {"type": "none"}}
    })
    payload = json.dumps({
        "enable": True,
        "remark": "VLESS-Reality-低延迟",
        "listen": "",
        "listenPort": REALITY_PORT,
        "protocol": "vless",
        "settings": settings_str,
        "streamSettings": stream_str,
        "sniffing": json.dumps({"enabled": True, "destOverride": ["http","tls"]})
    })
    
    o, _ = ssh(f"""curl -s -X POST {API}/panel/inbound/add \
      -H 'Content-Type: application/json' \
      -d '{payload}'""")
    print(f"   结果: {o.strip()[:200]}")

# 5. 如果 sqlite3 装好了, 直接写 DB
print("\n💾 SQLite 方式...")
o, _ = ssh("which sqlite3")
print(f"sqlite3: [{o}]")

if o.strip():
    DB = '/usr/local/x-ui/bin/x-ui.db'
    # 清空旧的
    ssh(f"sqlite3 {DB} 'delete from inbounds;'")
    
    settings = json.dumps({"clients": [{"id": UUID, "flow": "xtls-rprx-vision"}], "decryption": "none"}).replace("'","''")
    stream = json.dumps({
        "network": "tcp", "security": "reality",
        "realitySettings": {
            "dest": "www.cloudflare.com:443", "proxyProtocol": False,
            "method": "CHAHA20-POLY1305", "serverNames": ["www.cloudflare.com"],
            "privateKey": PRIV_KEY, "shortIds": [SHORT_ID]
        },
        "tcpSettings": {"acceptProxyProtocol": False, "header": {"type": "none"}}
    }).replace("'","''")
    sniffing = json.dumps({"enabled": True, "destOverride": ["http","tls"]}).replace("'","''")
    
    SQL = f"""INSERT INTO inbounds (remark,listen,port,protocol,settings,streamSettings,sniffing,enable)
VALUES ('VLESS-Reality','',{REALITY_PORT},'vless','{settings}','{stream}','{sniffing}',1);"""
    
    o, _ = ssh(f"sqlite3 {DB} \"{SQL}\" 2>&1")
    print(f"   写入: [{o}] [{_}]")
    
    # 验证
    o, _ = ssh(f"sqlite3 {DB} 'select id,remark,port,protocol from inbounds;'")
    print(f"   验证:\n{o}")
else:
    print("   sqlite3 没装上, 让我们直接用 x-ui 命令")
    o, _ = ssh("apt-get install -y sqlite3 2>&1 | tail -5")
    print(o)

# 6. 重启 + 验证端口
print("\n🔄 重启...")
ssh("x-ui restart 2>&1")
import time; time.sleep(3)

o, _ = ssh(f"ss -tlnp 2>/dev/null | grep {REALITY_PORT} || netstat -tlnp 2>/dev/null | grep {REALITY_PORT} || echo 'check x-ui log'")
print(f"\n📡 端口 {REALITY_PORT}: {o}")

o, _ = ssh("x-ui log 2>&1 | tail -10")
print(f"📋 日志: {o[:300]}")

print(f"\n{'='*65}")
print(f"✅ 完成!")
print(f"{'='*65}")
print(f"""
📡 YOUR_SERVER_IP

🔑 面板: http://YOUR_SERVER_IP:2053
   admin / YOUR_ADMIN_PASSWORD

🎯 Reality 节点:
   端口: {REALITY_PORT}
   UUID: {UUID}
   Flow: xtls-rprx-vision
   SNI: www.cloudflare.com
   ShortId: {SHORT_ID}
   🔑 PublicKey (客户端): {PUB_KEY}
""")
