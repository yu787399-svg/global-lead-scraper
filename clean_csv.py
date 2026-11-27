import csv, sys, os

path = os.path.join(os.path.dirname(__file__), "Russia_ebike_energy.csv")
with open(path, encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

print(f"Before clean: {len(rows)} rows")

kept = []
removed = []
for r in rows:
    name_lower = r["company"].lower()
    cat = r["category"]
    # Remove all electric_scooter category (KW2 results)
    if cat == "electric_scooter":
        removed.append(r)
        continue
    # Remove shops whose PRIMARY business is scooter/hoverboard
    scooter_only_kw = ["самокат", "гироскутер", "hoverboard", "scooter"]
    electro_kw = ["вело", "велосипед", "bike", "electrotransport", "электротранспорт", "электровелосипед", "электро", "мото", "аккумулятор"]
    is_scooter = any(kw in name_lower for kw in scooter_only_kw)
    has_other = any(kw in name_lower for kw in electro_kw)
    if is_scooter and not has_other:
        removed.append(r)
        continue
    kept.append(r)

print(f"Removed scooter/hoverboard shops: {len(removed)}")
print(f"After clean: {len(kept)} rows")

fields = rows[0].keys() if rows else []
with open(path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(kept)

print("CSV saved. Now showing removed:")
for r in removed:
    city = r.get("city", "?")
    company = r.get("company", "?")[:55]
    phone = r.get("phone", "")
    print(f"  [{city}] {company} | {phone}")
