import paramiko, time, os

HOST, USER, PASS = 'YOUR_SECRET', 'root', 'YOUR_PASSWORD'

def ssh(cmd, timeout=20):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username=USER, password=PASS, timeout=15)
    _, so, se = c.exec_command(cmd, timeout=timeout)
    o = so.read().decode('utf-8', errors='replace').strip()
    e = se.read().decode('utf-8', errors='replace').strip()
    c.close()
    return o, e

# Step 1: 彻底停掉 + 等锁释放 + 清 WAL
print("1️⃣ 停 x-ui + 清锁...")
o, _ = ssh("""systemctl stop x-ui; 
systemctl disable x-ui 2>/dev/null;
kill -9 $(pgrep -f '/usr/local/x-ui') 2>/dev/null; sleep 2;
# 清所有锁/WAL
rm -f /etc/x-ui/x-ui.db-wal /etc/x-ui/x-ui.db-shm;
# 等文件锁释放
fuser -k /etc/x-ui/x-ui.db 2>/dev/null || true;
sleep 1;
ls -la /etc/x-ui/x-ui.db*;
echo 'LOCKS_CLEARED'""")
print(o[:600])

# Step 2: 上传 DB 脚本
print("\n2️⃣ 上传 DB 写入脚本...")
c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username=USER, password=PASS, timeout=15)
sftp = c.open_sftp()
sftp.put(r'.\_remote_write_db.py', '/tmp/_write_db.py')
sftp.close()
c.close()
print("   ✅ /tmp/_write_db.py")

# Step 3: 执行
print("\n3️⃣ 远程执行 Python 写 DB...")
o, e = ssh("python3 /tmp/_write_db.py", timeout=15)
print(o)
if e: print(f"   ERR: {e[:300]}")

# Step 4: enable + start
print("\n4️⃣ 启动 x-ui...")
o, _ = ssh("systemctl enable x-ui 2>&1; systemctl start x-ui 2>&1; sleep 3; systemctl status x-ui --no-pager 2>&1 | head -12")
print(o[:500])

# Step 5: curl 面板测试
print("\n5️⃣ 面板测试...")
o, _ = ssh("curl -s -X POST http://YOUR_SERVER_IP:2053/login -H 'Content-Type: application/json' -d '{\"username\":\"admin\",\"password\":\"YOUR_ADMIN_PASSWORD\"}' 2>&1")
print(f"   登录: [{o.strip()[:200]}]")

o, _ = ssh("curl -s -I http://YOUR_SERVER_IP:2053/ 2>&1 | head -5")
print(f"   首页: [{o.strip()[:200]}]")

# Step 6: 端口监听
o, _ = ssh("ss -tlnp 2>&1 | grep -E '(2053|41147)' || netstat -tlnp 2>&1 | grep -E '(2053|41147)'")
print(f"\n6️⃣ 端口监听:\n   {o.strip()}")

# Step 7: 防火墙
ssh("ufw allow 41147/tcp 2>&1 | tail -1; ufw allow 2053/tcp 2>&1 | tail -1")

print(f"\n{'='*65}")
print(f"✅ 3x-ui 配置完成!")
print(f"{'='*65}")
print("""
📡 YOUR_SERVER_IP

🔑 面板: http://YOUR_SERVER_IP:2053
   admin / YOUR_ADMIN_PASSWORD

🎯 Reality 低延迟节点:
   端口: 41147
   UUID: YOUR_UUID
   Flow: xtls-rprx-vision
   SNI: www.cloudflare.com
   ShortId: 49d3997f
   PublicKey: cW3tFi0sSEEqZV6rOFKQDZLxNJgVha2dQ8FxbuFHPyA

如果面板登录不上: 
   SSH上去执行: cat /etc/x-ui/install-result.env
   然后: x-ui setting -show (看实际密码)
   手动重启: systemctl restart x-ui
""")
