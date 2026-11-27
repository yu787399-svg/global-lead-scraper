"""Fix remaining 17 empty city rows — manual mapping from batch1 source."""
import csv

path = "Russia_ebike_energy.csv"
with open(path, "r", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))
    fields = list(rows[0].keys())

# Moscow batch1 companies (with missing city)
moscow_batch1 = [
    "GiroBay.ru", "Elektrovelosipedy Vzroslyye", "Tarantasik",
    "Велосипеды SHULZ & STRIDA", "Elbike",
]
# SPB batch1 companies (with missing city)
spb_batch1 = [
    "Velopiter.ru", "El-Velo", "ВЕЛОДРАЙВ", "Eco-wheels",
    "Authorbike", "Велосипеды SHULZ и STRIDA", "FUNNYWHEELS",
    "RealVelo", "Get-scooter",
]
# Voronezh batch1 companies (with missing city)
voronezh_batch1 = [
    "EcoVelik.ru", "Velo.ru", "Velosipedy",
]

for r in rows:
    if (r.get("city") or "").strip():
        continue
    name = (r.get("company") or "").strip()
    # partial match
    for m in moscow_batch1:
        if m.lower() in name.lower() or name.lower() in m.lower():
            r["city"] = "Moscow"
            break
    if r.get("city"):
        continue
    for s in spb_batch1:
        if s.lower() in name.lower() or name.lower() in s.lower():
            r["city"] = "Saint Petersburg"
            break
    if r.get("city"):
        continue
    for v in voronezh_batch1:
        if v.lower() in name.lower() or name.lower() in v.lower():
            r["city"] = "Voronezh"
            break

# Verify no empties left
empty_left = sum(1 for r in rows if not (r.get("city") or "").strip())
print(f"Empty city remaining: {empty_left}")

with open(path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)

# Final summary
from collections import Counter
cities = Counter(r["city"] for r in rows if r.get("city"))
print(f"\nFinal: {len(rows)} total, {len(cities)} cities, {sum(1 for c in cities.values())} with city")
print(f"Phones: {sum(1 for r in rows if r.get('phone'))}/{len(rows)}")
for c, n in sorted(cities.items(), key=lambda x: -x[1]):
    print(f"  {c:22s}: {n}")
