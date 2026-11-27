# -*- coding: utf-8 -*-
"""一次性修复：把 14 列(precise_v2/shows) 与 12 列残行对齐到 13 列标准结构。
原文件备份为 *.prealign_bak，碎片行隔离到 _repair_quarantine.csv。"""
import os, csv, importlib.util, shutil

BASE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('v7', os.path.join(BASE, '_v7.py'))
v7 = importlib.util.module_from_spec(spec); spec.loader.exec_module(v7)

T_HEADER = ['country','city','company','phone','email','category','website','address','query','source','first_seen','place_url','whatsapp_link']
QUARANTINE = os.path.join(BASE, '_repair_quarantine.csv')

def wa_link(phone, country):
    e = v7.to_e164(phone, country)
    return f'https://wa.me/{e}' if e else ''

stats = {'r13':0,'r14':0,'r12':0,'quar':0,'files':0}
qf = open(QUARANTINE, 'w', encoding='utf-8-sig', newline='')
qw = csv.writer(qf); qw.writerow(['origin_file'] + T_HEADER)

for d in sorted(os.listdir(BASE)):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'):
        continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if not os.path.exists(csvp):
        continue
    with open(csvp, 'r', encoding='utf-8-sig', errors='replace', newline='') as f:
        rows = list(csv.reader(f))
    if not rows:
        continue
    out = [T_HEADER]
    changed = False
    for row in rows[1:]:
        if not row or all(not c for c in row):
            continue
        if len(row) == 13:
            out.append(row); stats['r13'] += 1
        elif len(row) == 14:
            # F: country,city,company,phone,email,website,address,category,social_media,query,source,first_seen,place_url,wa
            r = [row[0],row[1],row[2],row[3],row[4], row[7], row[5], row[6], row[9], row[10], row[11], row[12], wa_link(row[3], d)]
            out.append(r); stats['r14'] += 1; changed = True
        elif len(row) == 12:
            # T minus trailing whatsapp_link
            out.append(row + [wa_link(row[3], d)]); stats['r12'] += 1; changed = True
        else:
            qw.writerow([d] + row); stats['quar'] += 1; changed = True
    if changed:
        bak = csvp + '.prealign_bak'
        if not os.path.exists(bak):
            shutil.copy2(csvp, bak)
        tmp = csvp + '.tmp'
        with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
            csv.writer(f).writerows(out)
        os.replace(tmp, csvp)
        stats['files'] += 1

qf.close()
print('repaired files:', stats['files'])
print('rows: 13col ok =', stats['r13'], '| 14col realigned =', stats['r14'], '| 12col fixed =', stats['r12'], '| quarantined =', stats['quar'])
