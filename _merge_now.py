# -*- coding: utf-8 -*-
"""合并已完成详情 -> 总表_精准客户_含详情.csv (标准化电话+place_url双键匹配)"""
import os, csv, glob, re

BASE2 = r'.\whatsapp-chatgpt-master\客户数据'
MASTER = os.path.join(BASE2, '总表_精准客户_去重.csv')
OUT = os.path.join(BASE2, '总表_精准客户_含详情.csv')

def norm(p):
    if not p: return ''
    return re.sub(r'[^\d]', '', p).lstrip('0')

def info_score(r):
    s = 0
    if (r.get('website') or '').startswith('http'):
        # wa.me 不算真正官网
        if 'wa.me' not in r.get('website',''): s += 4
        else: s += 1
    if (r.get('email') or '').strip(): s += 2
    if (r.get('social_media') or '').strip(): s += 2
    if (r.get('web_phone') or '').strip(): s += 1
    if (r.get('rating') or '').strip(): s += 1
    return s

# 1. 分片建两个映射: norm_phone -> row, place_url -> row
by_phone = {}
by_url = {}
n_rows = 0
for enr in sorted(glob.glob(os.path.join(BASE2, '_details_enriched_p*.csv'))):
    try:
        with open(enr, 'r', encoding='utf-8-sig', errors='replace') as f:
            for r in csv.DictReader(f):
                n_rows += 1
                k = norm(r.get('phone'))
                if k and len(k) >= 6:
                    if k not in by_phone or info_score(r) > info_score(by_phone[k]):
                        by_phone[k] = r
                u = (r.get('place_url') or '').strip()
                if u.startswith('http'):
                    if u not in by_url or info_score(r) > info_score(by_url[u]):
                        by_url[u] = r
    except PermissionError:
        pass
print(f"分片记录: {n_rows:,} | 唯一电话键: {len(by_phone):,} | 唯一URL键: {len(by_url):,}")

# 2. 合并
n = web = email = social = wphone = rating = 0
hit_phone = hit_url = 0
with open(MASTER, 'r', encoding='utf-8-sig', errors='replace') as fin, \
     open(OUT, 'w', encoding='utf-8-sig', newline='') as fout:
    reader = csv.DictReader(fin)
    fields = list(reader.fieldnames or [])
    for extra in ('social_media', 'web_phone', 'rating'):
        if extra not in fields:
            fields.append(extra)
    w = csv.DictWriter(fout, fieldnames=fields, extrasaction='ignore')
    w.writeheader()
    for row in reader:
        n += 1
        e = by_phone.get(norm(row.get('phone')))
        if e: hit_phone += 1
        if not e:
            e = by_url.get((row.get('place_url') or '').strip())
            if e: hit_url += 1
        if e:
            cur_web = (row.get('website') or '').strip()
            new_web = (e.get('website') or '').strip()
            # 只在当前为空或当前是wa.me而新的是真官网时填
            if new_web.startswith('http') and (
                not cur_web.startswith('http') or
                ('wa.me' in cur_web and 'wa.me' not in new_web)):
                row['website'] = new_web
            if not (row.get('email') or '').strip() and e.get('email'):
                row['email'] = e['email']
            if e.get('social_media'):
                row['social_media'] = e['social_media']
            if e.get('web_phone') and 'web_phone' in fields:
                row['web_phone'] = e['web_phone']
            if e.get('rating') and 'rating' in fields:
                row['rating'] = e['rating']
        if (row.get('website') or '').startswith('http') and 'wa.me' not in (row.get('website') or ''):
            web += 1
        if (row.get('email') or '').strip(): email += 1
        if (row.get('social_media') or '').strip(): social += 1
        if (row.get('web_phone') or '').strip(): wphone += 1
        if (row.get('rating') or '').strip(): rating += 1
        w.writerow(row)

sz = os.path.getsize(OUT)/1048576
print(f"\n合并完成: {OUT}")
print(f"  总客户: {n:,}")
print(f"  电话键命中: {hit_phone:,}, URL键补命中: {hit_url:,}, 合计: {hit_phone+hit_url:,}")
print(f"  有官网(真官网,不含wa.me): {web:,} ({web/n*100:.1f}%)")
print(f"  有邮箱: {email:,} ({email/n*100:.1f}%)")
print(f"  有社媒: {social:,} ({social/n*100:.1f}%)")
print(f"  有官网电话: {wphone:,}")
print(f"  有评分: {rating:,}")
print(f"  文件大小: {sz:.1f} MB")
