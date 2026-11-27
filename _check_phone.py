import csv, glob
t = p = 0
for f in glob.glob('*/*.csv'):
    if 'bak' in f:
        continue
    with open(f, encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            t += 1
            if r.get('phone', '').strip():
                p += 1
print(f'Total:{t} Has phone:{p} ({p*100//t}%)')
