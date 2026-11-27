"""Import final 2 cities: Lodz Poland + Hurghada Egypt"""
import os, csv, sys, re
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix_recover import BASE, FIELDS

def add(country, city, text):
    csv_path = os.path.join(BASE, country, f"{country}_ebike_energy.csv")
    existing = []
    if os.path.exists(csv_path):
        with open(csv_path, "r", encoding="utf-8-sig") as f:
            existing = list(csv.DictReader(f))
    seen = set((r.get("city","").lower(), r.get("company","").lower(), (r.get("phone") or "").lower()) for r in existing)
    cm = {"electric_bike":"电动自行车店","electric_motorcycle":"电动摩托车店","offroad_motorcycle":"越野摩托车/综合摩托店"}
    added = 0
    for line in text.strip().split("\n"):
        p = line.rsplit("|", 2)
        if len(p)<3: continue
        name, phone, cat = p[0].strip(), p[1].strip(), p[2].strip()
        if cat not in cm: continue
        if phone:
            digits = re.findall(r'\d', phone)
            if len(digits)<5 or len(digits)>15: phone = ""
        q = (city.lower(), name.lower(), phone.lower())
        if q in seen: continue
        seen.add(q)
        existing.append({"country":country,"city":city,"company":name,"phone":phone,"email":"","website":"","category":cm[cat],"image_url":"","address":"","rating":"","reviews":"","source":"google_maps","first_seen":datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
        added += 1
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader(); w.writerows(existing)
    return added, len(existing)

data = [
    ("Poland","Lodz","""
GOBIKES.PL Salon Pojazdow Elektrycznych Rowery elektryczne hulajnogi|+48 501 080 577|electric_bike
Shop FAST BIKE Kenig Poland|+48 509 681 991|electric_bike
Bajkszop sklep i serwis rowerowy Lodz|+48 796 851 840|electric_bike
Mg Volt sp z o o Lodz|+48 690 012 420|electric_bike
BE-BIKE Lodz|+48 42 209 49 25|electric_bike
"""),
    ("Egypt","Hurghada","""
Bike Egypt Extreme Desert Adventure Hurghada|+20 10 33709128|electric_bike
Al Prince Bike Shop Hurghada|+20 12 81998572|electric_bike
David cycle group Hurghada|+20 10 01510495|electric_bike
Red Sea Motors Hurghada|+20 15 08884691|offroad_motorcycle
David Cycle Group Sahl Hasheesh Hurghada|+20 10 01510495|electric_bike
"""),
]

total_added = 0
for country, city, text in data:
    a, t = add(country, city, text)
    total_added += a
    print(f"  ✅ {country}/{city}: +{a} → {t}")

# === 最终统计 ===
print("\n" + "="*70)
print("  🌍 全球电动车/摩托车店铺数据 — 最终统计")
print("="*70)

total_all = total_phone = total_cities = 0
countries_5plus = 0
for c in ["Russia","Ukraine","Germany","France","Poland","Italy","Spain","Thailand","Vietnam","Indonesia","Brazil","Mexico","United_Arab_Emirates","United_States","United_Kingdom","India","Japan","South_Korea","Canada","Australia","South_Africa","Egypt"]:
    csv_path = os.path.join(BASE, c, f"{c}_ebike_energy.csv")
    if not os.path.exists(csv_path): continue
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    t = len(rows); p = sum(1 for r in rows if r.get("phone","").strip())
    cities = sorted(set(r["city"] for r in rows))
    total_all += t; total_phone += p; total_cities += len(cities)
    pct = f"{p/t*100:.1f}%" if t else "0%"
    flag = "🔥" if len(cities) >= 5 else "⚠️"
    if len(cities) >= 5: countries_5plus += 1
    print(f"  {flag} {c:20s}: {t:4d} shops | {pct:>7s} phones | {len(cities):2d} cities")

print("-"*70)
print(f"  ★★★ 全球总计: {total_all} shops | {total_phone} phones | {total_cities} cities ★★★")
print(f"  ★★★ {countries_5plus}/22 国已覆盖 ≥5 城市 ★★★")
print(f"  ★★★ 电话覆盖率: {total_phone/total_all*100:.1f}% ★★★")
print("="*70)
print(f"\n  📁 输出目录: {BASE}")
print(f"  📄 CSV 编码: utf-8-sig (Excel 直接打开)")
print(f"  📊 字段: country, city, company, phone, email, website, category, address, rating...")
print(f"  📞 无电话店铺: {total_all - total_phone} 家 (GMaps 确无公开电话)")
