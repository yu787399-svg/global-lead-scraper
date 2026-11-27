# -*- coding: utf-8 -*-
"""从 _master_all.csv 重新去重生成精准客户总表
去重规则: phone 为主键, 同电话保留信息最全的一条(有place_url/website/email优先)
输出: 客户数据\总表_精准客户_去重.csv
"""
import os, csv, re

ROOT = r'.'
BASE2 = r'.\whatsapp-chatgpt-master\客户数据'
SRC = os.path.join(ROOT, '_master_all.csv')
OUT = os.path.join(BASE2, '总表_精准客户_去重.csv')

def norm_phone(p):
    """标准化电话: 去非数字(保留+), 用于判断重复"""
    if not p:
        return ''
    d = re.sub(r'[^\d]', '', p)
    return d.lstrip('0')  # 去前导0

def score(row):
    """信息完整度评分, 同电话保留高分"""
    s = 0
    if (row.get('place_url') or '').startswith('http'): s += 4
    if (row.get('website') or '').startswith('http'): s += 3
    if (row.get('email') or '').strip(): s += 2
    if (row.get('whatsapp_link') or '').strip(): s += 1
    if (row.get('address') or '').strip(): s += 1
    if (row.get('company') or '').strip(): s += 1
    return s

print("读取 _master_all.csv 去重...")
best = {}          # 标准化电话 -> 最优行
n_raw = 0; n_phone = 0
seen_company_phone = set()  # 公司+电话双重去重
FIELDS = ['country','city','company','phone','email','category','website','address',
          'query','source','first_seen','place_url','whatsapp_link']

with open(SRC, 'r', encoding='utf-8-sig', errors='replace') as f:
    for row in csv.DictReader(f):
        n_raw += 1
        ph = (row.get('phone') or '').strip()
        if not ph:
            continue
        n_phone += 1
        key = norm_phone(ph)
        if not key or len(key) < 6:
            continue
        if key not in best or score(row) > score(best[key]):
            best[key] = row

# 写入
os.makedirs(BASE2, exist_ok=True)
n_out = 0
n_url = n_wa = n_co = 0
with open(OUT, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction='ignore')
    w.writeheader()
    for row in best.values():
        w.writerow(row)
        n_out += 1
        if (row.get('place_url') or '').startswith('http'): n_url += 1
        if (row.get('whatsapp_link') or '').strip(): n_wa += 1
        if (row.get('company') or '').strip(): n_co += 1

print(f"\n去重完成:")
print(f"  原始记录: {n_raw:,}")
print(f"  有电话记录: {n_phone:,}")
print(f"  唯一电话精准客户: {n_out:,}")
print(f"    有place_url(可抓详情): {n_url:,}")
print(f"    有WhatsApp链接: {n_wa:,}")
print(f"  输出: {OUT}")
sz = os.path.getsize(OUT) / 1048576
print(f"  文件大小: {sz:.1f} MB")
