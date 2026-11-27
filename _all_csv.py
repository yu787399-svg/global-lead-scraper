import os

BASE = r"."

total = 0
countries = []
for d in sorted(os.listdir(BASE)):
    dpath = os.path.join(BASE, d)
    if not os.path.isdir(dpath) or d.startswith('_'): continue
    csvp = os.path.join(dpath, d + '_energy.csv')
    if not os.path.exists(csvp): continue
    try:
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            c = sum(1 for _ in f) - 1
        if c >= 0:
            countries.append((d, c, os.path.getsize(csvp)))
            total += c
    except Exception as e:
        pass

countries.sort(key=lambda x: -x[1])
print(f"📊 所有国家 CSV (总计: {total:,})")
print(f"{'国家':<30} {'条数':>10} {'大小':>10}")
print("-" * 55)
for name, cnt, size in countries:
    print(f"{name:<30} {cnt:>10,} {size//1024:>8}KB")

# 哪些国家还没爬？
import json
with open(os.path.join(BASE, '_global_queue.json')) as f:
    q = json.load(f)
queue_countries = set(item['country'] for item in q if item.get('country','') not in {'China','China_Import'})
csv_countries = set(c[0] for c in countries)
no_csv = queue_countries - csv_countries
print(f"\n❌ 队列里有但 CSV 空的国家: {len(no_csv)}")
for c in sorted(no_csv)[:20]:
    print(f"  {c}")
