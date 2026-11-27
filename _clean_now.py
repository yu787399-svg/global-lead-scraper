"""清理：从现有 CSV 里删掉电池回收 + 充电站数据"""
import os, csv

BASE = r"."
FIELDS = ['country','city','company','phone','email','category','website','address','query','source','first_seen','place_url']

# 要删掉的关键词（检查 company + category + query）
REMOVE = [
    # 电池回收
    'recycling', 'recycler', 'battery recycling', 'lithium recycling',
    '電池回收', '电池回收', '回收',
    # EV 充电站
    'charging station', 'ev charging', 'supercharger', 'charger',
    'chargepoint', 'blink charging',
    '充电桩', '充電站', '充電樁', '充电站',
]

def should_remove(row):
    text = (row.get('company','') + ' ' + row.get('category','') + ' ' + row.get('query','')).lower()
    for kw in REMOVE:
        if kw.lower() in text:
            return True, kw
    return False, None

total_orig = 0
total_kept = 0
total_removed = 0
removed_detail = {}

for d in sorted(os.listdir(BASE)):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'): continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if not os.path.exists(csvp) or os.path.getsize(csvp) < 50: continue
    
    orig = 0; kept = 0; rem = 0
    rows = []
    
    with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
        r = csv.DictReader(f)
        fieldnames = r.fieldnames or FIELDS
        for row in r:
            orig += 1
            ok, kw = should_remove(row)
            if ok:
                rem += 1
                removed_detail[kw] = removed_detail.get(kw, 0) + 1
            else:
                rows.append(row)
                kept += 1
    
    if rem > 0:
        with open(csvp, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(rows)
    
    total_orig += orig
    total_kept += kept
    total_removed += rem
    
    if rem > 0:
        print(f"  {d:25s} {orig:>7,} → {kept:>7,}  (删 {rem:,})")

print(f"\n{'='*60}")
print(f"📊 清理汇总")
print(f"   原始: {total_orig:,}")
print(f"   删除: {total_removed:,} ({total_removed*100/max(total_orig,1):.1f}%)")
print(f"   保留: {total_kept:,}")

if removed_detail:
    print(f"\n   删除原因:")
    for kw, cnt in sorted(removed_detail.items(), key=lambda x:-x[1]):
        print(f"     {cnt:>7,}  ← {kw}")
