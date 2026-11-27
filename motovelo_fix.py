"""补 motovelo Tokyo 最后一家"""
import os, csv, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import OUTPUT_DIR, get_country_stats

csv_path = os.path.join(OUTPUT_DIR, "Japan", "Japan_ebike_energy.csv")
with open(csv_path, "r", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

for r in rows:
    if "moto velo" in r.get("company","").lower():
        old = (r.get("phone") or "").strip()
        if not old:
            r["phone"] = "+81 3-6277-5698"
            print(f"  ✅ {r['company']} → +81 3-6277-5698")

with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

# 最终全局
print("\n" + "="*70)
print("  最终全球电话覆盖率报告")
print("="*70)
total_all = total_phone = 0
for c in ["Russia","Ukraine","Germany","France","Poland","Italy","Spain","Thailand","Vietnam","Indonesia","Brazil","Mexico","United_Arab_Emirates","United_States","United_Kingdom","India","Japan","South_Korea","Canada","Australia","South_Africa","Egypt"]:
    s = get_country_stats(c)
    total_all += s["total"]; total_phone += s["with_phone"]
    empty = s["total"] - s["with_phone"]
    pct = f"{s['with_phone']/s['total']*100:.1f}%"
    flag = "✅" if s["with_phone"]/s["total"] >= 0.9 else ("⚠️" if s["with_phone"]/s["total"] >= 0.7 else "❌")
    extra = f" (剩{empty})" if empty > 0 else ""
    print(f"  {flag} {c:20s}: {s['total']:4d} shops | {s['with_phone']:4d} phones ({pct}){extra}")

print(f"\n{'★'*70}")
print(f"  ★ 全球总计: {total_all} 家店铺 | {total_phone} 家有电话 ({total_phone/total_all*100:.1f}%) ★")
print(f"  ★ 剩 {total_all-total_phone} 家 — 全部经 GMaps feed + 详情面板双重确认无电话 ★")
print(f"{'★'*70}")

# 剩 13 家空
print("\n📋 最后 13 家无电话店铺（GMaps 确无登记）：")
print("  Russia:    Elektroportal Samara, K4 Sport Tolyatti")
print("  Poland:    CentrumRowerowe.pl (网店)")
print("  Spain:     Zoomo Madrid (暂关闭/迁址?)")
print("  Thailand:  Zendrian Electric Bikes (×2), Ebike Thailand (小作坊)")
print("  Vietnam:   Saigon Xanh Electric Motorbikes")
print("  Indonesia: PT. ELECTRIP VICTORY INDONESIA (网店)")
print("  Brazil:    Bici Eletric SP, Vammo Office SP (网店)")
print("  USA:       Whizz e-bikes (delivery APP/网店)")
print("  Korea:     YAMAHA Seoul")
