import paramiko, time

def ssh(cmd, timeout=30):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
    _, so, se = c.exec_command(cmd, timeout=timeout)
    o = so.read().decode('utf-8', errors='replace')
    e = se.read().decode('utf-8', errors='replace')
    c.close()
    return o.strip(), e.strip()

# 1. 停 → 确认 DB 清干净 → 重启
print("1️⃣ 重置 x-ui...")
ssh("systemctl stop x-ui")
time.sleep(2)
o, _ = ssh("rm -rf /usr/local/x-ui/bin/x-ui.db* /usr/local/x-ui/bin/*.db* 2>&1; ls /usr/local/x-ui/bin/ | grep db")
print(f"   清DB: {o}")

ssh("systemctl start x-ui")
time.sleep(4)

# 2. 看日志
o, _ = ssh("journalctl -u x-ui --no-pager -n 15 2>&1")
print(f"\n2️⃣ 日志:\n{o[:500]}")

# 3. 探测面板端口和状态
print("\n3️⃣ 面板探测...")
for port in [2053, 2053, 8080, 8000, 3000, 80]:
    for path in ['/', '/login', '/panel/login']:
        o, _ = ssh(f"curl -sI --max-time 4 http://YOUR_SERVER_IP:{port}{path} 2>&1 | head -5")
        if o and ('HTTP' in o or '200' in o or '302' in o or '403' in o):
            print(f"   http://127.0.0.1:{port}{path} → {o[:150]}")
            break

# 4. 看 DB 有没有被创建
o, _ = ssh("ls -la /usr/local/x-ui/bin/ 2>&1")
print(f"\n4️⃣ bin目录:\n{o[:400]}")

# 5. 如果 DB 还没创建，让用户手动开浏览器访问一次
# 或者用 x-ui 安装脚本重新初始化
print("\n5️⃣ 重新运行 x-ui install 初始化...")
o, _ = ssh("bash <(curl -sL https://raw.githubusercontent.com/mhsanaei/3x-ui/master/install.sh) << 'EOF'\n3\nEOF", timeout=120)
print(o[:500])
