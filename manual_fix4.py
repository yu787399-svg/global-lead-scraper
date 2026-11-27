"""手动修 4 家 parse_pipe 切错 + 1 家 fuzzy 错配的"""
import os, csv, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import OUTPUT_DIR

# (country, substr_in_company, correct_phone)
manual_fixes = [
    # UAE — 公司名含 | 导致 parse_pipe 切错
    ("United_Arab_Emirates", "Ducati Dubai", "+971 4 333 0085"),
    ("United_Arab_Emirates", "Sharmax Motors", "+971 4 777 6810"),
    ("United_Arab_Emirates", "Dubai Auto Gallery", "+971 4 435 4071"),
    # Australia — Bikebiz 之前 fuzzy 错配 Procycles 电话，清空后重新来
    ("Australia", "Bikebiz", "+61 2 9682 2999"),
]

for country, substr, phone in manual_fixes:
    csv_path = os.path.join(OUTPUT_DIR, country, f"{country}_ebike_energy.csv")
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    changed = False
    for r in rows:
        if substr.lower() in r.get("company","").lower():
            old = r.get("phone","") or "(empty)"
            if old != phone:
                print(f"  🔧 [{country}] {r['company'][:50]} | {old} → {phone}")
                r["phone"] = phone
                changed = True
    if changed:
        with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

print("\n=== 最终统计 ===")
total_all = total_phone = 0
for c in ["Russia","Ukraine","Germany","France","Poland","Italy","Spain","Thailand","Vietnam","Indonesia","Brazil","Mexico","United_Arab_Emirates","United_States","United_Kingdom","India","Japan","South_Korea","Canada","Australia","South_Africa","Egypt"]:
    csv_path = os.path.join(OUTPUT_DIR, c, f"{c}_ebike_energy.csv")
    if not os.path.exists(csv_path):
        continue
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    t = len(rows); p = sum(1 for r in rows if r.get("phone","").strip())
    total_all += t; total_phone += p
    pct = f"{p/t*100:.1f}%"
    flag = "✅" if p/t >= 0.9 else ("⚠️" if p/t >= 0.7 else "❌")
    print(f"  {flag} {c:20s}: {t:4d} | {p:4d} ({pct})")
print(f"\n★ 全球: {total_all} shops | {total_phone} phones ({total_phone/total_all*100:.1f}%) ★")
