"""批量升级 CSV 表头 — 加 phone/email/website/place_url"""
import os, csv

BASE = r"."
FIELDS = ['country','city','company','phone','email','category','website','address','query','source','first_seen','place_url']

fixed = 0
for d in os.listdir(BASE):
    dpath = os.path.join(BASE, d)
    if not os.path.isdir(dpath) or d.startswith('_'): continue
    csvp = os.path.join(dpath, d + '_energy.csv')
    if not os.path.exists(csvp): continue
    
    # 读旧表头
    with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
        first = f.readline().strip()
        existing = first.split(',')
        missing = [f for f in ['phone','email','website','place_url'] if f not in existing]
    
    if missing:
        # 读旧数据
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            old = list(csv.DictReader(f))
        
        # 重写
        with open(csvp, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            for r in old:
                for ff in FIELDS:
                    if ff not in r: r[ff] = ''
                w.writerow(r)
        
        print(f"  ✅ {d}: 加 {missing} ({len(old):,} 行)")
        fixed += 1

print(f"\n✅ 升级完成: {fixed} 个文件")
