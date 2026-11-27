import csv
from collections import Counter

with open("Russia_ebike_energy.csv", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

print("=== RUSSIA FINAL ===")
print(f"Total: {len(rows)}")
phone_count = sum(1 for r in rows if r.get("phone", "").strip())
print(f"Phones: {phone_count} ({phone_count/len(rows)*100:.1f}%)")

cats = Counter(r.get("category") or "UNKNOWN" for r in rows)
print("\nCategories:")
for c, n in cats.most_common():
    print(f"  {c:22s} {n:4d}")

cities = Counter(r.get("city") or "?" for r in rows)
print(f"\nCity distribution ({len(cities)} cities):")
for c, n in cities.most_common():
    print(f"  {c:22s} {n:4d}")

print("\n--- ALL SHOPS (checking for any bad scooter/giro) ---")
bad = 0
for r in rows:
    n = r.get("company", "").lower()
    cat = r.get("category", "")
    has_bad = any(k in n for k in ["гироскутер", "hoverboard"])
    if has_bad and cat == "electric_bike":
        bad += 1
        print(f"  BAD [{r['city']}] {r['company']}")
if bad == 0:
    print("  All clean — no pure scooter/hoverboard shops in electric_bike category")
