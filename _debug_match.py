# -*- coding: utf-8 -*-
"""诊断: 分片有网站的phone为何没合并进总表"""
import os, csv

BASE2 = r'.\whatsapp-chatgpt-master\客户数据'

# 1. 分片里有网站的样本
print("=== 分片 p0 有网站的前5条 ===")
web_rows = []
with open(os.path.join(BASE2,'_details_enriched_p0.csv'),'r',encoding='utf-8-sig',errors='replace') as f:
    for r in csv.DictReader(f):
        if (r.get('website') or '').startswith('http'):
            web_rows.append(r)
        if len(web_rows) >= 5: break
for r in web_rows:
    print(f"  phone=[{r.get('phone')}] site={r.get('website','')[:50]}")

# 2. 新总表的phone集合 + 抽样格式
print("\n=== 新总表 phone 抽样 ===")
master_phones = set()
sample = []
with open(os.path.join(BASE2,'总表_精准客户_去重.csv'),'r',encoding='utf-8-sig',errors='replace') as f:
    for i, r in enumerate(csv.DictReader(f)):
        ph = (r.get('phone') or '').strip()
        master_phones.add(ph)
        if i < 5: sample.append(ph)
print(f"  样本: {sample}")

# 3. 匹配测试
print("\n=== 匹配测试 ===")
for r in web_rows:
    ph = (r.get('phone') or '').strip()
    hit = ph in master_phones
    print(f"  [{ph}] 在总表: {hit}")

# 4. 看分片字段名
with open(os.path.join(BASE2,'_details_enriched_p0.csv'),'r',encoding='utf-8-sig',errors='replace') as f:
    print(f"\n分片字段: {next(csv.reader(f))}")
with open(os.path.join(BASE2,'总表_精准客户_去重.csv'),'r',encoding='utf-8-sig',errors='replace') as f:
    print(f"总表字段: {next(csv.reader(f))}")
