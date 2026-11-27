import paramiko, time, json, uuid, random, string

def ssh(cmd, timeout=60):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
    _, so, se = c.exec_command(cmd, timeout=timeout)
    o = so.read().decode('utf-8', errors='replace')
    e = se.read().decode('utf-8', errors='replace')
    c.close()
    return o.strip(), e.strip()

# 1. 下载 xray (静态编译版, 64位)
print("📥 下载 xray...")
o, _ = ssh("""cd /tmp && \
curl -sL --max-time 30 https://github.com/XTLS/Xray-core/releases/download/v25.1.05/Xray-linux-64.zip -o xray.zip && \
ls -la xray.zip && unzip -o xray.zip -d /usr/local/bin/ && \
chmod +x /usr/local/bin/xray && \
xray version""", timeout=90)
print(o[:500])

# 2. 生成 Reality key pair
print("\n🔑 Reality KeyPair...")
o, _ = ssh("xray x25519 2>&1")
print(o[:300])

priv_key = pub_key = ''
for line in o.split('\n'):
    line = line.strip()
    if 'private key:' in line.lower():
        priv_key = line.split(':',1)[1].strip()
    elif 'public key:' in line.lower():
        pub_key = line.split(':',1)[1].strip()

if not priv_key:
    # 换个方式
    o, _ = ssh("xray generate reality 2>&1 || xray help 2>&1 | head -20")
    print(f"   备用: {o[:300]}")

print(f"\n   ✅ PrivateKey: {priv_key}")
print(f"   ✅ PublicKey:  {pub_key}")

# 3. 读取当前 inbounds
print("\n📋 当前 inbounds...")
o, _ = ssh("cat /usr/local/x-ui/bin/config.json 2>/dev/null | python3 -m json.tool 2>/dev/null || cat /usr/local/x-ui/bin/config.json 2>/dev/null | head -100")
print(o[:800])

# 4. 更新 config.json 里的 Reality privateKey
# 先找 inbound 配置路径
o, _ = ssh("find /usr/local/x-ui -name '*.db' -o -name 'config.json' 2>/dev/null; ls /usr/local/x-ui/bin/")
print(f"\n🔍 配置文件: {o[:400]}")

# x-ui 通常用 SQLite 存 inbounds
o, _ = ssh("cat /usr/local/x-ui/bin/config.json 2>/dev/null")
print(f"\n当前 config.json:\n{o[:1000]}")
