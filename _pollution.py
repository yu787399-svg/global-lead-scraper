# -*- coding: utf-8 -*-
"""分析精准总表的类目污染: category分布 + 不相关行业占比"""
import csv, re, os
from collections import Counter

BASE2 = r'.\whatsapp-chatgpt-master\客户数据'
MASTER = os.path.join(BASE2, '总表_精准客户_去重.csv')

cats = Counter()
n = 0
samples_by_cat = {}
with open(MASTER, 'r', encoding='utf-8-sig', errors='replace') as f:
    for r in csv.DictReader(f):
        n += 1
        c = (r.get('category') or '(空)').strip()
        cats[c] += 1
        if c not in samples_by_cat:
            samples_by_cat[c] = []
        if len(samples_by_cat[c]) < 3:
            samples_by_cat[c].append(r.get('company','')[:40])

print(f"总客户: {n:,}")
print(f"不同 category 数: {len(cats)}")
print(f"\n=== Category 分布 Top 60 ===")
for c, cnt in cats.most_common(60):
    print(f"  {cnt:>6,}  {c[:60]}")
