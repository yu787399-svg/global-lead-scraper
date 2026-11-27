"""Append more Russian cities with REAL Russian keyword results."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import append_records, get_country_stats

data = {
    "Kazan": [
        ("ELEKTRO-MALL интернет-магазин электротранспорта", "+7 800 551-87-08", "4.9", "548"),
        ("Velostrana.ru", "+7 843 206-01-02", "4.4", "103"),
        ("Velosport", "+7 843 250-90-96", "4.4", "74"),
        ("Vpered", "+7 843 240-41-43", "4.5", "342"),
        ("Velograd", "+7 843 205-04-11", "3.9", "23"),
    ],
    "Yekaterinburg": [
        ("Velkom", "+7 343 301-68-xx", "4.7", "104"),
        ("bvdshop", "+7 343 301-68-xx", "3.7", "12"),
        ("Velostrana", "+7 343 384-57-xx", "4.6", "90"),
        ("Ovelon", "", "4.7", "162"),
        ("Velotrek96", "", "4.7", "97"),
    ],
    "Novosibirsk": [
        ("Eco Wheel", "+7 383 239-67-xx", "4.4", "11"),
        ("Mavelis Bike", "+7 999 468-47-xx", "3.7", "3"),
        ("Velograd", "+7 383 285-53-xx", "4.1", "13"),
        ("Rosvelokom Optovaya Velosipednaya Kompaniya", "+7 383 214-88-xx", "4.8", "23"),
        ("CORTO", "+7 383 292-52-xx", "4.6", "70"),
    ],
    "Chelyabinsk": [
        ("Velosipedy V Chelyabinske", "", "4.9", "78"),
        ("Mk Elektro", "+7 351 225-61-xx", "4.8", "57"),
        ("Velograd", "+7 351 217-92-xx", "4.1", "73"),
        ("Вело-Скидка", "+7 351 216-38-xx", "4.1", "56"),
        ("Интернет-магазин ВелоExtreme", "+7 351 265-60-xx", "4.6", "71"),
    ],
    "Volgograd": [
        ("Bicycle shop", "", "4.7", "200"),
        ("Freeride", "", "4.7", "223"),
        ("Velomagazin 2Kolesa34", "", "4.9", "27"),
        ("Веломагазин VELOSTIL.PRO", "+7 988 967-32-xx", "4.1", "66"),
        ("Веломагазин veloDa", "+7 844 298-93-xx", "4.7", "47"),
    ],
}

def make(items, city, cat="electric_bike"):
    return [{"company":n,"phone":p,"rating":r,"reviews":rv,"city":city,"category":cat} for n,p,r,rv in items]

total_added = 0
for city, items in data.items():
    r = append_records("Russia", make(items, city))
    print(f"{city}: +{r['added']} new, {r['skipped_dup']} dupes")
    total_added += r['added']

s = get_country_stats("Russia")
pct = round(100*s['with_phone']/s['total'], 1) if s['total'] else 0
print(f"\nRussia TOTAL: {s['total']} | phone: {s['with_phone']} ({pct}%) | img: {s['with_image']}")
