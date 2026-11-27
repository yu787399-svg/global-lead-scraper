# -*- coding: utf-8 -*-
"""自动流水线 (计划任务每15分钟):
分片详情 + 清洗后精准总表 -> 总表_精准客户_清洗后_含详情.csv
用户随时打开这个文件就是最新结果 (含官网/邮箱/社媒)
"""
import os, csv, glob, re, sys
from datetime import datetime

BASE2 = r'.\whatsapp-chatgpt-master\客户数据'
MASTER = os.path.join(BASE2, '总表_精准客户_清洗后.csv')
OUT = os.path.join(BASE2, '总表_精准客户_清洗后_含详情.csv')
TMP = OUT + '.tmp'

def norm(p):
    if not p: return ''
    return re.sub(r'[^\d]', '', p).lstrip('0')

def info_score(r):
    s = 0
    w = r.get('website', '')
    if w.startswith('http'):
        s += 1 if 'wa.me' in w else 4
    if (r.get('email') or '').strip(): s += 2
    if (r.get('social_media') or '').strip(): s += 2
    if (r.get('web_phone') or '').strip(): s += 1
    if (r.get('rating') or '').strip(): s += 1
    return s

try:
    by_phone, by_url = {}, {}
    for enr in sorted(glob.glob(os.path.join(BASE2, '_details_enriched_p*.csv'))):
        try:
            with open(enr, 'r', encoding='utf-8-sig', errors='replace') as f:
                for r in csv.DictReader(f):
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

    if not os.path.isfile(MASTER):
        sys.exit(0)

    n = web = email = social = 0
    with open(MASTER, 'r', encoding='utf-8-sig', errors='replace') as fin, \
         open(TMP, 'w', encoding='utf-8-sig', newline='') as fout:
        reader = csv.DictReader(fin)
        fields = list(reader.fieldnames or [])
        for extra in ('social_media', 'web_phone', 'rating'):
            if extra not in fields:
                fields.append(extra)
        w = csv.DictWriter(fout, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        for row in reader:
            n += 1
            e = by_phone.get(norm(row.get('phone'))) or by_url.get((row.get('place_url') or '').strip())
            if e:
                cur = (row.get('website') or '').strip()
                new = (e.get('website') or '').strip()
                if new.startswith('http') and (not cur.startswith('http') or
                    ('wa.me' in cur and 'wa.me' not in new)):
                    row['website'] = new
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
            w.writerow(row)
    os.replace(TMP, OUT)
    print(f"[{datetime.now():%H:%M:%S}] OK 精准{n:,} 官网{web:,} 邮箱{email:,} 社媒{social:,}", flush=True)
except Exception as ex:
    try:
        if os.path.exists(TMP): os.remove(TMP)
    except Exception:
        pass
    print(f"[{datetime.now():%H:%M:%S}] FAIL {ex}", flush=True)
