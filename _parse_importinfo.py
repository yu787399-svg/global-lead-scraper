# -*- coding: utf-8 -*-
"""解析 ImportInfo 公司列表页 markdown, 提取行业相关公司"""
import os, re, csv, glob

ROOT = r'.'
IN_DIR = r'C:\Users\ADMINI~1\AppData\Local\Temp\trae\toolcall-output'
OUT_CSV = os.path.join(ROOT, 'whatsapp-chatgpt-master', '客户数据', '_trade_us_importers.csv')
DONE_LOG = os.path.join(ROOT, '_ii_done.log')

# 行业关键词 (电池/太阳能/储能/电动车 + 进出口贸易)
INCLUDE = [
    'battery','batteries','lithium','lifepo4','solar','photovoltaic','pv ',
    'energy','power','inverter','renewable','electric','e-bike','ebike',
    'ev ','vehicle','golf cart','accumulator','charger','ups',
    'import','export','importer','exporter','trading','wholesale',
    'distributor','supplier','dealer','贸易','进出口','批发','分销'
]
EXCLUDE = [
    'food','beverage','garment','textile','cosmetic','footwear','agriculture',
    'furniture','toy','gift','jewelry','clothing','apparel','shoe',
    'logistics','freight','forwarding','customs broker','shipping',
    'restaurant','cafe','coffee','bakery','pharmacy','medical','hospital',
    'school','education','church','religious'
]

def is_relevant(name):
    n = name.lower()
    for kw in EXCLUDE:
        if kw in n:
            return False
    for kw in INCLUDE:
        if kw in n:
            return True
    return False

def parse_file(path):
    """解析一个 markdown 文件, 返回 [(name, url, location, records, last_date)]"""
    results = []
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            content = f.read()
    except:
        return results
    # 匹配表格行: | [name](url) | location | records | ... | date |
    pattern = r'\[([^\]]+)\]\((https://www\.importinfo\.com/[^)]+)\)\s*\|\s*([^|]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d-]+)'
    for m in re.finditer(pattern, content):
        name = m.group(1).strip()
        url = m.group(2).strip()
        location = m.group(3).strip()
        records = m.group(4).replace(',', '')
        date = m.group(7).strip()
        if is_relevant(name):
            results.append((name, url, location, records, date))
    return results

def main():
    done = set()
    if os.path.exists(DONE_LOG):
        with open(DONE_LOG, encoding='utf-8') as f:
            done = set(l.strip() for l in f if l.strip())
    
    # 输出文件头
    new_file = not os.path.exists(OUT_CSV)
    
    files = sorted(glob.glob(os.path.join(IN_DIR, '*.txt')))
    total_new = 0
    for fp in files:
        fn = os.path.basename(fp)
        if fn in done:
            continue
        companies = parse_file(fp)
        if companies:
            with open(OUT_CSV, 'a', encoding='utf-8-sig', newline='') as f:
                w = csv.writer(f)
                if new_file and os.path.getsize(OUT_CSV) == 0:
                    w.writerow(['company','url','location','total_records','last_shipment','source'])
                    new_file = False
                for name, url, loc, rec, dt in companies:
                    w.writerow([name, url, loc, rec, dt, 'ImportInfo'])
            total_new += len(companies)
        with open(DONE_LOG, 'a', encoding='utf-8') as f:
            f.write(fn + '\n')
    
    # 统计
    if os.path.exists(OUT_CSV):
        with open(OUT_CSV, encoding='utf-8-sig') as f:
            count = sum(1 for _ in f) - 1
        print(f'ImportInfo 行业相关公司: {count} 家 (本次新增 {total_new})')
    else:
        print('无输出')

if __name__ == '__main__':
    main()
