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

# 1. 停服务 + 删坏DB
print("1️⃣ 停 x-ui + 删损坏的DB...")
o, _ = ssh("systemctl stop x-ui 2>&1; sleep 2; rm -f /usr/local/x-ui/bin/x-ui.db /usr/local/x-ui/bin/x-ui.db-journal; ls -la /usr/local/x-ui/bin/x-ui.db 2>&1")
print(o)

# 2. 启动 (自动初始化新DB)
print("\n2️⃣ 启动 x-ui (自动初始化)...")
o, _ = ssh("systemctl start x-ui; sleep 3; systemctl status x-ui --no-pager 2>&1 | head -10")
print(o[:400])

# 3. 看 DB 和表结构
print("\n3️⃣ 新 DB 结构...")
o, _ = ssh("ls -la /usr/local/x-ui/bin/x-ui.db; python3 -c 'import sqlite3; c=sqlite3.connect(\"/usr/local/x-ui/bin/x-ui.db\"); print(c.execute(\"SELECT name FROM sqlite_master WHERE type=\\\"table\\\"\").fetchall())'")
print(o[:500])

# 4. 用 x-ui 的 CLI 直接改密码（避开交互式菜单）
# x-ui 有 setting 子命令
print("\n4️⃣ 用 x-ui CLI 显示/设置登录...")
o, _ = ssh("echo '' | x-ui setting -show 2>&1 | head -20")
print(o[:500])

# 5. 确保端口 2053 + admin/YOUR_ADMIN_PASSWORD
o, _ = ssh("x-ui setting -username admin -password YOUR_ADMIN_PASSWORD -webPort 2053 2>&1 | head -10; echo done")
print(o[:300])

# 6. 再启动
ssh("systemctl restart x-ui; sleep 2")

# 7. 检查
print("\n5️⃣ 检查面板...")
o, _ = ssh("curl -s -X POST http://YOUR_SERVER_IP:2053/login -H 'Content-Type: application/json' -d '{\"username\":\"admin\",\"password\":\"YOUR_ADMIN_PASSWORD\"}' 2>&1")
print(f"登录: {o.strip()[:200]}")

# 8. 状态
o, _ = ssh("systemctl status x-ui --no-pager 2>&1 | head -8; ss -tlnp | grep -E '(2053|41147)'")
print(f"\n6️⃣ 服务状态:\n{o[:300]}")
