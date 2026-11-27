"""Import batch4_raw.txt (Playwright output) into country CSVs"""
import os, csv, re, sys
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix_recover import BASE, FIELDS

def clean_address(raw):
    if not raw:
        return ""
    s = raw.strip()
    if '"' in s or len(s) < 6:
        return ""
    bad_words = ['Directions','Visit Site','Delivery','In-store','Curbside','pickup','Shopping','Open','Closed','Website','Phone','No-contact','Onsite','Fast','Booking','Payment','Reservation','Online only','Limited','Special','Offer','New','Used','Travel agency','Car dealer','Sporting goods','Electronics','Shopping mall','Department store','Restaurant','Cafe','Bakery','Grocery','Supermarket','Hotel','Lodging','Apartment','Condominium','School','University','College','Government','Museum','Church','Temple','Mosque']
    sl = s.lower()
    for bw in bad_words:
        if bw.lower() in sl: return ""
    has_num = bool(re.search(r'\d', s))
    has_addr_word = bool(re.search(r',|\b(St|Street|Rd|Road|Ave|Avenue|Blvd|Boulevard|Ln|Lane|Dr|Drive|Way|Pl|Place|Ct|Court|Sq|Square|Plaza|Av|Bd|Rua|Rua\.|Strasse|Str\b|Straße|Ulitsa|Ul\b|Prospekt|Prospect|Promenade|Esplanade|Strand|Hafen|Porto|Largo|Lg|Corso|Via|Viale|Calle|C\.|Pl\.|Praca|Praça|Taman|Jalan|Soi|Blv|Blvd\.|No\.|No:|Nr\.|ul\.|sw\.|al\.|pl\.|ulica|aleja|place|street|road|avenue|highway|lane)\b', s, re.I))
    if not has_num and not has_addr_word: return ""
    return s[:140] if len(s) > 150 else s

def add_pipe(country, city, line):
    csv_path = os.path.join(BASE, country, f"{country}_ebike_energy.csv")
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    existing = []
    if os.path.exists(csv_path):
        with open(csv_path, "r", encoding="utf-8-sig") as f:
            existing = list(csv.DictReader(f))
    seen = set((r.get("city","").lower(), r.get("company","").lower(), (r.get("phone") or "").lower()) for r in existing)
    cm = {"electric_bike":"电动自行车店","electric_motorcycle":"电动摩托车店","offroad_motorcycle":"越野摩托车/综合摩托店"}
    parts = line.split("|")
    if len(parts) < 3: return "skip"
    name = parts[0].strip()
    phone = parts[1].strip() if len(parts) > 1 else ""
    cat = parts[2].strip() if len(parts) > 2 else "electric_bike"
    reviews = parts[4].strip() if len(parts) > 4 else ""
    address = parts[5].strip() if len(parts) > 5 else ""
    place_url = parts[6].strip() if len(parts) > 6 else ""
    
    if cat not in cm: return "skip"
    if phone:
        digits = re.findall(r'\d', phone)
        if len(digits) < 5 or len(digits) > 15: phone = ""
    reviews = re.sub(r'[^\d]', '', reviews) if reviews else ""
    if reviews and len(reviews) < 2: reviews = ""
    address = clean_address(address)
    
    q = (city.lower(), name.lower(), phone.lower())
    if q in seen:
        for r in existing:
            if (r.get("city","").lower() == q[0] and r.get("company","").lower() == q[1] and (r.get("phone") or "").lower() == q[2]):
                changed = False
                if not r.get("address","").strip() and address: r["address"] = address; changed = True
                if not r.get("reviews","").strip() and reviews: r["reviews"] = reviews; changed = True
                if not r.get("image_url","").strip() and place_url: r["image_url"] = place_url; changed = True
                if changed: return "update"
                break
        return "dup"
    
    seen.add(q)
    existing.append({
        "country": country, "city": city, "company": name, "phone": phone,
        "email": "", "website": "", "category": cm.get(cat, cat),
        "image_url": place_url, "address": address, "rating": "",
        "reviews": reviews, "source": "google_maps",
        "first_seen": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader(); w.writerows(existing)
    return "new"

if __name__ == "__main__":
    raw = os.path.join(os.path.dirname(os.path.abspath(__file__)), "batch4_raw.txt")
    if not os.path.exists(raw):
        print(f"❌ {raw} 不存在！先跑 python scrape_batch4.py")
        sys.exit(1)
    
    counts = {"new":0, "update":0, "dup":0, "skip":0}
    per_country = {}
    with open(raw, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or "||" not in line: continue
            country, city, pipe = line.split("||", 2)
            r = add_pipe(country.strip(), city.strip(), pipe)
            counts[r] = counts.get(r, 0) + 1
            k = (country.strip(), city.strip())
            per_country[k] = per_country.get(k, {"new":0,"update":0})
            if r == "new": per_country[k]["new"] += 1
            if r == "update": per_country[k]["update"] += 1
    
    print(f"🎉 batch4_raw.txt 导入完成: {counts}")
    for (c, city), v in sorted(per_country.items()):
        print(f"  🆕 {c}/{city}: +{v['new']} 🔄{v['update']}")
    
    # Global stats
    print("\n" + "="*70)
    total_all = total_phone = total_addr = total_rev = 0
    for c in sorted(os.listdir(BASE)):
        csv_path = os.path.join(BASE, c, f"{c}_ebike_energy.csv")
        if not os.path.exists(csv_path): continue
        with open(csv_path, "r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        t = len(rows)
        p = sum(1 for r in rows if r.get("phone","").strip())
        ad = sum(1 for r in rows if r.get("address","").strip())
        rv = sum(1 for r in rows if r.get("reviews","").strip())
        total_all += t; total_phone += p; total_addr += ad; total_rev += rv
        pct_a = f"{ad/t*100:.0f}%" if t else "0%"
        pct_r = f"{rv/t*100:.0f}%" if t else "0%"
        print(f"  {c:20s}: {t:4d} | addr={pct_a:>4s} | reviews={pct_r:>4s} | phone={p/t*100:.1f}%")
    print("-"*70)
    print(f"  ★★★ 全球: {total_all} shops | phone {total_phone} ({total_phone/total_all*100:.1f}%) | addr {total_addr} ({total_addr/total_all*100:.0f}%) | reviews {total_rev} ({total_rev/total_all*100:.0f}%) ★★★")
