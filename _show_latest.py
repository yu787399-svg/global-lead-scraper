import csv, os, time

BASE = r"."

latest = None
latest_time = 0
for d in os.listdir(BASE):
    if not os.path.isdir(os.path.join(BASE, d)) or d.startswith('_'): continue
    csvp = os.path.join(BASE, d, d + '_energy.csv')
    if not os.path.exists(csvp): continue
    st = os.stat(csvp)
    if st.st_mtime > latest_time:
        latest_time = st.st_mtime
        latest = csvp

if latest:
    dname = os.path.basename(os.path.dirname(latest))
    print(f"最新 CSV: {dname} ({time.strftime('%H:%M:%S', time.localtime(latest_time))})")
    with open(latest, 'r', encoding='utf-8-sig', errors='replace') as f:
        reader = csv.DictReader(f)
        print(f"表头: {reader.fieldnames}")
        for i, row in enumerate(reader):
            if i >= 5: break
            name = row.get('company','')[:40]
            phone = row.get('phone','')[:20] or '无'
            cat = row.get('category','')[:30] or '无'
            web = row.get('website','')[:30] or '无'
            addr = row.get('address','')[:40]
            print(f"  🏢 {name}")
            print(f"    📞 {phone}")
            print(f"    🏷️  {cat}")
            print(f"    🌐 {web}")
            print(f"    📍 {addr}")
            print()
