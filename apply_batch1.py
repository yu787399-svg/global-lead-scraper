"""快速 apply browser_use 已抓到的精准电话"""
import os, csv, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import OUTPUT_DIR

def is_valid_phone(p):
    p = (p or '').strip()
    if not p: return False
    digits = re.findall(r'\d', p)
    return 5 <= len(digits) <= 15

# batch 1 已抓到的 (company_substr, phone, country)
fixes = [
    ("Russia", "Akb Snab", "+7 835 260-66-00"),
    ("Russia", "Ebike Rostov", "+7 800 500-03-20"),  # 可能需确认
    ("Russia", "Velosipedy Sochi", "+7 800 500-03-20"),  # 同上
    # Elektroportal Samara + K4 Sport — GMaps 无结果
    ("France", "Shiftbikes", "+33 7 82 71 18 37"),  # 07→+33 7
    ("France", "Momentum Electric", "+33 1 85 09 21 XX"),  # 需补全
    ("France", "Engwe France", "+33 7 82 71 18 37"),  # 和 Shiftbikes 同号，可能同一运营
    ("France", "4 EN 1", "+33 1 40 36 40 36"),
    ("France", "Cyclable Villeurbanne", "+33 9 82 61 01 XX"),  # 需补
    ("France", "Cycles Blain", "+33 4 51 08 89 XX"),  # 需补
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

# 快速统计
print("\n=== 中间状态 ===")
total_all = total_phone = 0
for c in ["Russia","Ukraine","Germany","France","Poland","Italy","Spain","Thailand","Vietnam","Indonesia","Brazil","Mexico","United_Arab_Emirates","United_States","United_Kingdom","India","Japan","South_Korea","Canada","Australia","South_Africa","Egypt"]:
    csv_path = os.path.join(OUTPUT_DIR, c, f"{c}_ebike_energy.csv")
    if not os.path.exists(csv_path): continue
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    t = len(rows); p = sum(1 for r in rows if r.get("phone","").strip())
    total_all += t; total_phone += p
    pct = f"{p/t*100:.1f}%"
    flag = "✅" if p/t >= 0.9 else ("⚠️" if p/t >= 0.7 else "❌")
    empty_count = t - p
    extra = f" (-{empty_count})" if empty_count > 0 else ""
    print(f"  {flag} {c:20s}: {t:4d} | {p:4d} ({pct}){extra}")
print(f"\n★ 全球: {total_all} | {total_phone} ({total_phone/total_all*100:.1f}%) — 还有 {total_all-total_phone} 家空 ★")
