import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import OUTPUT_DIR

for country in ['Japan','Australia','United_Arab_Emirates']:
    csv_path = os.path.join(OUTPUT_DIR, country, f'{country}_ebike_energy.csv')
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    print(f'\n=== {country} ({len(rows)} rows) ===')
    for r in rows:
        city = r.get('city','')
        company = r.get('company','')
        phone = r.get('phone','') or '❌NO_PHONE'
        print(f'  [{city}] {company[:55]:55s} | {phone}')
