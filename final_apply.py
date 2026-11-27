"""apply Poland 3 + 快速统计"""
import os, csv, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import OUTPUT_DIR

def is_valid_phone(p):
    p = (p or '').strip()
    if not p: return False
    digits = re.findall(r'\d', p)
    return 5 <= len(digits) <= 15

fixes = [
    ("Poland", "Revor", "+48 12 626 10 34"),
    ("Poland", "Amperi", "+48 12 396 45 54"),
    ("Poland", "RoweryStylowe", "+48 71 343 20 29"),
    # CentrumRowerowe.pl — GMaps 确无电话
]

for country, substr, phone in fixes:
    csv_path = os.path.join(OUTPUT_DIR, country, f"{country}_ebike_energy.csv")
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        if substr.lower() in r.get("company","").lower():
            old = (r.get("phone") or "").strip()
            if not old and is_valid_phone(phone):
                print(f"  ✅ [{country}] {r['company'][:50]} → {phone}")
                r["phone"] = phone
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

# 统计
print("\n=== 状态 ===")
total_all = total_phone = 0
for c in ["Russia","Ukraine","Germany","France","Poland","Italy","Spain","Thailand","Vietnam","Indonesia","Brazil","Mexico","United_Arab_Emirates","United_States","United_Kingdom","India","Japan","South_Korea","Canada","Australia","South_Africa","Egypt"]:
    csv_path = os.path.join(OUTPUT_DIR, c, f"{c}_ebike_energy.csv")
    if not os.path.exists(csv_path): continue
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    t = len(rows); p = sum(1 for r in rows if r.get("phone","").strip())
    total_all += t; total_phone += p
    empty = t - p
    pct = f"{p/t*100:.1f}%"
    flag = "✅" if p/t >= 0.9 else ("⚠️" if p/t >= 0.7 else "❌")
    extra = f" (-{empty})" if empty > 0 else ""
    print(f"  {flag} {c:20s}: {t:4d} | {p:4d} ({pct}){extra}")
print(f"\n★ 全球: {total_all} | {total_phone} ({total_phone/total_all*100:.1f}%) — 剩 {total_all-total_phone} 家空 ★")

# 列出最终空电话
print("\n=== 最终空电话（确认 GMaps 无）===")
for c in ["Russia","Ukraine","Germany","France","Poland","Italy","Spain","Thailand","Vietnam","Indonesia","Brazil","Mexico","United_Arab_Emirates","United_States","United_Kingdom","India","Japan","South_Korea","Canada","Australia","South_Africa","Egypt"]:
    csv_path = os.path.join(OUTPUT_DIR, c, f"{c}_ebike_energy.csv")
    if not os.path.exists(csv_path): continue
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    empty = [(r["city"], r["company"]) for r in rows if not (r.get("phone") or "").strip()]
    if empty:
        print(f"\n  {c} ({len(empty)}):")
        for city, name in empty:
            print(f"    ❌ [{city}] {name[:70]}")
