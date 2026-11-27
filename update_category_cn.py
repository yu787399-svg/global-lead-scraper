"""
把所有国家 CSV 的 category 字段从英文改成中文
"""
import os, csv, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import OUTPUT_DIR

CATEGORY_MAP = {
    "electric_bike": "电动自行车店",
    "electric_motorcycle": "电动摩托车店",
    "offroad_motorcycle": "越野摩托车/综合摩托店",
    "energy_storage": "电池储能仓库",
}

countries_dir = sorted([d for d in os.listdir(OUTPUT_DIR) if os.path.isdir(os.path.join(OUTPUT_DIR, d))])

total_updates = 0
total_rows = 0

for country in countries_dir:
    csv_path = os.path.join(OUTPUT_DIR, country, f"{country}_ebike_energy.csv")
    if not os.path.exists(csv_path):
        continue
    
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        rows = list(reader)
    
    changed = 0
    for r in rows:
        old_cat = r.get("category", "")
        if old_cat in CATEGORY_MAP:
            r["category"] = CATEGORY_MAP[old_cat]
            changed += 1
        total_rows += 1
    
    if changed > 0:
        with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        print(f"  ✅ {country}: {changed}/{len(rows)} categories → 中文")
        total_updates += changed
    else:
        print(f"  ⏭ {country}: 已是中文或无需改")

print(f"\n=== CATEGORY 中文更新完成 ===")
print(f"  总更新: {total_updates}/{total_rows} 行")
print(f"  映射表: {CATEGORY_MAP}")
