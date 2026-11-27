"""Show data samples for field verification"""
import csv, os

BASE = r"."

countries = ["Spain", "France", "South_Korea", "United_States", "Russia", "Japan"]

print("=" * 90)
print("CSV FIELDS (表头):")
print("=" * 90)

for c in countries:
    csv_path = os.path.join(BASE, c, f"{c}_ebike_energy.csv")
    if not os.path.exists(csv_path):
        continue
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        headers = reader.fieldnames

    print(f"\n{'─'*90}")
    print(f"📁 {c}/{c}_ebike_energy.csv  (共 {len(rows)} 行)")
    print(f"{'─'*90}")
    print(f"  表头: {headers}")
    print(f"{'─'*90}")

    shown = 0
    for r in rows:
        if shown >= 3:
            break
        if not r.get("phone", "").strip():
            continue
        print(f"  📍 country   : {r.get('country', '?')}")
        print(f"  🏙️  city      : {r.get('city', '?')}")
        print(f"  🏪 company   : {r.get('company', '?')[:70]}")
        print(f"  📞 phone     : {r.get('phone', '?')}")
        print(f"  🏷️  category  : {r.get('category', '?')}")
        print(f"  📧 email     : {r.get('email', '-')}")
        print(f"  🌐 website   : {r.get('website', '-')}")
        print(f"  📍 address   : {r.get('address', '-')}")
        print(f"  ⭐ rating    : {r.get('rating', '-')}")
        print(f"  💬 reviews   : {r.get('reviews', '-')}")
        print(f"  🔗 source    : {r.get('source', '-')}")
        print(f"  📅 first_seen: {r.get('first_seen', '?')}")
        print(f"  {'─'*50}")
        shown += 1

# === 字段填充率统计 ===
print(f"\n{'='*90}")
print("📊 字段填充率统计（全部 28 国）:")
print(f"{'='*90}")

all_rows = []
for c in os.listdir(BASE):
    csv_path = os.path.join(BASE, c, f"{c}_ebike_energy.csv")
    if not os.path.exists(csv_path):
        continue
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    all_rows.extend(rows)

total = len(all_rows)
print(f"  总行数: {total}\n")
for field in ["country", "city", "company", "phone", "email", "website", "category", "address", "rating", "reviews", "source", "first_seen"]:
    filled = sum(1 for r in all_rows if r.get(field, "").strip())
    pct = filled / total * 100 if total else 0
    bar = "█" * int(pct / 5) + "░" * (20 - int(pct / 5))
    print(f"  {field:12s}: {filled:4d}/{total} = {pct:5.1f}%  {bar}")

print(f"\n{'='*90}")
print("⚠️  注意: email / website / address / rating / reviews 全是空字段")
print("    原因: GMaps feed 列表视图不含这些信息，必须点击每张卡片 → 详情面板提取")
print(f"{'='*90}")
