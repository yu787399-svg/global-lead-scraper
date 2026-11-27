# -*- coding: utf-8 -*-
"""
把 UK 海关贸易商与本地 Maps 库按归一化公司名匹配, 补 phone/website/email/social/place_url
匹配来源:
  1) 全量_相关企业.csv (已行业清洗, 优先)
  2) _master_all.csv 中 country=UK 且通过 _v7.is_relevant 的行
"""
import os, re, csv, sys, time

BASE = r'.'
BASE2 = os.path.join(BASE, 'whatsapp-chatgpt-master', '客户数据')
UK_CSV = os.path.join(BASE2, '_trade_uk_traders.csv')
MASTER = os.path.join(BASE, '_master_all.csv')
FILTERED = os.path.join(BASE2, '全量_相关企业.csv')

sys.path.insert(0, BASE)
import _v7

SUFFIX = [
    r'PUBLICLIMITEDCOMPANY', r'PUBLICLTDCO', r'LIMITEDLIABILITYCOMPANY',
    r'LIMITED', r'LTD', r'INCORPORATED', r'INC', r'LLC', r'LLP', r'PLC',
    r'COMPANY', r'CO', r'GROUP', r'UK', r'GBR', r'GREATBRITAIN',
]
SUF_RX = re.compile(r'(' + '|'.join(SUFFIX) + r')$')

def norm(n):
    s = re.sub(r'[^A-Z0-9]+', '', (n or '').upper())
    s = s.replace('&', 'AND')
    for _ in range(3):
        s2 = SUF_RX.sub('', s)
        if s2 == s or len(s2) < 4:
            break
        s = s2
    return s

UK_NAMES = ('UNITED KINGDOM', 'UK', 'ENGLAND', 'SCOTLAND', 'WALES',
            'NORTHERN IRELAND', 'GREAT BRITAIN', 'BRITAIN', 'GB')
def is_uk(c):
    u = (c or '').upper().strip().replace('_', ' ')
    return u in UK_NAMES or u.startswith('UNITED KINGDOM')

def score(row):
    s = 0
    if row.get('phone'): s += 10
    if row.get('website'): s += 4
    if row.get('email'): s += 3
    if row.get('place_url'): s += 1
    return s

def add_idx(idx, name, row):
    k = norm(name)
    if len(k) < 4:
        return
    old = idx.get(k)
    if old is None or score(row) > score(old):
        idx[k] = row

def main():
    idx = {}
    t0 = time.time()
    # 1) 精准库 (全部国家, 英国公司)
    n1 = 0
    with open(FILTERED, 'r', encoding='utf-8-sig', errors='replace') as f:
        for row in csv.DictReader(f):
            if is_uk(row.get('country')):
                add_idx(idx, row.get('company'), row); n1 += 1
    print(f'[join] 精准库 UK 行: {n1:,} -> 索引 {len(idx):,}', flush=True)

    # 2) master 全量 (流式, 仅 UK + 行业过滤)
    n2 = 0; nscan = 0
    with open(MASTER, 'r', encoding='utf-8-sig', errors='replace') as f:
        for row in csv.DictReader(f):
            nscan += 1
            if not is_uk(row.get('country')):
                continue
            ok, _ = _v7.is_relevant(row.get('company', ''), row.get('category', ''))
            if not ok:
                continue
            add_idx(idx, row.get('company'), row); n2 += 1
    print(f'[join] master 扫 {nscan:,} 行, UK+相关: {n2:,}, 合并索引 {len(idx):,} ({time.time()-t0:.0f}s)', flush=True)

    # 3) 匹配 UK 贸易商
    out = UK_CSV.replace('.csv', '_含联系方式.csv')
    n_hit = n_phone = 0
    with open(UK_CSV, 'r', encoding='utf-8-sig', errors='replace') as f:
        rd = csv.DictReader(f)
        fields = rd.fieldnames + ['matched_name', 'place_url']
        rows = list(rd)
    for r in rows:
        k = norm(r['company'])
        m = idx.get(k)  # 仅归一化精确匹配, 零误配
        if m:
            n_hit += 1
            r['phone'] = m.get('phone', '')
            r['website'] = m.get('website', '')
            r['email'] = m.get('email', '')
            r['place_url'] = m.get('place_url', '')
            r['matched_name'] = m.get('company', '')
            if m.get('phone'):
                n_phone += 1
    tmp = out + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, '') for k in fields})
    os.replace(tmp, out)
    print(f'[join] {len(rows):,} 家 UK 公司: 匹配 {n_hit:,} ({n_hit*100//max(1,len(rows))}%), 带电话 {n_phone:,}', flush=True)
    print(f'[join] 输出: {out}', flush=True)

if __name__ == '__main__':
    main()
