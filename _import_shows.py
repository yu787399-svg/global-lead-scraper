"""把 _show_*.json 展会公司数据合并到对应国家 CSV"""
import os, json, csv, re

BASE = r"."
FIELDS = ['country','city','company','phone','email','website','address','category','social_media','query','source','first_seen','place_url','whatsapp_link']
from datetime import datetime

show_files = [
    '_show_contacts_found.json',
    '_show_europe_0.json', '_show_europe_1.json',
    '_show_results_tbse26_0.json', '_show_results_tbse26_1.json',
    '_show_results_tbse26_2.json', '_show_results_tbse26_3.json',
    '_show_results_tbse26_4.json', '_show_results_tbse26_5.json',
    '_show_results_tbse26_6.json', '_show_results_tbse26_7.json',
    '_show_results_tbse26_8.json', '_show_results_tbse26_9.json',
    '_show_results_tbse26_10.json', '_show_results_tbse26_11.json',
    '_show_results_tbse26_12.json', '_show_results_tbse26_13.json',
    '_show_results_tbse26_14.json', '_show_results_tbse26_15.json',
    '_show_evs36_0.json', '_show_ees_europe_0.json',
    '_show_eworld_essen_0.json', '_show_iaa_mobility_0.json',
    '_show_re_plus_storage_0.json', '_show_re_plus_storage_1.json',
]

all_companies = []
seen = set()
for fn in show_files:
    fp = os.path.join(BASE, fn)
    if not os.path.exists(fp): continue
    try:
        with open(fp, 'r', encoding='utf-8', errors='replace') as f:
            data = json.load(f)
        for item in data:
            co = str(item.get('company','')).strip()
            if not co or co.lower() in seen: continue
            seen.add(co.lower())
            item['_source_file'] = fn
            all_companies.append(item)
    except Exception as e:
        print(f"  skip {fn}: {e}")

print(f"Total unique show companies: {len(all_companies):,}")

# 按国家分组
from collections import Counter
country_count = Counter()
rows_written = 0
rows_new = 0

for item in all_companies:
    country = str(item.get('country','Unknown')).strip() or 'Unknown'
    city = str(item.get('city','')).strip()
    company = str(item.get('company','')).strip()
    phone = str(item.get('phone','')).strip()
    email = str(item.get('email','')).strip()
    website = str(item.get('website','')).strip()
    address = str(item.get('address','')).strip()
    source = str(item.get('source','show')).strip() or 'show'
    if source == 'show' and item.get('_source_file'):
        source = item['_source_file'].replace('_show_','').replace('.json','')
    
    safe = re.sub(r'[\W]', '_', country)
    csv_path = os.path.join(BASE, safe, safe + '_energy.csv')
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    
    # 检查是否已存在
    existing = set()
    if os.path.exists(csv_path):
        try:
            with open(csv_path, 'r', encoding='utf-8-sig', errors='replace') as f:
                for row in csv.DictReader(f):
                    cn = str(row.get('company','')).strip().lower()
                    ph = str(row.get('phone','')).strip()
                    if cn: existing.add(cn + '|' + ph[:10])
        except: pass
    
    key = company.lower() + '|' + phone[:10]
    if key in existing: continue
    rows_new += 1
    
    # WhatsApp
    clean = re.sub(r'[^0-9+]', '', phone)
    wa = f"https://wa.me/{clean.replace('+','')}" if len(clean) >= 6 else ''
    
    row = {
        'country': country, 'city': city,
        'company': company, 'phone': phone,
        'email': email, 'website': website,
        'address': address, 'category': 'Show/Exhibition',
        'social_media': '', 'query': f'show:{source}',
        'source': source,
        'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'place_url': '', 'whatsapp_link': wa
    }
    
    with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if os.path.getsize(csv_path) == 0: w.writeheader()
        w.writerow(row)
    rows_written += 1
    country_count[country] += 1

print(f"\n✅ New rows written: {rows_new:,}")
print(f"📊 Top countries:")
for c, n in country_count.most_common(15):
    print(f"   {c}: {n:,}")
