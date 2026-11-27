import csv, glob, os
total = 0
countries = []
for d in os.listdir('.'):
    if os.path.isdir(d) and not d.startswith('_'):
        files = glob.glob(f'{d}/*.csv')
        if files:
            c = sum(len(list(csv.reader(open(f, encoding='utf-8-sig')))) - 1 for f in files)
            total += c
            countries.append((c, d))
countries.sort(reverse=True)
print(f'全局总计: {total}条')
print('Top15:')
for c, d in countries[:15]:
    print(f'  {c:5d} {d}')
