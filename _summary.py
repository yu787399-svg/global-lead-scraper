import csv, glob, os
from datetime import datetime

rows = []
total = 0
country_dirs = sorted([d for d in os.listdir('.') if os.path.isdir(d) and not d.startswith('_') and d != 'node_modules'])

for country in country_dirs:
    files = glob.glob(f'{country}/*.csv')
    if not files:
        continue
    count = sum(len(list(csv.reader(open(f, encoding='utf-8-sig')))) - 1 for f in files)
    total += count
    cities = len(files)
    rows.append((country, count, cities))

rows.sort(key=lambda x: -x[1])

now = datetime.now().strftime('%Y-%m-%d %H:%M')
sep = '=' * 78
print(sep)
print(f'  GLOBAL EV & ENERGY STORAGE BUSINESS DATA SUMMARY  |  Updated: {now}')
print(sep)
print(f'{"#":<4} {"Country":<32} {"Records":>8} {"Cities":>7} {"Target":>8} {"Status":>8}')
print('-' * 78)
for i, (c, n, ci) in enumerate(rows, 1):
    if n >= 2000:
        status = 'DONE'
    elif n >= 500:
        status = 'MID'
    elif n >= 100:
        status = 'HIGH'
    else:
        status = 'LOW'
    target = '2000'
    print(f'{i:<4} {c:<32} {n:>8} {ci:>7} {target:>8} {status:>8}')
print('-' * 78)
print(f'{"":<4} {"TOTAL":<32} {total:>8} {len(rows):>7}')
print(sep)

# Top 30 progress
print()
print('=== TOP 30 SPRINT PROGRESS (Target: 2000+ each) ===')
top30 = rows[:30]
for i, (c, n, ci) in enumerate(top30, 1):
    pct = min(100, round(n / 2000 * 100, 1))
    bar_len = int(pct / 5)
    bar = '█' * bar_len + '░' * (20 - bar_len)
    print(f'{i:>2}. {c:<28} {n:>5}/2000 {bar} {pct:>5}%')
