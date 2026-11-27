import paramiko
client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
print("🔌 Connecting to YOUR_SERVER_IP...")
try:
    client.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
    print("✅ Connected!")
    
    # Check OS
    stdin, stdout, stderr = client.exec_command("uname -a; cat /etc/os-release | head -4; echo '---'; free -h | head -2; nproc")
    print(stdout.read().decode())
    
    # Check if 3x-ui installed
    stdin, stdout, stderr = client.exec_command("which 3x-ui; 3x-ui version 2>/dev/null; systemctl status 3x-ui --no-pager 2>/dev/null | head -5")
    print("=== 3x-ui ===")
    print(stdout.read().decode()[:500])
    
    # Check if curl works
    stdin, stdout, stderr = client.exec_command("curl -sL https://raw.githubusercontent.com/mhsanaei/3x-ui/master/install.sh -o /tmp/3xui_install.sh && echo OK || echo FAIL")
    print(f"=== curl test: {stdout.read().decode()}")
    
    client.close()
except Exception as e:
    print(f"❌ Error: {e}")
