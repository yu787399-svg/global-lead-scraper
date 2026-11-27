import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import OUTPUT_DIR

for country in ['Spain', 'South_Korea', 'Thailand']:
    csv_path = os.path.join(OUTPUT_DIR, country, f"{country}_ebike_energy.csv")
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    
    cities = set(r['city'] for r in rows)
    no_phone = [r for r in rows if not (r.get('phone') or '').strip()]
    
    print(f'\n{"="*60}')
    print(f'{country}: {len(rows)} shops, cities={sorted(cities)}')
    print(f'  With phone: {len(rows)-len(no_phone)}, NO phone: {len(no_phone)}')
    print(f'\n  📋 ALL shops (mark ❌ = NO PHONE):')
    for r in rows:
        ph = (r.get('phone') or '').strip()
        mark = '❌' if not ph else '✅'
        cat = r.get('category','')
        print(f'    {mark} [{r["city"]}] {r["company"][:50]:50s} | {ph[:20]:20s} | {cat}')
