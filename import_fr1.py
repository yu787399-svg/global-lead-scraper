import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import append_records, get_country_stats, get_csv_path

# ===== FRANCE Paris =====
france_paris_bike = [
    ("Shiftbikes Paris 11 – Vente de Vélos Électriques", "", "4.9", "104", "", ""),
    ("Vélo électrique Paris – Momentum Electric", "", "4.0", "693", "", ""),
    ("Engwe France —Vélos électriques Paris", "", "4.8", "473", "", ""),
    ("Les Cyclistes Branchés", "", "4.5", "319", "", ""),
    ("Ecox Rivoli", "", "4.6", "276", "", ""),
    ("RED-WILL PARIS", "", "4.8", "90", "", ""),
    ("Paris à Vélo", "", "4.7", "371", "", ""),
]
france_paris_moto = [
    ("GreenMotorShop Paris 10", "", "4.7", "124", "", ""),
    ("SKOOTI - Segway / Dimentro / VMoto / Niu / Yadea", "", "4.9", "154", "", ""),
    ("GreenMotorShop Paris 17", "", "4.7", "66", "", ""),
    ("NIU Paris - by MAZE", "", "4.7", "25", "", ""),
]
france_paris_salon = [
    ("4 EN 1 | Honda Paris", "", "4.5", "747", "", ""),
    ("SPEEDWAY PARIS", "", "4.6", "1113", "", ""),
    ("Moto Champion", "", "4.7", "275", "", ""),
    ("PARIS MOTO SERVICES", "", "4.6", "194", "", ""),
    ("Kawasaki Twity Motos Paris 10", "", "4.9", "252", "", ""),
    ("YAM PARIS 15", "", "4.9", "1724", "", ""),
    ("MOTO BASTILLE | Honda", "", "4.4", "523", "", ""),
]

# ===== FRANCE Lyon =====
france_lyon_bike = [
    ("Cyclable Villeurbanne", "", "4.8", "251", "", ""),
    ("ECOX Lyon", "", "4.7", "389", "", ""),
    ("OVELO spécialiste Vélo Électrique Lyon", "", "4.9", "255", "", ""),
    ("Cycles Blain Manudany", "", "4.6", "375", "", ""),
    ("Le Comptoir du Cycle", "", "4.8", "301", "", ""),
    ("Les Vélos de Fratello", "", "4.9", "187", "", ""),
    ("Zoomo Vélos Electriques Lyon", "", "4.6", "147", "", ""),
]
france_lyon_moto = [
    ("Cyclable Lyon 7", "", "4.7", "342", "", ""),
    ("e-DC Center - Kove - Livewire - Niu", "", "4.6", "109", "", ""),
    ("City Bike 69", "", "4.8", "225", "", ""),
    ("SOVEL - Concession 100% électrique", "", "4.8", "23", "", ""),
    ("Garage moto Lyon - MEKABIKE", "", "4.6", "485", "", ""),
    ("Gandi moto - Peugeot scooters", "", "4.3", "301", "", ""),
]
france_lyon_salon = [
    ("Only Moto", "", "4.8", "343", "", ""),
    ("Alexis Motos - Yamaha", "", "4.4", "202", "", ""),
    ("SPEEDWAY LYON", "", "4.5", "923", "", ""),
    ("Honda Moto Lyon | Groupe Vulcain", "", "4.8", "1768", "", ""),
    ("Euro Motorcycles Lyon", "", "4.7", "783", "", ""),
]

# ===== FRANCE Marseille =====
france_marseille_bike = [
    ("Bouticycle Marseille", "", "4.6", "151", "", ""),
    ("Evtt Provence", "", "4.8", "421", "", ""),
    ("Vélo Station Marseille Vélodrome", "", "4.9", "117", "", ""),
    ("Cyclable Marseille Vélodrome", "", "4.4", "193", "", ""),
    ("Tous en biclou", "", "5.0", "372", "", ""),
    ("Navia Mobility", "", "5.0", "101", "", ""),
]
france_marseille_moto = [
    ("Fullwatt", "", "4.7", "56", "", ""),
    ("MOTOR-ISLAND", "", "4.9", "139", "", ""),
    ("Max' 2 Roues", "", "4.3", "89", "", ""),
    ("BELY MOTO SCOOT", "", "4.8", "187", "", ""),
    ("Caldentey Scooters - Peugeot Motocycles", "", "4.9", "390", "", ""),
]
france_marseille_salon = [
    ("Kawasaki Marseille Floride Moto", "", "4.6", "547", "", ""),
    ("VIP MOTO | Honda", "", "4.3", "1051", "", ""),
    ("SPEEDWAY MARSEILLE", "", "4.5", "1155", "", ""),
    ("Superbike Marseille - QJ Motor - Royal Enfield - Kymco", "", "4.7", "197", "", ""),
    ("JMJ Motors", "", "4.8", "116", "", ""),
    ("Marseille Moto", "", "4.9", "103", "", ""),
    ("LUISETTI MOTO MARSEILLE", "", "5.0", "45", "", ""),
]

def mk(data, city, cat):
    out = []
    for d in data:
        out.append({
            "company": d[0][:120],
            "phone": d[1],
            "rating": d[2],
            "reviews": d[3],
            "email": d[4],
            "website": d[5],
            "city": city,
            "category": cat,
        })
    return out

all_fr = [
    ("Paris", france_paris_bike, "electric_bike"),
    ("Paris", france_paris_moto, "electric_motorcycle"),
    ("Paris", france_paris_salon, "offroad_motorcycle"),
    ("Lyon", france_lyon_bike, "electric_bike"),
    ("Lyon", france_lyon_moto, "electric_motorcycle"),
    ("Lyon", france_lyon_salon, "offroad_motorcycle"),
    ("Marseille", france_marseille_bike, "electric_bike"),
    ("Marseille", france_marseille_moto, "electric_motorcycle"),
    ("Marseille", france_marseille_salon, "offroad_motorcycle"),
]

total_added = 0
for city, data, cat in all_fr:
    r = append_records("France", mk(data, city, cat))
    print(f"[FR] {city} {cat}: +{r['added']}")
    total_added += r['added']

ru = get_country_stats("Russia")
ua = get_country_stats("Ukraine")
de = get_country_stats("Germany")
fr = get_country_stats("France")
print(f"\n========= 4 COUNTRIES =========")
print(f"Russia:   {ru['total']} shops")
print(f"Ukraine:  {ua['total']} shops")
print(f"Germany:  {de['total']} shops")
print(f"France:   {fr['total']} shops (+{total_added})")
print(f"CSV: {get_csv_path('France')}")
print(f"TOTAL: {ru['total']+ua['total']+de['total']+fr['total']}")
