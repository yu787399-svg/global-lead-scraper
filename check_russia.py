import sys, csv, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import get_country_stats

stats = get_country_stats("Russia")
print("Russia total:", stats["total"], "| phone:", stats["with_phone"], "| img:", stats["with_image"])

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Russia_ebike_energy.csv")
with open(path, "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    cities = {}
    cats = {}
    for r in reader:
        c = r["city"]
        cities[c] = cities.get(c, 0) + 1
        cat = r["category"]
        cats[cat] = cats.get(cat, 0) + 1
    print("\nBy city:")
    for k, v in sorted(cities.items()):
        print(f"  {k}: {v}")
    print("\nBy category:")
    for k, v in sorted(cats.items()):
        print(f"  {k}: {v}")
