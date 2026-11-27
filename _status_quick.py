import os, csv, psutil, time
from collections import Counter

BASE = r"."

total = 0; phone = 0; precise = 0; wa = 0
BL = ['charging','charger','shopping','mall','car dealership','restaurant','hospital','bank','school']
WL = ['battery','lithium','energy storage','electric vehicle','ev','solar','importer','exporter','wholesale','warehouse','manufacturer','factory','supplier']

for d in os.listdir(BASE):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'): continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if not os.path.exists(csvp): continue
    try:
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            for row in csv.DictReader(f):
                total += 1
                p = row.get('phone','').strip()
                c = row.get('category','').strip()
                w = row.get('whatsapp_link','').strip()
                text = (row.get('company','') + ' ' + c).lower()
                if p: phone += 1
                if w: wa += 1
                hit_bad = any(b in text for b in BL)
                hit_good = any(g in text for g in WL)
                if p and c and hit_good and not hit_bad: precise += 1
    except: pass

procs = [p for p in psutil.process_iter(['name']) if p.info['name'] and 'python' in p.info['name'].lower()]
r = psutil.virtual_memory()

print(f"""
========================================================
  STATUS REPORT - {time.strftime('%H:%M:%S')}
========================================================
  Total rows:       {total:>10,}
  Has phone:        {phone:>10,} ({phone*100//max(total,1)}%)
  Has WA link:      {wa:>10,} ({wa*100//max(total,1)}%)
  PRECISE (1M goal): {precise:>10,} ({precise*100//max(total,1)}%)
--------------------------------------------------------
  Need for 1M:      {max(0,1000000-precise):>10,}
  ETA:              {max(0,1000000-precise)/25000:.1f}h
--------------------------------------------------------
  RAM: {r.percent}% | Python procs: {len(procs)} | DL: {psutil.net_io_counters().bytes_recv/1024/1024/1024:.1f}GB
========================================================""")
