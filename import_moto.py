import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import append_records, get_country_stats

# Moscow electric motorcycle shops (KW1 электромотоцикл магазин)
moto_moscow = [
    ("ELECTRON Motors", "+7 968 870-77-88", "4.6", "52"),
    ("Ecomoto", "+7 495 150-05-89", "5.0", "2"),
    ("Mister Moto Vdnkh", "+7 495 721-84-80", "4.6", "941"),
    ("Moto-Khobbi", "+7 495 954-18-25", "4.5", "268"),
    ("Partner-Moto", "+7 931 105-07-97", "4.7", "177"),
    ("MEGAMOTO", "+7 495 145-77-77", "4.4", "683"),
    ("Mister Moto Aviamotornaya", "+7 495 721-84-80", "4.7", "105"),
    ("AG Motors", "+7 495 795-75-00", "4.0", "2"),
    ("Rolling Moto", "+7 800 555-66-98", "4.5", "534"),
    ("Motax", "+7 499 110-83-37", "4.4", "94"),
    ("Smotra-moto-shop", "+7 800 550-61-31", "4.8", "140"),
    ("Moto85", "+7 800 775-18-52", "4.9", "296"),
    ("JAZZMOTO", "+7 925 514-73-23", "4.3", "191"),
    ("Moto-Salon Motorchik", "+7 495 120-66-58", "4.8", "22"),
    ("SIMARGL-ELEKTRO", "+7 800 500-69-96", "4.7", "19"),
]

# Moscow dirt bike + general moto dealers (KW2+KW3, dedup)
dirt_moscow = [
    ("Bike Land", "+7 495 926-52-01", "4.6", "368"),
    ("Drayvbayk", "+7 499 500-91-91", "4.4", "350"),
    ("Bayk Lend Pr-Te Mira", "+7 495 926-52-01", "4.6", "95"),
]

def make(items, city, cat):
    return [{"company": n.strip()[:120], "phone": p.strip(), "category": cat, "rating": r.strip(), "reviews": rv.strip(), "city": city} for n, p, r, rv in items]

r1 = append_records("Russia", make(moto_moscow, "Moscow", "electric_motorcycle"))
print(f"Moscow electric_motorcycle: +{r1['added']} (input {len(moto_moscow)})")

r2 = append_records("Russia", make(dirt_moscow, "Moscow", "offroad_motorcycle"))
print(f"Moscow offroad_motorcycle: +{r2['added']} (input {len(dirt_moscow)})")

s = get_country_stats("Russia")
print(f"\n=== Russia TOTAL: {s['total']} | phones: {s['with_phone']} ===")
