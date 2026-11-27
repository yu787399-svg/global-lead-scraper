import paramiko

def ssh(cmd, timeout=30):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
    _, so, se = c.exec_command(cmd, timeout=timeout)
    o = so.read().decode('utf-8', errors='replace')
    e = se.read().decode('utf-8', errors='replace')
    c.close()
    return o.strip(), e.strip()

# 1. 找所有可能的 db 文件
print("🔍 找 DB 文件...")
o, _ = ssh("find /usr/local/x-ui -name '*.db' -o -name '*.sqlite' 2>/dev/null; ls -la /usr/local/x-ui/bin/*.db 2>/dev/null; ls /usr/local/x-ui/bin/ 2>/dev/null")
print(o)

# 2. 用 Python 找
print("\n🔍 Python 找 DB...")
REMOTE = """
import os, glob
for root, dirs, files in os.walk('/usr/local/x-ui'):
    for f in files:
        if f.endswith('.db') or f.endswith('.sqlite'):
            p = os.path.join(root, f)
            print(f"DB: {p} ({os.path.getsize(p)} bytes)")
        if 'config' in f.lower() and f.endswith('.json'):
            p = os.path.join(root, f)
            print(f"CFG: {p} ({os.path.getsize(p)} bytes)")
"""
c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
sftp = c.open_sftp()
with sftp.file('/tmp/_find_db.py', 'w') as f:
    f.write(REMOTE)
sftp.close()
c.close()

o, _ = ssh("python3 /tmp/_find_db.py", timeout=15)
print(o)

# 3. 试试直接 curl 面板 API (x-ui 可能用的不是 SQLite)
print("\n🔌 面板 API 探测...")
for port in [2053, 2053, 8080, 80, 443]:
    for path in ['', '/login', '/panel', '/panel/login']:
        o, _ = ssh(f"curl -sI --max-time 5 http://YOUR_SERVER_IP:{port}{path} 2>&1 | head -3")
        if o and ('200' in o or '302' in o or '405' in o):
            print(f"   http://127.0.0.1:{port}{path} → {o[:100]}")

# 4. 看 config.json 找面板端口
print("\n📋 看配置...")
o, _ = ssh("cat /usr/local/x-ui/bin/config.json 2>/dev/null || cat /usr/local/x-ui/config.json 2>/dev/null || echo NO_CONFIG")
print(o[:500])

# 5. 看 x-ui 日志
print("\n📋 x-ui 日志...")
o, _ = ssh("journalctl -u x-ui --no-pager -n 20 2>&1")
print(o[:500])
