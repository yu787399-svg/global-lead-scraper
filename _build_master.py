"""
全局汇总表生成 — 遍历所有国家文件夹合并成一张master表
输出: 全球储能电动车企业汇总.csv
"""
import os, csv, json
from collections import Counter

BASE = r'.'
MASTER = os.path.join(BASE, '_全球储能电动车企业汇总.csv')

FIELDS = ['country','city','company','phone','category','address','query','source','first_seen','place_url']

# 充电站关键词(跳过)
SKIP_CATS = {'EV充电'}
SKIP_KW = ['charging','charger','charging station','ev charging','charge point','ladestation',
           '充电','充电桩','充电站','换电','شارj','محطة شحن','зарядка']

print("📊 扫描所有国家文件夹...")

all_rows = []
seen_keys = set()
country_counts = Counter()
cat_counts = Counter()
skip_count = 0

for fname in sorted(os.listdir(BASE)):
    fpath = os.path.join(BASE, fname)
    if not os.path.isdir(fpath):
        continue
    
    csv_files = [f for f in os.listdir(fpath) if f.endswith('.csv') and not f.endswith('.bak')]
    if not csv_files:
        continue
    
    for csv_f in csv_files:
        csv_path = os.path.join(fpath, csv_f)
        try:
            with open(csv_path, 'r', encoding='utf-8-sig', errors='replace') as f:
                reader = csv.DictReader(f)
                for r in reader:
                    # 跳过充电站
                    cat = r.get('category','')
                    if cat in SKIP_CATS:
                        skip_count += 1
                        continue
                    
                    # 内容里有充电关键词也跳过
                    text = (r.get('company','') + r.get('category','') + r.get('address','')).lower()
                    is_charge = False
                    for kw in SKIP_KW:
                        if kw.lower() in text:
                            is_charge = True
                            break
                    if is_charge:
                        skip_count += 1
                        continue
                    
                    # 去重
                    key = (r.get('company','').lower(), (r.get('phone') or '').lower())
                    if key in seen_keys:
                        continue
                    seen_keys.add(key)
                    
                    row = {k: r.get(k,'') for k in FIELDS}
                    if not row.get('country'):
                        row['country'] = fname
                    all_rows.append(row)
                    country_counts[row['country']] += 1
                    cat_counts[cat] += 1
        except Exception as e:
            print(f"  ⚠️ {csv_f}: {e}")

# 保存master表
print(f"\n📦 保存汇总表 ({len(all_rows)} 条)...")
with open(MASTER, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=FIELDS)
    w.writeheader()
    w.writerows(all_rows)

# 统计
with_phone = sum(1 for r in all_rows if r.get('phone','').strip())
with_place = sum(1 for r in all_rows if r.get('place_url','').strip())

print("=" * 70)
print(f"✅ 汇总表已生成: {MASTER}")
print(f"   总企业数: {len(all_rows):,}")
print(f"   有电话: {with_phone:,} ({with_phone/max(len(all_rows),1)*100:.0f}%)")
print(f"   有place_url: {with_place:,}")
print(f"   跳过充电站: {skip_count}")
print(f"   覆盖国家: {len(country_counts)}")

print(f"\n📁 分类分布:")
for cat, cnt in cat_counts.most_common():
    print(f"   {cat or '(无)':12s}: {cnt:6,}")

print(f"\n🌏 国家Top 20:")
for c, n in country_counts.most_common(20):
    print(f"   {c:25s}: {n:6,}")

print(f"\n🎯 距离100万还差: {max(1000000 - len(all_rows), 0):,}")
