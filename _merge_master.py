# -*- coding: utf-8 -*-
"""合并所有国家 CSV -> _master_all.csv (字段自适应, 含 whatsapp_link)"""
import os, csv

BASE = r'.'
OUT = os.path.join(BASE, '_master_all.csv')
FIELDS = ['country','city','company','phone','email','category','website','address',
          'query','source','first_seen','place_url','whatsapp_link']

files = []
for d in os.listdir(BASE):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'):
        continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if os.path.isfile(csvp) and os.path.getsize(csvp) > 0:
        files.append(csvp)

print(f"找到 {len(files)} 个国家 CSV, 合并中...")
total = with_phone = with_email = with_web = with_wa = 0
countries = {}

with open(OUT, 'w', encoding='utf-8-sig', newline='') as master:
    wm = csv.DictWriter(master, fieldnames=FIELDS, extrasaction='ignore')
    wm.writeheader()
    for fp in files:
        country = os.path.basename(os.path.dirname(fp))
        try:
            with open(fp, 'r', encoding='utf-8-sig', errors='replace') as f:
                for row in csv.DictReader(f):
                    wm.writerow(row)
                    total += 1
                    if (row.get('phone') or '').strip(): with_phone += 1
                    if (row.get('email') or '').strip(): with_email += 1
                    if (row.get('website') or '').startswith('http'): with_web += 1
                    if (row.get('whatsapp_link') or '').strip(): with_wa += 1
                    countries[country] = countries.get(country, 0) + 1
        except Exception as e:
            print(f"  警告 {country}: {e}")

sz = os.path.getsize(OUT) / 1048576
print(f"\n合并完成: {OUT}")
print(f"  企业总数: {total:,}")
print(f"  有电话: {with_phone:,} ({with_phone*100//max(total,1)}%)")
print(f"  有官网: {with_web:,}")
print(f"  有邮箱: {with_email:,}")
print(f"  有WhatsApp: {with_wa:,}")
print(f"  国家数: {len(countries)}")
print(f"  文件大小: {sz:.1f} MB")
print(f"\nTop 15 国家:")
for c, n in sorted(countries.items(), key=lambda x: -x[1])[:15]:
    print(f"  {c:22s} {n:>8,}")
