import sqlite3, json, sys

DB = "/etc/x-ui/x-ui.db"
TARGET_PORT = 36127
TARGET_UUID = "YOUR_UUID"

conn = sqlite3.connect(DB)
cur = conn.cursor()

cur.execute("SELECT id, remark, port, protocol FROM inbounds")
rows = cur.fetchall()
print("=== 当前 inbounds (%d个) ===" % len(rows))
for r in rows:
    print("  ID=%s PORT=%s PROTO=%s REMARK=%s" % (r[0], r[2], r[3], r[1]))

# 删除除 api tunnel (62789) 和目标端口 (36127) 之外的所有
keep = [62789, TARGET_PORT]
del_cnt = 0
for r in rows:
    if r[2] not in keep:
        cur.execute("DELETE FROM inbounds WHERE id=?", (r[0],))
        print("  DEL ID=%s PORT=%s" % (r[0], r[2]))
        del_cnt += 1

# 确保 port=36127 有正确的 UUID 和无 TLS 配置
cur.execute("SELECT id, settings, streamSettings FROM inbounds WHERE port=?", (TARGET_PORT,))
row = cur.fetchone()
if row:
    rid = row[0]
    try:
        s = json.loads(row[1]) if isinstance(row[1], str) else row[1]
    except:
        s = {}
    s["clients"] = [{"id": TARGET_UUID, "email": "5x07gag4", "flow": ""}]
    s["decryption"] = "none"
    
    try:
        ss = json.loads(row[2]) if isinstance(row[2], str) else row[2]
    except:
        ss = {}
    ss["network"] = "tcp"
    ss["security"] = "none"
    ss["tcpSettings"] = {"acceptProxyProtocol": False, "header": {"type": "none"}}
    
    cur.execute("UPDATE inbounds SET settings=?, streamSettings=? WHERE id=?", 
                (json.dumps(s), json.dumps(ss), rid))
    print("
✅ port=%s 已更新" % TARGET_PORT)
    print("   settings: %s" % json.dumps(s))
    print("   streamSettings: %s" % json.dumps(ss))
else:
    # 不存在，插入一个新的
    now = int(time.time())
    s = json.dumps({"clients": [{"id": TARGET_UUID, "email": "5x07gag4", "flow": ""}], "decryption": "none"})
    ss = json.dumps({"network": "tcp", "security": "none", "tcpSettings": {"acceptProxyProtocol": False, "header": {"type": "none"}}})
    cur.execute("INSERT INTO inbounds (remark, port, protocol, settings, streamSettings, sniffing, enable) VALUES (?,?,?,?,?,?,1)",
                ("VLESS-RAW-36127", TARGET_PORT, "vless", s, ss, json.dumps({"enabled": False})))
    print("
✅ 新增 port=%s" % TARGET_PORT)

conn.commit()

cur.execute("SELECT id, port, protocol FROM inbounds")
final = cur.fetchall()
print("
=== 清理后 (%d个) ===" % len(final))
for r in final:
    print("  ID=%s PORT=%s PROTO=%s" % (r[0], r[1], r[2]))

conn.close()
print("
✅ 完成! 删除了 %d 个坏节点" % del_cnt)
