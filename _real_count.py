import os, csv, psutil

BASE = r"."

total = 0
countries = 0
top = []

for d in sorted(os.listdir(BASE)):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'):
        continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if os.path.exists(csvp):
        try:
            c = sum(1 for _ in open(csvp, 'r', encoding='utf-8-sig', errors='replace')) - 1
            total += c
            countries += 1
            top.append((d, c))
        except:
            pass

top.sort(key=lambda x: -x[1])

print(f"=== REAL COUNT ===")
print(f"Countries: {countries}")
print(f"Total rows: {total:,}")
print(f"\nTop 15 countries:")
for name, c in top[:15]:
    print(f"  {name:30s}: {c:>8,}")
print(f"\nBottom 10:")
for name, c in top[-10:]:
    print(f"  {name:30s}: {c:>8,}")

# 进程
procs = [p for p in psutil.process_iter(['pid', 'name']) if p.info['name'] and 'python' in p.info['name'].lower()]
print(f"\nPython procs: {len(procs)}")
for p in procs:
    try:
        mem = p.memory_info().rss // 1024 // 1024
        pid = p.info['pid']
        print(f"  PID {pid}: {mem}MB")
    except:
        pass

r = psutil.virtual_memory()
print(f"\nRAM: {r.percent}% ({r.used//1024//1024}MB)")
print(f"DL: {psutil.net_io_counters().bytes_recv/1024/1024/1024:.1f}GB")

# queue 和 done
qf = os.path.join(BASE, '_global_queue.json')
df = os.path.join(BASE, '_scraped_urls.json')
if os.path.exists(qf):
    import json
    q = json.load(open(qf, 'r', encoding='utf-8'))
    print(f"\nQueue remaining: {len(q):,} URLs")
if os.path.exists(df):
    d = json.load(open(df, 'r', encoding='utf-8'))
    print(f"Already scraped: {len(d):,} URLs")
