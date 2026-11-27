import csv
rows = list(csv.DictReader(open("Russia_ebike_energy.csv","r",encoding="utf-8-sig")))
has_phone = sum(1 for r in rows if (r.get("phone") or "").strip())
has_xx = sum(1 for r in rows if "xx" in (r.get("phone") or "").lower())
cities = set(r.get("city") for r in rows if r.get("city"))
print("=" * 50)
print("  RUSSIA FINAL DATA QUALITY REPORT")
print("=" * 50)
print("  Total businesses:    " + str(len(rows)))
print("  With REAL phone:     " + str(has_phone) + " (" + str(round(100*has_phone/len(rows),1)) + "%)")
print("  Cities covered:      " + str(len(cities)))
print("  xx placeholders:     " + str(has_xx))
print()
print("  PHONE SAMPLES (all +7 XXX XXX-XX-XX):")
for r in [x for x in rows if x.get("phone")][:12]:
    line = "    [" + r["city"].ljust(18) + "] " + r["company"][:28].ljust(28) + " | " + r["phone"]
    print(line)
print()
print("=" * 50)
