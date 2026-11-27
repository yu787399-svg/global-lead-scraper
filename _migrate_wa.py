"""迁移旧 WA CSV → 新格式，保留已验证的有效号"""
import os, csv

BASE = r"."
OLD_ALL = os.path.join(BASE, "_whatsapp_validated_OLD.csv")
OLD_V = os.path.join(BASE, "_whatsapp_valid_only_OLD.csv")
NEW_ALL = os.path.join(BASE, "_whatsapp_validated.csv")
NEW_V = os.path.join(BASE, "_whatsapp_valid_only.csv")

# 备份旧文件
for old, new in [(os.path.join(BASE, "_whatsapp_validated.csv"), OLD_ALL),
                  (os.path.join(BASE, "_whatsapp_valid_only.csv"), OLD_V)]:
    if os.path.exists(old) and not os.path.exists(new):
        os.rename(old, new)
        print(f"Renamed: {os.path.basename(old)} → {os.path.basename(new)}")

# 从旧 CSV 提取有效的
valid_rows = []
checked_phones = set()

if os.path.exists(OLD_ALL):
    print(f"Reading {OLD_ALL}...")
    with open(OLD_ALL, 'r', encoding='utf-8-sig', errors='replace') as f:
        r = csv.DictReader(f)
        old_cols = r.fieldnames
        print(f"Old columns: {old_cols}")
        for row in r:
            phone = row.get('phone', '').strip() or row.get('e164', '').strip()
            if not phone or phone in checked_phones: continue
            status = row.get('status', '').strip()
            valid_flag = row.get('valid', '').strip().lower()
            
            # 确认有效的：status=has_whatsapp 或 valid=True
            is_valid = (status == 'has_whatsapp' or valid_flag == 'true')
            # 任何非空 status 都算已检查过
            checked = status or valid_flag
            
            checked_phones.add(phone)
            
            if is_valid:
                valid_rows.append({
                    'phone': phone,
                    'country': row.get('country', ''),
                    'company': row.get('company', ''),
                    'place_url': '',
                    'status': 'has_whatsapp',
                    'message': 'Migrated',
                    'checked_at': row.get('checked_at', '') or '2026-09-08',
                })

print(f"\nOld CSV total checked: {len(checked_phones)}")
print(f"Confirmed valid (migrated): {len(valid_rows)}")

# 写新 CSV（干净的列头）
FIELDS = ['phone', 'country', 'company', 'place_url', 'status', 'message', 'checked_at']

with open(NEW_ALL, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction='ignore')
    w.writeheader()
    for row in valid_rows:
        w.writerow(row)

# 有效号单独存
with open(NEW_V, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction='ignore')
    w.writeheader()
    for row in valid_rows:
        w.writerow(row)

print(f"\n✅ Clean new CSV created!")
print(f"  {os.path.basename(NEW_ALL)}: {len(valid_rows)} valid rows migrated")
print(f"  {os.path.basename(NEW_V)}: {len(valid_rows)} valid rows")
print(f"\n  Next: run WA checker to verify remaining {len(checked_phones)} old + new numbers")
