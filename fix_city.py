"""Fix empty city fields using phone prefix mapping."""
import csv
from collections import Counter

path = "Russia_ebike_energy.csv"
with open(path, "r", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))
    fields = list(rows[0].keys()) if rows else []

prefix_map = {
    "495": "Moscow", "499": "Moscow", "498": "Moscow",
    "812": "Saint Petersburg",
    "473": "Voronezh",
}

fixed = 0
for r in rows:
    if not (r.get("city") or "").strip():
        phone = (r.get("phone") or "").replace("+", "").replace(" ", "")
        matched = False
        for prefix, city in prefix_map.items():
            if phone.startswith("7" + prefix) or phone.startswith("8" + prefix):
                r["city"] = city
                fixed += 1
                matched = True
                break
        if not matched:
            name = (r.get("company") or "").lower()
            if any(k in name for k in ["voronezh", "воронеж", "avs-elektro", "velokross", "like bike", "kolecoff", "sportiv", "velobazar", "eco-velik", "veloru"]):
                r["city"] = "Voronezh"
                fixed += 1

with open(path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)

cities = Counter(r["city"] or "EMPTY" for r in rows)
no_city = cities.get("EMPTY", 0)
print(f"Fixed: {fixed} | Still empty: {no_city}")
print(f"Total: {len(rows)} | With phone: {sum(1 for r in rows if r.get('phone'))}")
print()
for c, n in sorted(cities.items(), key=lambda x: -x[1]):
    print(f"  {c:20s}: {n}")
