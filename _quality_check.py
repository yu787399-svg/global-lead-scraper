"""CSV 数据质量分析"""
import os, csv

BASE = r"."
FIELDS = ['company','phone','email','website','social_media','category','source','place_url']

total_rows = 0
has_phone = 0
has_email = 0
has_website = 0
has_place_url = 0
has_social = 0
source_counts = {}

# 遍历所有 *_energy.csv
for d in os.listdir(BASE):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp): continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if not os.path.exists(csvp): continue
    try:
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            reader = csv.DictReader(f)
            for row in reader:
                total_rows += 1
                if row.get('phone','').strip(): has_phone += 1
                if row.get('email','').strip(): has_email += 1
                if row.get('website','').strip(): has_website += 1
                if row.get('place_url','').strip(): has_place_url += 1
                if row.get('social_media','').strip(): has_social += 1
                src = row.get('source','')
                source_counts[src] = source_counts.get(src, 0) + 1
    except: pass

print(f"=== CSV 数据质量报告 ===")
print(f"总公司数: {total_rows:,}")
print()

def pct(x): return f"{x*100/max(total_rows,1):.1f}%"

print(f"有电话:     {has_phone:>8,} ({pct(has_phone)})")
print(f"有邮箱:     {has_email:>8,} ({pct(has_email)})")
print(f"有官网:     {has_website:>8,} ({pct(has_website)})")
print(f"有社媒:     {has_social:>8,} ({pct(has_social)})")
print(f"有Place URL:{has_place_url:>8,} ({pct(has_place_url)})")

print()
print("=== 数据来源分布 ===")
for src, cnt in sorted(source_counts.items(), key=lambda x: -x[1])[:15]:
    print(f"  {src or '(empty)':>25}: {cnt:>8,}")

print()
print("=== 有 email 的样例 (前 5 个) ===")
shown = 0
for d in os.listdir(BASE):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp): continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if not os.path.exists(csvp): continue
    try:
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get('email','').strip() and shown < 5:
                    print(f"  [{d}] {row.get('company','')[:40]} | email={row.get('email','')[:50]} | web={row.get('website','')[:40]}")
                    shown += 1
                    if shown >= 5: break
    except: pass
    if shown >= 5: break

print()
print("=== 有 website 的样例 (前 5 个, 无 email 的) ===")
shown = 0
for d in os.listdir(BASE):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp): continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if not os.path.exists(csvp): continue
    try:
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get('website','').strip() and not row.get('email','').strip() and shown < 5:
                    print(f"  [{d}] {row.get('company','')[:40]} | web={row.get('website','')[:50]} | phone={row.get('phone','')[:30]}")
                    shown += 1
                    if shown >= 5: break
    except: pass
    if shown >= 5: break
