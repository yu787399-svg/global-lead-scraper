"""一次性升级所有 CSV 表头 — 只跑一次"""
import os, csv, time

BASE = r"."
FIELDS = ['country','city','company','phone','email','category','website','address','query','source','first_seen','place_url']

fixed = 0
total_rows = 0
t0 = time.time()

for d in sorted(os.listdir(BASE)):
    dpath = os.path.join(BASE, d)
    if not os.path.isdir(dpath) or d.startswith('_'): continue
    csvp = os.path.join(dpath, d + '_energy.csv')
    if not os.path.exists(csvp): continue
    if os.path.getsize(csvp) == 0: continue
    
    # 读旧表头
    with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
        first = f.readline().strip()
        old_fields = first.split(',')
    
    # 检查是否需要升级
    missing = [ff for ff in ['phone','email','website','place_url'] if ff not in old_fields]
    if not missing and old_fields == FIELDS:
        continue  # 已经是新格式
    
    # 读所有行
    with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
        reader = csv.DictReader(f)
        old_rows = list(reader)
    
    # 构造新行
    new_rows = []
    for r in old_rows:
        new_r = {}
        for ff in FIELDS:
            new_r[ff] = r.get(ff, '') if r.get(ff, '') is not None else ''
        new_rows.append(new_r)
    
    # 写回
    with open(csvp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(new_rows)
    
    fixed += 1
    total_rows += len(new_rows)
    print(f"  ✅ {d}: {len(new_rows):,} 行 | 加 {missing}")

print(f"\n✅ 升级完成: {fixed} 个文件, {total_rows:,} 行 | {time.time()-t0:.1f}s")
