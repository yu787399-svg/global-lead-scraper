import os, csv, psutil, time
BASE = r"."

def cnt():
    t = 0; p = 0
    for d in os.listdir(BASE):
        dp = os.path.join(BASE, d)
        if not os.path.isdir(dp) or d.startswith('_'): continue
        csvp = os.path.join(dp, d + '_energy.csv')
        if os.path.exists(csvp):
            with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
                r = csv.DictReader(f)
                for row in r:
                    t += 1
                    if row.get('phone','').strip(): p += 1
    return t, p

print("=== Checking crawler status ===")
procs = [p for p in psutil.process_iter(['name']) if p.info['name'] and 'python' in p.info['name'].lower()]
print(f"Python processes: {len(procs)}")

r = psutil.virtual_memory()
print(f"RAM: {r.percent}% ({r.used//1024//1024}MB)")

c1, p1 = cnt()
print(f"T0: {c1:,} rows, {p1:,} phones")
print("Waiting 60s...")
time.sleep(60)
c2, p2 = cnt()
delta = c2 - c1
print(f"T1: {c2:,} rows, {p2:,} phones")
print(f"Delta: +{delta} in 60s = {delta}/min = {delta*60}/hour")
print(f"Phone rate: {p2*100//max(c2,1)}%")
