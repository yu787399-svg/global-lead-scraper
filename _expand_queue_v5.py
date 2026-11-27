# -*- coding: utf-8 -*-
"""队列扩展 v5 — GeoNames 全球城镇全覆盖 (23.5万居民点, 500人口以上)
人口分级:
  >=30000人: 4个核心词 | 3000-30000: 2词 | <3000: 1词
中国(CN)排除; 已在队列/已爬URL自动跳过
"""
import json, os, csv
from urllib.parse import quote
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
GEO = os.path.join(BASE, '_geonames')
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')
DONE_FILE = os.path.join(BASE, '_done_urls.log')

KW4 = ["lithium battery {loc}", "battery supplier {loc}",
       "solar panel supplier {loc}", "e-bike shop {loc}"]
KW2 = ["battery supplier {loc}", "solar energy company {loc}"]
KW1 = ["battery supplier {loc}"]

# GeoNames 国家名 -> 爬虫队列国家名(空格形式) 的特殊修正
ALIAS = {
    'United States': 'United States', 'United Kingdom': 'United Kingdom',
    'Czechia': 'Czech Republic', 'South Korea': 'South Korea',
    'Korea, Republic of': 'South Korea', 'North Korea': 'North Korea',
    'Russia': 'Russia', 'Russian Federation': 'Russia',
    'Vietnam': 'Vietnam', 'Turkey': 'Turkey', 'Türkiye': 'Turkey',
    'Iran': 'Iran', 'Bolivia': 'Bolivia', 'Venezuela': 'Venezuela',
    'Tanzania': 'Tanzania', 'Syria': 'Syria',
    'Democratic Republic of the Congo': 'Democratic Republic of Congo',
    'Congo': 'Congo', 'Republic of the Congo': 'Congo',
    "Côte d'Ivoire": 'Ivory Coast', 'Ivory Coast': 'Ivory Coast',
    'Dominican Republic': 'Dominican Republic',
    'Cabo Verde': 'Cape Verde', 'Eswatini': 'Swaziland',
    'Bosnia and Herzegovina': 'Bosnia', 'North Macedonia': 'North Macedonia',
    'Moldova, Republic of': 'Moldova', 'Moldova': 'Moldova',
    'Brunei': 'Brunei', 'Palestine, State of': 'Palestine',
    'Lao People\'s Democratic Republic': 'Laos', 'Laos': 'Laos',
    'Myanmar': 'Myanmar', 'Burma': 'Myanmar',
    'United Republic of Tanzania': 'Tanzania',
    'Falkland Islands (Malvinas)': 'Falkland Islands',
    'Micronesia, Federated States of': 'Micronesia',
    'United States Minor Outlying Islands': 'United States',
    'British Virgin Islands': 'British Virgin Islands',
    'U.S. Virgin Islands': 'United States Virgin Islands',
    'Saint Martin (French part)': 'Saint Martin',
    'Sint Maarten (Dutch part)': 'Sint Maarten',
    'Saint Helena, Ascension and Tristan da Cunha': 'Saint Helena',
    'South Georgia and the South Sandwich Islands': 'South Georgia',
    'Wallis and Futuna': 'Wallis and Futuna',
    'French Southern Territories': 'French Southern Territories',
    'Northern Mariana Islands': 'Northern Mariana Islands',
    'Pitcairn': 'Pitcairn', 'Norfolk Island': 'Norfolk Island',
    'Christmas Island': 'Christmas Island', 'Cocos (Keeling) Islands': 'Cocos Islands',
    'Heard Island and McDonald Islands': 'Heard Island',
    'Svalbard and Jan Mayen': 'Svalbard',
    'Holy See (Vatican City State)': 'Vatican',
    'Taiwan, Province of China': 'Taiwan', 'Hong Kong': 'Hong Kong',
    'Macao': 'Macau',
    # GeoNames 全称 -> 爬虫国家名 (这些国家旧队列没有, v5新增覆盖)
    'Syrian Arab Republic': 'Syria', 'Palestinian Territory': 'Palestine',
    'Iran, Islamic Republic of': 'Iran', 'Brunei Darussalam': 'Brunei',
    'Libyan Arab Jamahiriya': 'Libya', 'Libya': 'Libya',
    'Reunion': 'Reunion', 'Armenia': 'Armenia', 'Azerbaijan': 'Azerbaijan',
    'Georgia': 'Georgia', 'Uzbekistan': 'Uzbekistan', 'Nicaragua': 'Nicaragua',
    'Belize': 'Belize', 'Puerto Rico': 'Puerto Rico', 'Gambia': 'Gambia',
    'Guam': 'Guam', 'New Caledonia': 'New Caledonia', 'French Polynesia': 'French Polynesia',
    'Guadeloupe': 'Guadeloupe', 'Martinique': 'Martinique', 'Mayotte': 'Mayotte',
    'Curacao': 'Curacao', 'Aruba': 'Aruba', 'Bermuda': 'Bermuda',
    'Cayman Islands': 'Cayman Islands', 'Turks and Caicos Islands': 'Turks and Caicos Islands',
    'Bahamas': 'Bahamas', 'Barbados': 'Barbados', 'Grenada': 'Grenada',
    'Dominica': 'Dominica', 'Saint Lucia': 'Saint Lucia',
    'Saint Vincent and the Grenadines': 'Saint Vincent',
    'Antigua and Barbuda': 'Antigua and Barbuda',
    'Saint Kitts and Nevis': 'Saint Kitts and Nevis',
    'Turkmenistan': 'Turkmenistan', 'Tajikistan': 'Tajikistan', 'Kyrgyzstan': 'Kyrgyzstan',
    'Kazakhstan': 'Kazakhstan', 'Mongolia': 'Mongolia',
    'United States Virgin Islands': 'United States Virgin Islands',
    'Greenland': 'Greenland', 'Faroe Islands': 'Faroe Islands',
    'Isle of Man': 'Isle of Man', 'Guernsey': 'Guernsey', 'Jersey': 'Jersey',
    'Gibraltar': 'Gibraltar', 'Monaco': 'Monaco', 'Liechtenstein': 'Liechtenstein',
    'San Marino': 'San Marino', 'Andorra': 'Andorra', 'Lesotho': 'Lesotho',
    'Eritrea': 'Eritrea', 'Djibouti': 'Djibouti', 'Comoros': 'Comoros',
    'Mauritania': 'Mauritania', 'Guinea-Bissau': 'Guinea-Bissau',
    'Central African Republic': 'Central African Republic', 'Chad': 'Chad',
    'Niger': 'Niger', 'Burundi': 'Burundi', 'Seychelles': 'Seychelles',
    'Sao Tome and Principe': 'Sao Tome and Principe',
    'Saint Pierre and Miquelon': 'Saint Pierre and Miquelon',
    'Anguilla': 'Anguilla', 'Montserrat': 'Montserrat',
    'British Indian Ocean Territory': 'British Indian Ocean Territory',
    'French Guiana': 'French Guiana',
}
EXCLUDE_ISO = {'CN'}   # 中国排除

# 1. ISO -> 队列国家名 (空格形式)
iso2name = {}
valid = set()   # 队列中实际使用过的国家名下划线形式
with open(os.path.join(GEO, 'countryInfo.txt'), 'r', encoding='utf-8', errors='replace') as f:
    for line in f:
        if line.startswith('#') or not line.strip(): continue
        p = line.rstrip('\n').split('\t')
        if len(p) < 5: continue
        iso, name = p[0], p[4]
        iso2name[iso] = ALIAS.get(name, name)

try:
    with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
        oldq = json.load(f)
    valid = {q['country'] for q in oldq}
except Exception:
    oldq = []

# 2. 读城镇
cities = []
unmapped = Counter()
with open(os.path.join(GEO, 'cities500.txt'), 'r', encoding='utf-8', errors='replace') as f:
    for line in f:
        p = line.rstrip('\n').split('\t')
        if len(p) < 15: continue
        iso = p[8]
        if iso in EXCLUDE_ISO: continue
        name_en = (p[2] or p[1] or '').strip()
        if not name_en: continue
        cname = iso2name.get(iso)
        if not cname:
            unmapped[iso] += 1
            continue
        # 对齐队列: 下划线形式; 信任GeoNames国家名(新国家爬虫会自动建目录)
        ckey = cname.replace(' ', '_')
        if valid and ckey not in valid:
            # 尝试名称包含匹配旧命名
            cand = [v for v in valid if cname.replace(' ','').lower()
                    in v.replace('_','').lower() or v.replace('_','').lower()
                    in cname.replace(' ','').lower()]
            if len(cand) == 1:
                ckey = cand[0]
            # 匹配不到也保留(v5目标就是覆盖旧列表没有的国家)
        try:
            pop = int(p[14] or 0)
        except Exception:
            pop = 0
        cities.append((name_en, ckey, pop))

print(f"GeoNames 城镇载入: {len(cities):,} (排除中国)")
if unmapped:
    print(f"未映射国家(前10): {dict(unmapped.most_common(10))}")

# 3. 已爬URL集合 (缩小队列体积)
done = set()
if os.path.exists(DONE_FILE):
    with open(DONE_FILE, 'r', encoding='utf-8', errors='replace') as f:
        for line in f:
            u = line.strip()
            if u: done.add(u)
print(f"已爬URL: {len(done):,}")

existing = {q['url'] for q in oldq}
n0 = len(oldq)
added = 0
tier_count = Counter()
for city, ckey, pop in cities:
    if pop >= 30000: tpls = KW4; tier = 'city_l'
    elif pop >= 3000: tpls = KW2; tier = 'city_m'
    else: tpls = KW1; tier = 'city_s'
    cname_sp = ckey.replace('_', ' ')
    for tpl in tpls:
        q = tpl.format(loc=f"{city} {cname_sp}")
        url = f"https://www.google.com/maps/search/{quote(q)}"
        if url in existing or url in done: continue
        existing.add(url)
        oldq.append({'country': ckey, 'city': city, 'query': q,
                     'url': url, 'status': 'pending', 'level': tier, 'pop': pop})
        added += 1
        tier_count[tier] += 1

tmp = QUEUE_FILE + '.tmp'
with open(tmp, 'w', encoding='utf-8') as f:
    json.dump(oldq, f, ensure_ascii=False)
os.replace(tmp, QUEUE_FILE)

print(f"\nv5 全球城镇扩展完成:")
print(f"  原队列: {n0:,} -> 新队列: {len(oldq):,} (新增 {added:,} URL)")
print(f"  分层: 大城市4词 {tier_count['city_l']:,} | 中等城市2词 {tier_count['city_m']:,} | 小镇1词 {tier_count['city_s']:,}")
levels = Counter(q.get('level','city') for q in oldq)
print(f"  队列层级: {dict(levels)}")
