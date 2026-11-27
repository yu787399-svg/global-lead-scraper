import csv, glob, os

total = has_phone = has_email = 0
show_total = show_phone = 0
country_stats = {}

for f in glob.glob('*/*.csv'):
    if 'bak' in f:
        continue
    country = os.path.dirname(f).replace('\\', '/').split('/')[-1]
    with open(f, encoding='utf-8-sig') as fh:
        for row in csv.DictReader(fh):
            total += 1
            phone = row.get('phone', '').strip()
            email = row.get('email', '').strip()
            source = row.get('source', '')
            if phone:
                has_phone += 1
            if email:
                has_email += 1
            if source.startswith('show:'):
                show_total += 1
                if phone:
                    show_phone += 1
            country_stats.setdefault(country, {'total': 0, 'phone': 0, 'show': 0})
            country_stats[country]['total'] += 1
            if phone:
                country_stats[country]['phone'] += 1
            if source.startswith('show:'):
                country_stats[country]['show'] += 1

print(f"{'='*60}")
print(f"  GLOBAL DATA QUALITY SUMMARY")
print(f"{'='*60}")
print(f"  Total records:     {total}")
print(f"  Has phone:         {has_phone} ({has_phone*100//total}%)")
print(f"  Has email:         {has_email}")
print(f"  Show records:      {show_total}")
print(f"  Show has phone:    {show_phone}/{show_total} ({show_phone*100//max(show_total,1)}%)")
print()
print(f"  Top 15 countries by phone coverage:")
sorted_countries = sorted(country_stats.items(), key=lambda x: x[1]['total'], reverse=True)
for c, s in sorted_countries[:15]:
    pct = s['phone']*100//max(s['total'],1)
    print(f"    {c:30s} {s['total']:4d} recs, {s['phone']:4d} phones ({pct}%), {s['show']:3d} show")
