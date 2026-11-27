# -*- coding: utf-8 -*-
"""
最终全球客户库构建 (计划任务每15分钟)
输入:
  1) 全量_相关企业.csv            (166k Maps 主体, 已行业清洗)
  2) _details_enriched_p*.csv     (官网/邮箱/社媒/官网电话, norm_phone+place_url 双键)
  3) _trade_uk_traders_含联系方式.csv (英国海关 11.5k 贸易商+地址, 部分已匹配电话)
  4) _trade_importyeti.csv        (美国等海关进口商, 地址+供应商)
输出: 最终客户库_全球.csv (统一字段, 原子写)
询盘线索 (_trade_go4wb_leads.csv) 无公司电话, 不并入, 单独使用。
"""
import os, csv, glob, re, sys
from datetime import datetime

BASE2 = r'.\whatsapp-chatgpt-master\客户数据'
MAPS = os.path.join(BASE2, '全量_相关企业.csv')
UK = os.path.join(BASE2, '_trade_uk_traders_含联系方式.csv')
IY = os.path.join(BASE2, '_trade_importyeti.csv')
OUT = os.path.join(BASE2, '最终客户库_全球.csv')
TMP = OUT + '.tmp'

OUT_FIELDS = ['source','country','company','phone','whatsapp_link','website','email',
              'social_media','address','city','category','place_url','web_phone',
              'trade_type','hs_codes','detail']

def norm_phone(p):
    if not p: return ''
    return re.sub(r'[^\d]', '', p).lstrip('0')

def norm_name(n):
    s = re.sub(r'[^A-Z0-9]+', '', (n or '').upper()).replace('&', 'AND')
    for suf in ('PUBLICLIMITEDCOMPANY','PUBLICLTDCO','LIMITEDLIABILITYCOMPANY',
                'LIMITED','LTD','INCORPORATED','INC','LLC','LLP','PLC'):
        if s.endswith(suf) and len(s) - len(suf) >= 4:
            s = s[:-len(suf)]
    return s

def info_score(r):
    s = 0
    w = r.get('website','')
    if w.startswith('http'):
        s += 1 if 'wa.me' in w else 4
    if (r.get('email') or '').strip(): s += 2
    if (r.get('social_media') or '').strip(): s += 2
    if (r.get('web_phone') or '').strip(): s += 1
    return s

def better_web(cur, new):
    if new.startswith('http'):
        if not cur.startswith('http'): return True
        if 'wa.me' in cur and 'wa.me' not in new: return True
    return False

def main():
    # ---- 载入详情分片 (双键索引) ----
    by_phone, by_url = {}, {}
    n_enr = 0
    for enr in sorted(glob.glob(os.path.join(BASE2, '_details_enriched_p*.csv'))):
        try:
            with open(enr, 'r', encoding='utf-8-sig', errors='replace') as f:
                for r in csv.DictReader(f):
                    n_enr += 1
                    k = norm_phone(r.get('phone'))
                    if k and len(k) >= 6:
                        if k not in by_phone or info_score(r) > info_score(by_phone[k]):
                            by_phone[k] = r
                    u = (r.get('place_url') or '').strip()
                    if u.startswith('http'):
                        if u not in by_url or info_score(r) > info_score(by_url[u]):
                            by_url[u] = r
        except PermissionError:
            pass

    rows_out = []
    name_idx = {}   # country_key -> {normname: 输出行号}
    stats = dict(n=0, phone=0, web=0, email=0, social=0, uk_added=0, iy_added=0, merged=0)

    def country_key(c):
        u = (c or '').upper().replace('_',' ').strip()
        return u

    # ---- 1) Maps 主体 ----
    if os.path.exists(MAPS):
        with open(MAPS, 'r', encoding='utf-8-sig', errors='replace') as f:
            for r in csv.DictReader(f):
                e = by_phone.get(norm_phone(r.get('phone'))) or \
                    by_url.get((r.get('place_url') or '').strip())
                website = r.get('website','') or ''
                email = r.get('email','') or ''
                social = r.get('social_media','') or ''
                web_phone = r.get('web_phone','') or ''
                if e:
                    if better_web(website, e.get('website','') or ''):
                        website = e['website']
                    if not email and e.get('email'): email = e['email']
                    if e.get('social_media'): social = e['social_media']
                    if e.get('web_phone'): web_phone = e['web_phone']
                row = {
                    'source': r.get('source','Maps') or 'Maps',
                    'country': r.get('country',''),
                    'company': r.get('company',''),
                    'phone': r.get('phone',''),
                    'whatsapp_link': r.get('whatsapp_link',''),
                    'website': website, 'email': email,
                    'social_media': social,
                    'address': r.get('address',''),
                    'city': r.get('city',''),
                    'category': r.get('category',''),
                    'place_url': r.get('place_url',''),
                    'web_phone': web_phone,
                    'trade_type': '', 'hs_codes': '', 'detail': '',
                }
                rows_out.append(row)
                nk = norm_name(row['company'])
                if len(nk) >= 5:
                    ck = country_key(row['country'])
                    name_idx.setdefault(ck, {}).setdefault(nk, len(rows_out)-1)
                stats['n'] += 1

    # ---- 2) UK 海关贸易商 (合并已有 Maps 行, 否则追加) ----
    # 先加载 Maps 补全分片 (_trade_uk_enriched_p*.csv): 电话/官网/社媒/邮箱
    uk_extra = {}
    for ef in sorted(glob.glob(os.path.join(BASE2, '_trade_uk_enriched_p*.csv'))):
        try:
            with open(ef, 'r', encoding='utf-8-sig', errors='replace') as f:
                for r in csv.DictReader(f):
                    if not r.get('match_ok'):
                        continue
                    k = norm_name(r.get('company','')) + '|' + \
                        re.sub(r'\s+', '', (r.get('postcode') or '').upper())
                    if k and (k not in uk_extra or
                              bool(r.get('website')) and not bool(uk_extra[k].get('website'))):
                        uk_extra[k] = r
        except PermissionError:
            pass

    if os.path.exists(UK):
        with open(UK, 'r', encoding='utf-8-sig', errors='replace') as f:
            for r in csv.DictReader(f):
                key = (norm_name(r.get('company','')), 'UNITED KINGDOM')
                addr = r.get('address','')
                pc = r.get('postcode','')
                full_addr = (addr + (f', {pc}' if pc and pc not in addr else '')).strip()
                ext = uk_extra.get(key[0] + '|' + re.sub(r'\s+', '', pc.upper()), {})
                phone = r.get('phone','') or ext.get('phone','')
                website = r.get('website','') or ext.get('website','')
                email = r.get('email','') or ext.get('email','')
                social = ext.get('social_media','')
                merged = False
                idx = name_idx.get('UNITED KINGDOM', {}).get(key[0])
                if idx is not None:
                    tgt = rows_out[idx]
                    if not tgt['address'] and full_addr: tgt['address'] = full_addr
                    tgt['trade_type'] = r.get('trade_types','')
                    tgt['hs_codes'] = r.get('hs_codes','')
                    if not tgt['phone'] and phone:
                        tgt['phone'] = phone
                    if better_web(tgt['website'], website):
                        tgt['website'] = website
                    if not tgt['email'] and email:
                        tgt['email'] = email
                    if not (tgt.get('social_media') or '') and social:
                        tgt['social_media'] = social
                    if not tgt.get('place_url') and ext.get('place_url'):
                        tgt['place_url'] = ext['place_url']
                    stats['merged'] += 1
                    merged = True
                if not merged:
                    rows_out.append({
                        'source': 'UK_HMRC', 'country': 'United Kingdom',
                        'company': r.get('company',''),
                        'phone': phone, 'whatsapp_link': '',
                        'website': website, 'email': email,
                        'social_media': social, 'address': full_addr, 'city': '',
                        'category': f"UK trader: {r.get('hs_codes','')}",
                        'place_url': ext.get('place_url',''), 'web_phone': ext.get('web_phone',''),
                        'trade_type': r.get('trade_types',''),
                        'hs_codes': r.get('hs_codes',''),
                        'detail': f"months={r.get('shipment_months','')} years={r.get('years','')}",
                    })
                    stats['uk_added'] += 1

    # ---- 3) ImportYeti 进口商 (公司名+地址去重) ----
    if os.path.exists(IY):
        seen_iy = set()
        with open(IY, 'r', encoding='utf-8-sig', errors='replace') as f:
            for r in csv.DictReader(f):
                nk = norm_name(r.get('company',''))
                ck = country_key(r.get('country',''))
                dedup = (nk, (r.get('address','') or '')[:40])
                if not nk or dedup in seen_iy:
                    continue
                seen_iy.add(dedup)
                iy_idx = name_idx.get(ck, {}).get(nk)
                if iy_idx is not None:
                    tgt = rows_out[iy_idx]
                    if not tgt['address'] and r.get('address'):
                        tgt['address'] = r['address']
                    if r.get('suppliers'):
                        tgt['detail'] = 'suppliers: ' + r['suppliers'][:300]
                    stats['merged'] += 1
                    continue
                rows_out.append({
                    'source': 'ImportYeti', 'country': r.get('country','United States'),
                    'company': r.get('company',''),
                    'phone': '', 'whatsapp_link': '',
                    'website': '', 'email': '', 'social_media': '',
                    'address': r.get('address',''), 'city': '',
                    'category': f"IY importer ({r.get('keyword','')})",
                    'place_url': r.get('source_url',''), 'web_phone': '',
                    'trade_type': 'Import', 'hs_codes': '',
                    'detail': f"ship={r.get('shipments','')} last={r.get('last_shipment','')} "
                              f"spend={r.get('est_spend','')} suppliers={r.get('suppliers','')[:250]}",
                })
                stats['iy_added'] += 1

    # ---- 统计 + 写出 ----
    for r in rows_out:
        if (r['phone'] or '').strip(): stats['phone'] += 1
        if r['website'].startswith('http') and 'wa.me' not in r['website']: stats['web'] += 1
        if (r['email'] or '').strip(): stats['email'] += 1
        if (r['social_media'] or '').strip(): stats['social'] += 1

    with open(TMP, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=OUT_FIELDS)
        w.writeheader()
        for r in rows_out:
            w.writerow({k: r.get(k,'') for k in OUT_FIELDS})
    os.replace(TMP, OUT)

    print(f"[{datetime.now():%H:%M:%S}] 最终库 {stats['n']+stats['uk_added']+stats['iy_added']:,} 行 "
          f"(Maps {stats['n']:,} + UK新增 {stats['uk_added']:,} + IY新增 {stats['iy_added']:,}, "
          f"贸易商合并 {stats['merged']:,})", flush=True)
    print(f"    电话 {stats['phone']:,} | 官网 {stats['web']:,} | 邮箱 {stats['email']:,} | "
          f"社媒 {stats['social']:,}", flush=True)

if __name__ == '__main__':
    try:
        main()
    except Exception as ex:
        try:
            if os.path.exists(TMP): os.remove(TMP)
        except Exception:
            pass
        print(f"[{datetime.now():%H:%M:%S}] FAIL {ex}", flush=True)
        sys.exit(1)
