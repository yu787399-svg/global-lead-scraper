# -*- coding: utf-8 -*-
import csv, random, os
from collections import Counter
BASE2 = r'.\whatsapp-chatgpt-master\客户数据'
rows = []
cats = Counter()
with open(os.path.join(BASE2,'_待确认_灰色客户.csv'),'r',encoding='utf-8-sig',errors='replace') as f:
    for r in csv.DictReader(f):
        rows.append(r)
        cats[(r.get('category') or '(空)')[:30]] += 1
random.seed(7)
print("=== 灰色随机抽样60条 ===")
for r in random.sample(rows, min(60,len(rows))):
    print(f"  {r.get('company','')[:38]:40s} | {(r.get('category') or '')[:32]:34s} | {r.get('country','')[:12]}")
print("\n=== 灰色 category Top 30 ===")
for c,n in cats.most_common(30):
    print(f"  {n:>6,}  {c}")
