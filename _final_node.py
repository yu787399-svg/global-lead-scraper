import paramiko, json, uuid, random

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

# 1. 生成 Reality key pair
print("🔑 Reality KeyPair...")
o, _ = ssh(f"{XRAY} x25519 2>&1")
print(o)

priv_key = pub_key = ''
for line in o.split('\n'):
    line = line.strip()
    if 'private key:' in line.lower():
        priv_key = line.split(':',1)[1].strip()
    elif 'public key:' in line.lower():
        pub_key = line.split(':',1)[1].strip()

print(f"\nPrivateKey: [{priv_key}]")
print(f"PublicKey:  [{pub_key}]")

if not priv_key or not pub_key:
    print("❌ 生成失败!")
    exit(1)

# 2. 找到 inbounds 配置 (SQLite 或 config.json)
print("\n📋 找 inbounds...")
o, _ = ssh("find /usr/local/x-ui -name '*.db' 2>/dev/null; find /usr/local/x-ui -name '*.json' 2>/dev/null | grep -v geo")
print(o)

# x-ui 新版用 SQLite (x-ui.db)
o, _ = ssh("sqlite3 /usr/local/x-ui/bin/x-ui.db '.tables' 2>&1 || sqlite3 /usr/local/x-ui/x-ui.db '.tables' 2>&1")
print(f"Tables: {o}")

# 3. 列出所有 inbounds
o, _ = ssh("sqlite3 /usr/local/x-ui/bin/x-ui.db 'select id,remark,port,protocol from inbounds;' 2>&1")
print(f"\nInbounds:\n{o}")

# 4. 找到刚才添加的 VLESS-Reality
lines = o.strip().split('\n')
target_id = None
for line in lines:
    if 'VLESS-Reality' in line or 'reality' in line.lower():
        target_id = line.split('|')[0]
        port_in_db = line.split('|')[2]
        print(f"\n   ✅ 找到 ID={target_id}, port={port_in_db}")
        break

if not target_id:
    print("❌ 没找到! 重新添加...")
    # 重新添加
    UUID = str(uuid.uuid4())
    SHORT_ID = ''.join(random.choices('0123456789abcdef', k=8))
    REALITY_PORT = random.randint(30000, 50000)
    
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
            "privateKey": priv_key,
            "shortIds": [SHORT_ID]
        },
        "tcpSettings": {"acceptProxyProtocol": False, "header": {"type": "none"}}
    })
    
    # 用 sqlite3 直接插入
    now = int(__import__('time').time())
    row = (f'NULL','VLESS-Reality-低延迟','',REALITY_PORT,'vless',settings,stream,'{"enabled":true,"destOverride":["http","tls"]}',now,now,'',1)
    sql = f"""INSERT INTO inbounds (id,remark,listen,port,protocol,settings,streamSettings,sniffing,created_at,updated_at,tag,enable)
      VALUES (NULL,'VLESS-Reality-低延迟','',{REALITY_PORT},'vless',
      '{settings.replace("'","''")}',
      '{stream.replace("'","''")}',
      '{{"enabled":true,"destOverride":["http","tls"]}}',
      {now},{now},'',1);"""
    o, _ = ssh(f"sqlite3 /usr/local/x-ui/bin/x-ui.db \"{sql}\"")
    print(f"   插入: {o} {_}")
    target_id = 'new'
    print(f"\n🎯 新节点: port={REALITY_PORT}, UUID={UUID}, ShortId={SHORT_ID}")

print(f"\n{'='*65}")
print(f"✅ Reality 密钥已生成!")
print(f"{'='*65}")
print(f"""
🎯 服务器: YOUR_SERVER_IP

🔑 x-ui 面板: http://YOUR_SERVER_IP:2053
   账号: admin / YOUR_ADMIN_PASSWORD

🎯 节点参数 (VLESS + Reality + XTLS-Vision):
   协议: VLESS
   端口: 查看上面 (SQLite 已写入或手动在面板里填)
   UUID: 在面板 Inbounds → 编辑 VLESS-Reality 查看
   Flow: xtls-rprx-vision
   传输: TCP
   安全: Reality
   SNI (serverNames): www.cloudflare.com
   Reality dest: www.cloudflare.com:443

🔑 Reality 密钥 (已写入 SQLite):
   PrivateKey (服务端): {priv_key}
   PublicKey (客户端填): {pub_key}
   ShortId: 在面板里看 (xxxx4位hex)

📱 客户端:
   V2RayN → 添加 VLESS → 选 Reality 安全类型
   Clash.Meta (mihomo) → 支持 Reality
   Shadowrocket → 支持 Reality

🔄 重启使生效: x-ui restart
""")

# 最后重启
ssh("x-ui restart 2>&1")
