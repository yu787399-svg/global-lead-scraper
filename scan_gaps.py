"""扫描所有国家 CSV 的电话缺口，输出需要补电话的记录列表"""
import os, csv, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import OUTPUT_DIR

countries_dir = [d for d in os.listdir(OUTPUT_DIR) if os.path.isdir(os.path.join(OUTPUT_DIR, d))]
countries_dir.sort()

total_all = 0
total_phone = 0
total_empty = 0

for country in countries_dir:
    csv_path = os.path.join(OUTPUT_DIR, country, f"{country}_ebike_energy.csv")
    if not os.path.exists(csv_path):
        continue
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    
    has_phone = sum(1 for r in rows if r.get("phone", "").strip())
    empty_phone = len(rows) - has_phone
    pct = has_phone/len(rows)*100 if rows else 0
    
    total_all += len(rows)
    total_phone += has_phone
    total_empty += empty_phone
    
    flag = "⚠️ NEEDS PHONE" if pct < 90 else "✅"
    print(f"{flag} {country:20s}: {len(rows):4d} total | {has_phone:4d} phone ({pct:5.1f}%) | {empty_phone:4d} EMPTY")
    
    # 输出空电话的记录（用于后续补）
    if empty_phone > 0 and pct < 90:
        for r in rows:
            if not r.get("phone", "").strip():
                print(f"   EMPTY: {r.get('city','')} | {r.get('company','')[:60]} | {r.get('category','')}")

print(f"\n{'='*60}")
print(f"TOTAL: {total_all} shops | {total_phone} with phone ({total_phone/total_all*100:.1f}%) | {total_empty} empty phone")
