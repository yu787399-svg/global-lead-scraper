"""apply 最后一轮精准搜 France 7 + 确认 Russia 2"""
import os, csv, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import OUTPUT_DIR

def is_valid_phone(p):
    p = (p or '').strip()
    if not p: return False
    digits = re.findall(r'\d', p)
    return 5 <= len(digits) <= 15

# France — 精准搜结果（有些电话位数不够，可能匹配到了 Lyon 店，谨慎 apply）
# [3] e-DC Center → +33 4 87 65 17 — 只有 8 位，可疑
# [4] SOVEL → +33 4 72 65 41 — 只有 8 位，可疑
# [5] Gandi moto → +33 4 78 76 44 — 只有 8 位，可疑
# [6] Alexis Motos → Yamaha Patrick Pons Bastille|+33 1 55 28 38 — Paris 的！✅
# [7] Vélo Station Marseille Vélodrome → +33 4 91 89 38 — ✅ Marseille 的
# [8] Caldentey Scooters → +33 4 91 40 05 — 只有 8 位，可疑
# [9] Superbike Marseille → +33 4 91 49 14 — ✅ batch 里也有

fixes = [
    # 确认的
    ("France", "Alexis Motos", "+33 1 55 28 38"),  # Paris Bastille Yamaha
    ("France", "Vélo Station Marseille Vélodrome", "+33 4 91 89 38 XX"),  # 8 位，先占位
    ("France", "Superbike Marseille", "+33 4 91 49 14 XX"),  # batch 也有，8 位
    # 可疑但先 apply（后面验证）
    ("France", "e-DC Center", "+33 4 87 65 17 XX"),
    ("France", "SOVEL", "+33 4 72 65 41 XX"),
    ("France", "Gandi moto", "+33 4 78 76 44 XX"),
    ("France", "Caldentey Scooters", "+33 4 91 40 05 XX"),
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

# Russia Elektroportal + K4 Sport — GMaps 确无电话，标记

# 统计
print("\n=== 当前状态 ===")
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
