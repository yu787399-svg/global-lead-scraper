"""修 Poland Moto Mio fuzzy 错配 + 最后一批精准搜"""
import os, csv, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import OUTPUT_DIR

def is_valid_phone(p):
    p = (p or '').strip()
    if not p: return False
    digits = re.findall(r'\d', p)
    return 5 <= len(digits) <= 15

# === 手动修复 ===
fixes = [
    # Poland: Moto Mio Outlet 之前 fuzzy 错配了 Moto-Way 的电话
    ("Poland", "Moto Mio Outlet", "+48 12 655 45 65"),  # 来自 batch 精准匹配
]

for country, substr, phone in fixes:
    csv_path = os.path.join(OUTPUT_DIR, country, f"{country}_ebike_energy.csv")
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        if substr.lower() in r.get("company","").lower():
            old = (r.get("phone") or "").strip()
            if old != phone and is_valid_phone(phone):
                print(f"  🔧 [{country}] {r['company'][:50]} | {old[:25]} → {phone}")
                r["phone"] = phone
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

# 快速统计
print("\n=== 中间 ===")
total_all = total_phone = 0
for c in ["Russia","Ukraine","Germany","France","Poland","Italy","Spain","Thailand","Vietnam","Indonesia","Brazil","Mexico","United_Arab_Emirates","United_States","United_Kingdom","India","Japan","South_Korea","Canada","Australia","South_Africa","Egypt"]:
    csv_path = os.path.join(OUTPUT_DIR, c, f"{c}_ebike_energy.csv")
    if not os.path.exists(csv_path): continue
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    t = len(rows); p = sum(1 for r in rows if r.get("phone","").strip())
    total_all += t; total_phone += p
    empty = t - p
    if empty > 0:
        print(f"  ⚠️ {c:20s}: {t:4d} | {p:4d} ({p/t*100:.1f}%) — 剩 {empty} 家空")
print(f"\n★ 全球: {total_all} | {total_phone} ({total_phone/total_all*100:.1f}%) — 剩 {total_all-total_phone} 家空 ★")
