"""RECOVER + MERGE ALL old + new data"""
import os, csv, sys
from datetime import datetime

BASE = r"."
FIELDS = ["country","city","company","phone","email","website","category","image_url","address","rating","reviews","source","first_seen"]

countries = ["Russia","Ukraine","Germany","France","Poland","Italy","Spain","Thailand",
             "Vietnam","Indonesia","Brazil","Mexico","United_Arab_Emirates","United_States",
             "United_Kingdom","India","Japan","South_Korea","Canada","Australia",
             "South_Africa","Egypt"]

grand = grand_p = 0
for c in countries:
    cdir = os.path.join(BASE, c)
    if not os.path.isdir(cdir): continue
    
    all_rows = []
    
    # 1) 先读旧总表 (如果还有)
    main_csv = os.path.join(cdir, f"{c}_ebike_energy.csv")
    if os.path.exists(main_csv):
        with open(main_csv, "r", encoding="utf-8-sig") as f:
            all_rows.extend(list(csv.DictReader(f)))
    
    # 2) 读所有每城文件 (*_ebike.csv)
    for fn in os.listdir(cdir):
        if fn.endswith("_ebike.csv") and fn != f"{c}_ebike_energy.csv":
            fp = os.path.join(cdir, fn)
            with open(fp, "r", encoding="utf-8-sig") as f:
                all_rows.extend(list(csv.DictReader(f)))
    
    if not all_rows: continue
    
    # 3) 去重 (city+company+phone)
    seen = set(); unique = []
    for r in all_rows:
        q = (r.get("city","").lower(), r.get("company","").lower(), (r.get("phone") or "").lower())
        if q in seen: continue
        seen.add(q)
        unique.append(r)
    
    # 4) 写总表
    with open(main_csv, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader(); writer.writerows(unique)
    
    t = len(unique); p = sum(1 for r in unique if r.get("phone","").strip())
    cities = sorted(set(r["city"] for r in unique))
    grand += t; grand_p += p
    pct = f"{p/t*100:.1f}%" if t else "0%"
    print(f"  {c:20s}: {t:4d} shops | {pct:>8s} | {len(cities):2d} cities")

print(f"\n★★★ 全球总计: {grand} shops | {grand_p} phones ({grand_p/grand*100:.1f}%) ★★★")
