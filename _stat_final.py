# -*- coding: utf-8 -*-
import csv
from collections import Counter
p=r'.\whatsapp-chatgpt-master\客户数据\最终客户库_全球.csv'
total=0; has_phone=0; has_email=0; has_web=0; has_sm=0
sm_counts=Counter()
with open(p,encoding='utf-8-sig',errors='replace') as f:
    r=csv.DictReader(f)
    cols=r.fieldnames
    for row in r:
        total+=1
        if row.get('phone'): has_phone+=1
        if row.get('email'): has_email+=1
        if row.get('website'): has_web+=1
        sm=row.get('social_media','')
        if sm:
            has_sm+=1
            for plat in ['linkedin','facebook','instagram','youtube','twitter','tiktok','whatsapp','telegram']:
                if plat in sm.lower(): sm_counts[plat]+=1
print(f'总行数: {total}')
print(f'有电话: {has_phone}')
print(f'有邮箱: {has_email}')
print(f'有官网: {has_web}')
print(f'有社媒: {has_sm}')
for k,v in sm_counts.most_common():
    print(f'  {k}: {v}')
