import paramiko, time

def ssh(cmd, timeout=180):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode('utf-8', errors='replace')
    err = stderr.read().decode('utf-8', errors='replace')
    client.close()
    return out, err

# Step 1: 安装
print("📦 Step 1: 安装 3x-ui...")
out, err = ssh("bash /tmp/3xui_install.sh", timeout=300)
print("STDOUT:", out.strip()[-800:])
if err: print("STDERR:", err.strip()[-300:])

# Step 2: 状态
print("\n🔍 Step 2: 检查状态...")
out, err = ssh("systemctl status 3x-ui --no-pager 2>&1 | head -15; echo '==='; 3x-ui version 2>&1; echo '==='; curl -s http://YOUR_SERVER_IP:2053/login -X POST -H 'Content-Type: application/json' -d '{\"username\":\"admin\",\"password\":\"YOUR_ADMIN_PASSWORD\"}'")
print(out.strip()[:800])

# Step 3: Reality keys
print("\n🔑 Step 3: Reality KeyPair...")
out, err = ssh("which xray || apt-get update && apt-get install -y xray 2>&1 | tail -5; xray x25519 2>&1")
print(out.strip()[:500])
