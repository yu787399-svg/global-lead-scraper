import json, os, psutil

BASE = r"."

procs = [p for p in psutil.process_iter(['pid','name']) if p.info['name'] and 'python' in p.info['name'].lower()]
print(f"Python procs: {len(procs)}")
for p in procs:
    try:
        mem = p.memory_info().rss // 1024 // 1024
        pid = p.info['pid']
        print(f"  PID {pid}: {mem}MB")
    except: pass

done_file = os.path.join(BASE, "_scraped_urls.json")
if os.path.exists(done_file):
    with open(done_file, 'r', encoding='utf-8') as f:
        d = json.load(f)
    print(f"\ndone_urls: {len(d):,}")
else:
    print("\ndone_urls: NOT FOUND")

total = 0
for dp in os.listdir(BASE):
    full = os.path.join(BASE, dp)
    if os.path.isdir(full) and not dp.startswith('_'):
        csvp = os.path.join(full, dp + '_energy.csv')
        if os.path.exists(csvp):
            try:
                total += sum(1 for _ in open(csvp,'r',encoding='utf-8-sig',errors='replace')) - 1
            except: pass
print(f"Total CSV rows: {total:,}")

r = psutil.virtual_memory()
print(f"RAM: {r.percent}%")
