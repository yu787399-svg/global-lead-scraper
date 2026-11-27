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

# 1. 看完整的崩溃日志
print("1️⃣ 完整崩溃日志:")
o, _ = ssh("journalctl -u x-ui --no-pager -n 30 2>&1")
print(o)

# 2. 停 x-ui, 跑官方 install 重新初始化
print("\n2️⃣ 重新安装 x-ui (保留已有文件, 重建DB):")
o, _ = ssh("systemctl stop x-ui 2>&1; sleep 2; ps aux | grep x-ui | grep -v grep", timeout=15)
print(f"   进程: {o}")

# 3. 跑 install 脚本 (选项3 = 修复/重装)
o, _ = ssh("bash <(curl -sL https://raw.githubusercontent.com/mhsanaei/3x-ui/master/install.sh) 2>&1 | tee /tmp/xui_install.log << 'INNEREOF'\n3\nINNEREOF\necho 'DONE'", timeout=60)
print(o[:600])

# 4. 如果不行, 用选项1 (安装)
o, _ = ssh("grep -i 'error\|failed\|db\|sqlite\|table' /tmp/xui_install.log 2>/dev/null | head -20", timeout=10)
print(f"\n3️⃣ 安装日志 grep error/db:\n{o}")
