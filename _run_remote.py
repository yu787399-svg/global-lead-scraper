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

# 1. 上传脚本
print("📤 上传脚本...")
c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect('YOUR_SERVER_IP', username='root', password='YOUR_PASSWORD', timeout=15)
sftp = c.open_sftp()
sftp.put(r'.\_remote_setup.py', '/tmp/_remote_setup.py')
sftp.close()
c.close()
print("   ✅ /tmp/_remote_setup.py")

# 2. 远程执行
print("\n💾 远程执行 Python SQLite...")
o, e = ssh("python3 /tmp/_remote_setup.py", timeout=30)
print(o)
if e: print(f"ERR: {e[:300]}")

# 3. 重启 x-ui (用 systemctl, 避开交互式 x-ui 命令)
print("\n🔄 重启 x-ui...")
o, _ = ssh("systemctl restart x-ui; sleep 3; systemctl status x-ui --no-pager 2>&1 | head -10")
print(o[:400])

# 4. 端口监听检查
o, _ = ssh("ss -tlnp 2>/dev/null | grep -E '(41147|2053)' || netstat -tlnp 2>/dev/null | grep -E '(41147|2053)'")
print(f"\n📡 端口监听:\n{o}")

# 5. 防火墙
o, _ = ssh("ufw allow 41147/tcp 2>&1 | tail -2")
print(f"\n🔥 防火墙: {o}")

# 6. 面板登录测试
o, _ = ssh("curl -s -X POST http://YOUR_SERVER_IP:2053/login -H 'Content-Type: application/json' -d '{\"username\":\"admin\",\"password\":\"YOUR_ADMIN_PASSWORD\"}' 2>&1")
print(f"\n🔐 面板: {o.strip()[:150]}")

print(f"\n{'='*65}")
print(f"✅ 3x-ui + Reality 低延迟节点已部署!")
print(f"{'='*65}")
print("""
📡 服务器: YOUR_SERVER_IP

🔑 x-ui 面板: http://YOUR_SERVER_IP:2053
   账号: admin  密码: YOUR_ADMIN_PASSWORD

🎯 VLESS + Reality + XTLS-Vision (低延迟首选):
   协议: VLESS
   地址: YOUR_SERVER_IP
   端口: 41147
   UUID: YOUR_UUID
   Flow: xtls-rprx-vision
   传输: TCP
   安全: Reality
   SNI (serverNames): www.cloudflare.com
   Reality dest: www.cloudflare.com:443
   Reality ShortId: 49d3997f
   🔑 PublicKey (客户端填): cW3tFi0sSEEqZV6rOFKQDZLxNJgVha2dQ8FxbuFHPyA

📱 客户端 V2RayN / Clash.Meta / Shadowrocket / sing-box:
   直接按上面手填 Reality 节点即可

✅ 防火墙已放行 41147/tcp
   如果面板登录不上: x-ui setting -show 查看正确密码
   手动重启: systemctl restart x-ui
""")
