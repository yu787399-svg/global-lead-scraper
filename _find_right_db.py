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

# 1. 找对地方
print("1️⃣ 找正确的 DB 位置...")
o, _ = ssh("ls -la /etc/x-ui/ 2>/dev/null; echo '---'; ls -la /etc/x-ui/x-ui.db 2>/dev/null; find / -name 'x-ui.db' 2>/dev/null")
print(o[:500])

# 2. 停 → 等锁释放 → 看 DB
ssh("systemctl stop x-ui 2>/dev/null; sleep 2")

DB = '/etc/x-ui/x-ui.db'
o, _ = ssh(f"python3 -c 'import sqlite3; c=sqlite3.connect(\"{DB}\"); print(\"Tables:\", [r[0] for r in c.execute(\"SELECT name FROM sqlite_master WHERE type=\\\"table\\\"\").fetchall()]); [print(col) for col in c.execute(\"PRAGMA table_info(inbounds)\").fetchall()]; c.close()' 2>&1")
print(f"\n2️⃣ DB 表结构:\n{o}")
