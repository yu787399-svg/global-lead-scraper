import sqlite3, json, glob, os, sys

TARGET_PORT = 36127
TARGET_UUID = "YOUR_UUID"

db_path = None
for p in glob.glob("/usr/local/x-ui/**/*.db", recursive=True) + ["/usr/local/x-ui/bin/x-ui.db", "/usr/local/x-ui/x-ui.db"]:
    if os.path.exists(p):
        db_path = p
        break

if not db_path:
    print("NO_DB")
    sys.exit(1)

print("DB:", db_path)
conn = sqlite3.connect(db_path)
cur = conn.cursor()

cur.execute("SELECT id, remark, port, protocol FROM inbounds")
rows = cur.fetchall()
print("CURRENT:", len(rows))
for r in rows:
    print("  ID=%s PORT=%s PROTO=%s REMARK=%s" % (r[0], r[2], r[3], r[1]))

# 只留 api tunnel (62789) + port 36127
keep = [62789, TARGET_PORT]
for r in rows:
    if r[2] not in keep:
        cur.execute("DELETE FROM inbounds WHERE id=?", (r[0],))
        print("  DEL ID=%s PORT=%s" % (r[0], r[2]))

# 更新 port 36127 的 UUID
cur.execute("SELECT id, settings FROM inbounds WHERE port=?", (TARGET_PORT,))
row = cur.fetchone()
if row:
    rid = row[0]
    try:
        s = json.loads(row[1]) if isinstance(row[1], str) else row[1]
    except Exception:
        s = {}
    s["clients"] = [{"id": TARGET_UUID, "email": "5x07gag4", "flow": ""}]
    s["decryption"] = "none"
    cur.execute("UPDATE inbounds SET settings=? WHERE id=?", (json.dumps(s), rid))
    print("UPDATED port=%s clients=%s" % (TARGET_PORT, s["clients"]))

conn.commit()
cur.execute("SELECT id, port, protocol FROM inbounds")
final = cur.fetchall()
print("AFTER:", len(final))
for r in final:
    print("  ID=%s PORT=%s PROTO=%s" % (r[0], r[1], r[2]))
conn.close()
print("DONE")
