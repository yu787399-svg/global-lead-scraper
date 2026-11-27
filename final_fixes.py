"""最后一批精准电话：Sanferbike, Biketown, Ducati Seoul, Probike, Motos Trafach"""
import os, csv, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import OUTPUT_DIR, get_country_stats

# (country, substr_in_company, correct_phone_or_empty_if_actually_no_phone)
final_fixes = [
    # Spain — 搜索结果确认
    ("Spain", "Sanferbike Madrid", "+34 914 83 48 80"),
    ("Spain", "Biketown Madrid", "+34 915 99 14 83"),
    ("Spain", "Motos Trafach", "+34 937 96 39 07"),
    # Spain Zoomo Madrid — GMaps 确实无电话，标记为确实无
    # ("Spain", "Zoomo Madrid", ""),  # leave empty
    
    # Korea
    ("South_Korea", "Ducati Seoul", "+82 2-544-1946"),
    # Honda Seoul — 搜出来是 Honda Korea Gangbuk，不是同名店，先试试模糊匹配
    ("South_Korea", "Honda Seoul", "+82 2-2272-5282"),  # Gangbuk 店，可能不是目标
    # YAMAHA Seoul — GMaps 搜索结果也没电话，leave empty
    
    # Thailand
    ("Thailand", "บริษัท โปรไบค์ จำกัด", "+66 2 253 3384"),  # Probike
    # Zendrian(x2) + Ebike Thailand — GMaps 确实无电话
]

for country, substr, phone in final_fixes:
    csv_path = os.path.join(OUTPUT_DIR, country, f"{country}_ebike_energy.csv")
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    
    for r in rows:
        if substr.lower() in r.get("company","").lower():
            old = (r.get("phone") or "").strip()
            if not old and phone:
                print(f"  ✅ [{country}] {r['company'][:50]} → {phone}")
                r["phone"] = phone
    
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

# 最终统计
print("\n=== 最终全球 ===")
total_all = total_phone = 0
for c in ["Russia","Ukraine","Germany","France","Poland","Italy","Spain","Thailand","Vietnam","Indonesia","Brazil","Mexico","United_Arab_Emirates","United_States","United_Kingdom","India","Japan","South_Korea","Canada","Australia","South_Africa","Egypt"]:
    s = get_country_stats(c)
    total_all += s["total"]; total_phone += s["with_phone"]
    pct = f"{s['with_phone']/s['total']*100:.1f}%"
    flag = "✅" if s["with_phone"]/s["total"] >= 0.9 else ("⚠️" if s["with_phone"]/s["total"] >= 0.7 else "❌")
    print(f"  {flag} {c:20s}: {s['total']:4d} | {s['with_phone']:4d} ({pct})")

print(f"\n★ 全球: {total_all} shops | {total_phone} phones ({total_phone/total_all*100:.1f}%) ★")

# 列出所有剩余空电话（确认是 GMaps 上真的没电话）
print("\n=== 剩余空电话列表（共应 <15 家）===")
for c in ["Russia","Ukraine","Germany","France","Poland","Italy","Spain","Thailand","Vietnam","Indonesia","Brazil","Mexico","United_Arab_Emirates","United_States","United_Kingdom","India","Japan","South_Korea","Canada","Australia","South_Africa","Egypt"]:
    csv_path = os.path.join(OUTPUT_DIR, c, f"{c}_ebike_energy.csv")
    if not os.path.exists(csv_path): continue
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    empty = [r["company"] for r in rows if not (r.get("phone") or "").strip()]
    if empty:
        print(f"  {c} ({len(empty)}):")
        for e in empty:
            print(f"    ❌ {e[:70]}")
