"""清洗已有数据 — 用phonenumbers验证电话, 无效号清空 + 统一E.164"""
import csv, os, re, json
from pathlib import Path
import sys
sys.path.insert(0, '.')
from _global_scraper import normalize_phone, country2iso, _NAME2ISO

BASE = r'.'
total = fixed = invalid = 0

print("📥 扫描所有国家文件夹...")
for root, dirs, files in os.walk(BASE):
    if '_vcf_contacts' in root or '_excel_export' in root or '_global_results' in root:
        continue
    for f in files:
        if not f.endswith('.csv') or '汇总' in f or '_master' in f or '_summary' in f:
            continue
        fp = os.path.join(root, f)
        country = os.path.basename(root)
        iso = country2iso(country)
        try:
            with open(fp,'r',encoding='utf-8-sig') as fh:
                rows = list(csv.DictReader(fh))
        except:
            continue
        
        changed = 0
        for r in rows:
            total += 1
            raw = r.get('phone','')
            if raw:
                clean = normalize_phone(raw, iso)
                if clean:
                    if clean != raw:
                        r['phone'] = clean
                        changed += 1
                        fixed += 1
                else:
                    r['phone'] = ''
                    changed += 1
                    invalid += 1
        
        if changed:
            fieldnames = list(rows[0].keys()) if rows else ['country']
            with open(fp,'w',encoding='utf-8-sig',newline='') as fh:
                w = csv.DictWriter(fh, fieldnames=fieldnames)
                w.writeheader()
                w.writerows(rows)
            print(f"   {country}: {len(rows)}条, 修正{changed}个电话")

print(f"\n✅ 总计: {total}条记录")
print(f"   修正格式: {fixed} 个 → E.164 国际格式")
print(f"   删除无效: {invalid} 个 (fax/假号/参考号)")
