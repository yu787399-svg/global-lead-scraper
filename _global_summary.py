"""完整数据汇总 — 所有CSV"""
import os, csv
from collections import Counter

BASE = r'.'

total = 0
total_with_phone = 0
total_place_url = 0
by_country = Counter()
by_cat = Counter()
source_count = Counter()

for fname in sorted(os.listdir(BASE)):
    fpath = os.path.join(BASE, fname)
    if not os.path.isdir(fpath):
        continue
    for csv_f in os.listdir(fpath):
        if not csv_f.endswith('.csv') or csv_f.endswith('.bak'):
            continue
        csv_path = os.path.join(fpath, csv_f)
        try:
            with open(csv_path, 'r', encoding='utf-8-sig', errors='replace') as f:
                rows = list(csv.DictReader(f))
            for r in rows:
                total += 1
                by_country[fname] += 1
                if r.get('phone','').strip():
                    total_with_phone += 1
                if r.get('place_url','').strip():
                    total_place_url += 1
                cat = r.get('category','')
                if cat: by_cat[cat] += 1
                src = r.get('source','')
                if src: source_count[src] += 1
        except Exception as e:
            pass

print("=" * 70)
print(f"🌍 全球电动车/储能企业数据完整汇总")
print("=" * 70)
print(f"\n📊 总计:")
print(f"   企业总数: {total:,}")
print(f"   有电话: {total_with_phone:,} ({total_with_phone/max(total,1)*100:.0f}%)")
print(f"   有place_url: {total_place_url:,}")
print(f"   覆盖国家/地区: {len(by_country)}")

print(f"\n🏷️ 数据来源:")
for src, cnt in source_count.most_common():
    print(f"   {src:25s}: {cnt:,}")

print(f"\n📁 分类分布:")
for cat, cnt in by_cat.most_common(15):
    print(f"   {cat:15s}: {cnt:,} ({cnt/max(total,1)*100:.0f}%)")

print(f"\n🌏 国家分布 (Top 30):")
for c, n in by_country.most_common(30):
    bar = '█' * min(n // 500, 30)
    print(f"   {c:25s}: {n:6d} {bar}")

print(f"\n🌏 其他国家 ({len(by_country)-30}个):")
others = sum(n for _, n in by_country.most_common() if _ not in dict(by_country.most_common(30)))
print(f"   合计: {others:,}")

print(f"\n{'='*70}")
print(f"🎯 距离10万+还差: {max(100000-total, 0):,}")
