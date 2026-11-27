"""实时汇总16国 PM 脚本数据现状"""
import os, csv, json
from collections import Counter

BASE = r'.'

# 1. PM 脚本产出
pm_counts = {}
for fname in sorted(os.listdir(BASE)):
    fpath = os.path.join(BASE, fname)
    if not os.path.isdir(fpath):
        continue
    for csv_f in os.listdir(fpath):
        if csv_f.endswith('_pm_energy.csv'):
            csv_path = os.path.join(fpath, csv_f)
            try:
                with open(csv_path, 'r', encoding='utf-8-sig', errors='replace') as f:
                    cnt = sum(1 for _ in csv.DictReader(f))
                pm_counts[fname] = cnt
            except Exception as e:
                print(f"  {fname:20s}: ❌ {e}")

# 2. 队列状态
qf = os.path.join(BASE, '_batch_queue.json')
if os.path.exists(qf):
    with open(qf, 'r', encoding='utf-8') as f:
        q = json.load(f)
    total = len(q)
    done = sum(1 for x in q if x['status'] == 'done')
    pending = total - done
    pc = Counter(x['country'] for x in q if x['status'] != 'done')
else:
    total = done = pending = 0
    pc = Counter()

# 3. 汇总
print("=" * 70)
print("📊 16国 PM 脚本实时汇总")
print("=" * 70)

TARGET = ['Russia','Ukraine','Belarus','Kazakhstan','Poland','Finland',
          'Turkey','UAE','Saudi_Arabia','Egypt','Israel','Romania',
          'Germany','Spain','France','Italy']

total_pm = 0
for c in TARGET:
    pm = pm_counts.get(c, 0)
    remain = pc.get(c, 0)
    total_pm += pm
    bar = '█' * min(pm // 50, 30)
    status = f"⏳ 剩{remain:4d}" if remain > 0 else "✅ 全完成"
    print(f"  {c:20s}: {pm:5d} 家 {bar} {status}")

print("-" * 70)
print(f"  PM脚本16国合计: {total_pm} 家")
print(f"  队列: 总{total} | 完成{done} | 待处理{pending}")

# 4. 数据来源分布
print(f"\n📁 所有CSV数据量(含旧脚本):")
all_csv = {}
for fname in sorted(os.listdir(BASE)):
    fpath = os.path.join(BASE, fname)
    if not os.path.isdir(fpath):
        continue
    for csv_f in os.listdir(fpath):
        if csv_f.endswith('.csv') and not csv_f.endswith('.bak'):
            csv_path = os.path.join(fpath, csv_f)
            try:
                with open(csv_path, 'r', encoding='utf-8-sig', errors='replace') as f:
                    cnt = sum(1 for _ in csv.DictReader(f))
                src = 'PM' if 'pm_energy' in csv_f else ('DIR' if 'directory' in csv_f else 'EB')
                key = (fname, src)
                if key not in all_csv:
                    all_csv[key] = 0
                all_csv[key] += cnt
            except:
                pass

country_totals = {}
for (cc, src), cnt in all_csv.items():
    if cc not in country_totals:
        country_totals[cc] = 0
    country_totals[cc] += cnt

total_all = sum(country_totals.values())
print(f"  所有CSV合计: {total_all} 家 (16国目标)")
for c in TARGET:
    t = country_totals.get(c, 0)
    if t > 0:
        print(f"    {c:20s}: {t:5d}")
