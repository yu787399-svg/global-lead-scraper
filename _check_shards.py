# -*- coding: utf-8 -*-
"""检查分片CSV是否被覆盖 + write_row打开模式"""
import os, csv, glob
from datetime import datetime

BASE2 = r'.\whatsapp-chatgpt-master\客户数据'
for i in range(6):
    p = os.path.join(BASE2, f'_details_enriched_p{i}.csv')
    if os.path.isfile(p):
        sz = os.path.getsize(p)/1048576
        mt = datetime.fromtimestamp(os.path.getmtime(p)).strftime('%H:%M:%S')
        ct = datetime.fromtimestamp(os.path.getctime(p)).strftime('%H:%M:%S')
        n = web = 0
        with open(p,'r',encoding='utf-8-sig',errors='replace') as f:
            for r in csv.DictReader(f):
                n += 1
                if (r.get('website') or '').startswith('http'): web += 1
        print(f"p{i}: {n:>6,}行 网站{web:>5,} | {sz:.1f}MB | 创建{ct} 修改{mt}")
