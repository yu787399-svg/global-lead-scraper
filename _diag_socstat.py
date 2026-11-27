# -*- coding: utf-8 -*-
import csv, os, glob
from collections import Counter

B2 = r'.\whatsapp-chatgpt-master\客户数据'

# 1) 详情分片 (全球)
rows_enr = []
for f in sorted(glob.glob(os.path.join(B2, '_details_enriched_p*.csv'))):
    try:
        for r in csv.DictReader(open(f, encoding='utf-8-sig', errors='replace')):
            rows_enr.append(r)
    except PermissionError:
        pass

# 2) UK 补全
rows_uk = []
for f in sorted(glob.glob(os.path.join(B2, '_trade_uk_enriched_p*.csv'))):
    try:
        for r in csv.DictReader(open(f, encoding='utf-8-sig', errors='replace')):
            rows_uk.append(r)
    except PermissionError:
        pass

plat_enr = Counter()
plat_uk = Counter()
target = {'linkedin','facebook','whatsapp','telegram','instagram','tiktok','twitter','x.com','youtube'}
n_enr_soc = 0
n_uk_soc = 0

for r in rows_enr:
    s = (r.get('social_media') or '').strip()
    if s:
        n_enr_soc += 1
        for p in target:
            if p in s.lower():
                plat_enr[p] += 1

for r in rows_uk:
    s = (r.get('social_media') or '').strip()
    if s:
        n_uk_soc += 1
        for p in target:
            if p in s.lower():
                plat_uk[p] += 1

print(f'=== 全球详情分片 ===')
print(f'总行数: {len(rows_enr)} | 有社媒: {n_enr_soc}')
for p, n in plat_enr.most_common():
    print(f'  {p:12} {n}')
print()
print(f'=== UK 贸易商补全 ===')
print(f'总行数: {len(rows_uk)} | 有社媒: {n_uk_soc}')
for p, n in plat_uk.most_common():
    print(f'  {p:12} {n}')
print()
print(f'=== 合计社媒 ===')
for p in target:
    t = plat_enr.get(p,0) + plat_uk.get(p,0)
    print(f'  {p:12} {t}')

# WhatsApp/Telegram 额外从 phone/wa.me 统计
wa_enr = len([r for r in rows_enr if 'wa.me' in (r.get('website') or '').lower()])
print(f'\n详情分片中 wa.me 链接: {wa_enr}')
