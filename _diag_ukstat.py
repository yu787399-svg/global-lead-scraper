# -*- coding: utf-8 -*-
import csv, os, glob

B2 = r'.\whatsapp-chatgpt-master\客户数据'

rows = []
for f in sorted(glob.glob(os.path.join(B2, '_trade_uk_enriched_p*.csv'))):
    try:
        for r in csv.DictReader(open(f, encoding='utf-8-sig', errors='replace')):
            rows.append(r)
    except PermissionError:
        pass

total = len(rows)
matched = [r for r in rows if r.get('match_ok') == '1']
n_phone = len([r for r in matched if (r.get('phone') or '').strip()])
n_web = len([r for r in matched if (r.get('website') or '').strip()])
n_social = len([r for r in matched if (r.get('social_media') or '').strip()])
n_email = len([r for r in matched if (r.get('email') or '').strip()])
n_webphone = len([r for r in matched if (r.get('web_phone') or '').strip()])

print(f'总行数: {total}')
print(f'命中(match_ok): {len(matched)}')
print(f'  电话: {n_phone}')
print(f'  官网: {n_web}')
print(f'  社媒: {n_social}')
print(f'  邮箱: {n_email}')
print(f'  官网电话: {n_webphone}')
print()

# 社媒平台分布
from collections import Counter
plat = Counter()
for r in matched:
    for s in (r.get('social_media') or '').split('|'):
        if s:
            # 提取平台名
            for p in ['facebook','linkedin','instagram','twitter','tiktok','youtube',
                       'whatsapp','telegram','x.com','vk']:
                if p in s.lower():
                    plat[p] += 1
                    break
            else:
                plat[s[:30]] += 1

print('社媒平台分布:')
for k, v in plat.most_common(10):
    print(f'  {k}: {v}')

print()
print('=== 社媒命中样本 (前10条) ===')
for r in [r for r in matched if (r.get('social_media') or '').strip()][:10]:
    print(f"  {r['company'][:30]:30} | social={r['social_media'][:80]}")
