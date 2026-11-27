# -*- coding: utf-8 -*-
import csv
p=r'.\whatsapp-chatgpt-master\客户数据\_trade_uk_enriched_p0.csv'
rows=list(csv.DictReader(open(p,encoding='utf-8-sig')))
print('=== 命中样本 ===')
for r in [x for x in rows if x['match_ok']][:14]:
    print(r['company'][:28].ljust(28), '->', r['match_name'][:28].ljust(28),
          '|', r['phone'][:17].ljust(17), '| soc=', 'Y' if r['social_media'] else '-',
          'em=', 'Y' if r['email'] else '-', 'site=', 'Y' if r['website'] else '-')
print('=== 未命中 ===')
for r in [x for x in rows if not x['match_ok']]:
    print(r['company'][:35].ljust(35), '| h1=', r['match_name'][:35])
