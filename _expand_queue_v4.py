# -*- coding: utf-8 -*-
"""队列扩展器 v4 — 国家级 + 州/省级搜索 (覆盖所有城市)
策略: 不指定城市, 让 Google Maps 搜整个国家/州/省
- 国家级: 127国 × 16核心词 = ~2032 URL
- 州/省级: 大国(美/印/巴/俄/澳/加/德/墨等) × 州数 × 16词 = ~15000 URL
- 每州搜索能覆盖该州所有城市(包括小城市), 不需要列城市
已存在的 URL 自动跳过; 已爬的由 _done_urls.log 跳过
"""
import json, os
from urllib.parse import quote
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')

# ============ 16个最高产出核心词 (国家级/州级通用) ============
KEYWORDS = [
    "lithium battery {loc}",
    "battery supplier {loc}",
    "solar battery {loc}",
    "energy storage {loc}",
    "e-bike shop {loc}",
    "electric scooter dealer {loc}",
    "battery wholesale {loc}",
    "solar panel supplier {loc}",
    "inverter battery {loc}",
    "EV battery {loc}",
    "lifepo4 battery {loc}",
    "battery distributor {loc}",
    "electric vehicle dealer {loc}",
    "solar energy company {loc}",
    "powerwall installer {loc}",
    "battery importer {loc}",
]

# ============ 国家级搜索 (127国, 用国家英文名) ============
COUNTRIES = [
    "United States", "Canada", "Mexico", "Brazil", "Argentina", "Chile", "Colombia",
    "Peru", "Venezuela", "Ecuador", "Bolivia", "Paraguay", "Uruguay", "Costa Rica",
    "Panama", "Guatemala", "Honduras", "Dominican Republic", "Cuba", "El Salvador",
    "United Kingdom", "Germany", "France", "Spain", "Italy", "Netherlands", "Belgium",
    "Switzerland", "Austria", "Sweden", "Norway", "Denmark", "Finland", "Poland",
    "Portugal", "Greece", "Ireland", "Czech Republic", "Hungary", "Romania", "Bulgaria",
    "Croatia", "Serbia", "Slovakia", "Slovenia", "Ukraine", "Belarus", "Russia",
    "Lithuania", "Latvia", "Estonia", "Bosnia", "Albania", "Moldova", "Montenegro",
    "North Macedonia", "Iceland", "Luxembourg", "Malta", "Cyprus",
    "United Arab Emirates", "Saudi Arabia", "Turkey", "Iran", "Iraq", "Israel",
    "Jordan", "Lebanon", "Kuwait", "Qatar", "Bahrain", "Oman", "Yemen", "Afghanistan",
    "Japan", "South Korea", "China", "India", "Pakistan", "Bangladesh", "Indonesia",
    "Thailand", "Vietnam", "Malaysia", "Philippines", "Myanmar", "Cambodia", "Laos",
    "Nepal", "Sri Lanka", "Singapore", "Hong Kong", "Taiwan", "Mongolia",
    "Australia", "New Zealand", "Fiji",
    "Egypt", "South Africa", "Nigeria", "Kenya", "Ghana", "Tanzania", "Ethiopia",
    "Morocco", "Algeria", "Tunisia", "Libya", "Zimbabwe", "Angola", "Mozambique",
    "Senegal", "Cameroon", "Uganda", "Mali", "Ivory Coast", "Burkina Faso", "Niger",
    "Rwanda", "Madagascar", "Zambia", "Malawi", "Botswana", "Mauritius", "Namibia",
    "Benin", "Togo", "Guinea", "Sierra Leone", "Liberia", "Chad", "Sudan",
    "South Sudan", "Somalia", "Djibouti", "Eritrea", "Gabon", "Congo",
    "Democratic Republic of Congo", "Central African Republic", "Equatorial Guinea",
    "Cape Verde", "Reunion",
]

# ============ 大国州/省列表 (州级搜索覆盖所有城市) ============
STATES = {
    "United States": ["California","Texas","Florida","New York","Pennsylvania","Illinois",
        "Ohio","Georgia","North Carolina","Michigan","New Jersey","Virginia","Washington",
        "Arizona","Massachusetts","Tennessee","Indiana","Missouri","Maryland","Wisconsin",
        "Colorado","Minnesota","Oregon","Kentucky","Oklahoma","Louisiana","Connecticut",
        "South Carolina","Alabama","Iowa","Utah","Nevada","Arkansas","Mississippi",
        "Kansas","New Mexico","Nebraska","Idaho","Hawaii","New Hampshire","Maine",
        "Montana","Rhode Island","Delaware","South Dakota","North Dakota","Alaska",
        "Vermont","West Virginia","Wyoming","District of Columbia"],
    "India": ["Maharashtra","Tamil Nadu","Karnataka","Uttar Pradesh","West Bengal",
        "Gujarat","Telangana","Rajasthan","Kerala","Delhi","Punjab","Haryana",
        "Madhya Pradesh","Andhra Pradesh","Bihar","Odisha","Assam","Jharkhand",
        "Uttarakhand","Chhattisgarh","Jammu and Kashmir","Himachal Pradesh","Goa",
        "Tripura","Manipur","Meghalaya","Nagaland","Arunachal Pradesh"],
    "Brazil": ["Sao Paulo","Rio de Janeiro","Minas Gerais","Bahia","Parana","Rio Grande do Sul",
        "Pernambuco","Ceara","Pará","Santa Catarina","Maranhao","Goias","Paraiba",
        "Espírito Santo","Rio Grande do Norte","Alagoas","Mato Grosso","Mato Grosso do Sul",
        "Piaui","Sergipe","Amazonas","Tocantins","Rondonia","Acre","Amapa","Roraima"],
    "Russia": ["Moscow Oblast","Saint Petersburg","Moscow","Krasnodar Krai","Sverdlovsk Oblast",
        "Novosibirsk Oblast","Tatarstan","Nizhny Novgorod Oblast","Samara Oblast",
        "Rostov Oblast","Chelyabinsk Oblast","Bashkortostan","Tver Oblast","Voronezh Oblast",
        "Volgograd Oblast","Saratov Oblast","Kemerovo Oblast","Perm Krai","Omsk Oblast",
        "Orenburg Oblast","Krasnoyarsk Krai","Yaroslavl Oblast","Udmurtia","Tula Oblast",
        "Kaliningrad Oblast","Tyumen Oblast","Altai Krai","Irkutsk Oblast","Khabarovsk Krai",
        "Vladimir Oblast","Belgorod Oblast","Vologda Oblast","Tambov Oblast","Smolensk Oblast",
        "Kursk Oblast","Penza Oblast","Ulyanovsk Oblast","Oryol Oblast","Kirov Oblast"],
    "Australia": ["New South Wales","Victoria","Queensland","Western Australia","South Australia",
        "Tasmania","Australian Capital Territory","Northern Territory"],
    "Canada": ["Ontario","Quebec","British Columbia","Alberta","Manitoba","Saskatchewan",
        "Nova Scotia","New Brunswick","Newfoundland and Labrador","Prince Edward Island",
        "Northwest Territories","Yukon","Nunavut"],
    "Germany": ["Bavaria","North Rhine-Westphalia","Baden-Wurttemberg","Lower Saxony","Hesse",
        "Rhineland-Palatinate","Saxony","Saxony-Anhalt","Schleswig-Holstein",
        "Brandenburg","Mecklenburg-Vorpommern","Thuringia","Saarland","Berlin","Hamburg","Bremen"],
    "Mexico": ["Jalisco","Mexico State","Nuevo Leon","Puebla","Veracruz","Guerrero",
        "Michoacan","Tamaulipas","Sonora","Baja California","Chihuahua","Coahuila",
        "Sinaloa","Hidalgo","Queretaro","Oaxaca","San Luis Potosi","Durango","Zacatecas",
        "Quintana Roo","Chiapas","Aguascalientes","Tlaxcala","Nayarit","Colima","Campeche",
        "Baja California Sur","Yucatan","Morelos"],
    "Indonesia": ["Jakarta","West Java","East Java","Central Java","Banten","Bali",
        "West Sumatra","North Sumatra","Riau","South Sumatra","Lampung","West Kalimantan",
        "South Kalimantan","South Sulawesi","Papua","East Kalimantan","DI Yogyakarta",
        "West Nusa Tenggara","Bengkulu","Jambi","Maluku","Aceh","Central Kalimantan",
        "Central Sulawesi","North Sulawesi","Southeast Sulawesi","Gorontalo",
        "North Maluku","Bangka Belitung","Riau Islands","West Papua","West Sulawesi"],
    "Pakistan": ["Punjab","Sindh","Khyber Pakhtunkhwa","Balochistan","Islamabad Capital Territory",
        "Gilgit-Baltistan","Azad Kashmir"],
    "Turkey": ["Istanbul","Ankara","Izmir","Bursa","Antalya","Adana","Konya","Gaziantep",
        "Mersin","Diyarbakir","Kayseri","Eskisehir","Sanliurfa","Samsun","Denizli",
        "Kahramanmaras","Malatya","Trabzon","Manisa","Balikesir","Aydin","Sakarya",
        "Tekirdag","Hatay","Afyonkarahisar","Kutahya","Isparta","Corum","Osmaniye",
        "Tokat","Usak","Kirsehir","Nigde","Kirikkale","Aksaray","Yozgat","Karaman",
        "Amasya","Sinop","Sivas","Bartin","Karabuk","Canakkale","Edirne","Kilis",
        "Mardin","Batman","Siirt","Sirnak","Hakkari","Mus","Tunceli","Bayburt",
        "Gumushane","Rize","Artvin","Ardahan","Kars","Agri","Igdir","Erzurum",
        "Erzincan","Tunceli","Bingol","Elazig","Adiyaman","Bitlis","Van","Hakkari"],
    "Spain": ["Andalusia","Catalonia","Madrid","Valencia","Galicia","Castile and Leon",
        "Basque Country","Canary Islands","Castile-La Mancha","Aragon","Murcia",
        "Asturias","Navarre","Cantabria","Extremadura","La Rioja","Balearic Islands",
        "Ceuta","Melilla"],
    "France": ["Ile-de-France","Auvergne-Rhone-Alpes","Hauts-de-France","Provence-Alpes-Cote d'Azur",
        "Occitanie","Nouvelle-Aquitaine","Grand Est","Pays de la Loire","Normandy",
        "Bretagne","Bourgogne-Franche-Comte","Centre-Val de Loire","Corsica",
        "Overseas territories"],
    "Italy": ["Lombardy","Lazio","Campania","Sicily","Veneto","Emilia-Romagna","Piedmont",
        "Puglia","Tuscany","Calabria","Sardinia","Liguria","Marche","Abruzzo",
        "Umbria","Friuli-Venezia Giulia","Trentino-Alto Adige","Basilicata","Molise",
        "Aosta Valley"],
    "Colombia": ["Cundinamarca","Antioquia","Valle del Cauca","Atlantico","Santander",
        "Bolivar","Boyaca","Magdalena","Norte de Santander","Cordoba","Tolima",
        "Caldas","Risaralda","Quindio","Narino","Cesar","Huila","Meta","Cauca",
        "La Guajira","Sucre","Casanare","Choco","Putumayo","Amazonas"],
    "Argentina": ["Buenos Aires","Cordoba","Santa Fe","Mendoza","Tucuman","Entre Rios",
        "Salta","Misiones","Chaco","Corrientes","Neuquen","Rio Negro","Formosa",
        "San Juan","San Luis","La Pampa","Catamarca","Santiago del Estero","Jujuy",
        "Chubut","Tierra del Fuego","La Rioja","Santa Cruz"],
    "South Africa": ["Gauteng","Western Cape","KwaZulu-Natal","Eastern Cape","Free State",
        "Mpumalanga","Limpopo","North West","Northern Cape"],
    "Saudi Arabia": ["Riyadh Province","Makkah Province","Eastern Province","Asir Province",
        "Madinah Province","Tabuk Province","Hail Province","Northern Borders Province",
        "Jazan Province","Najran Province","Al Bahah Province","Al Qassim Province",
        "Al Jouf Province"],
    "Egypt": ["Cairo Governorate","Giza Governorate","Alexandria Governorate","Dakahlia Governorate",
        "Red Sea Governorate","Beheira Governorate","Faiyum Governorate","Gharbia Governorate",
        "Ismailia Governorate","Monufia Governorate","Asyut Governorate","Sohag Governorate",
        "Aswan Governorate","Luxor Governorate","Port Said Governorate","Suez Governorate",
        "Damietta Governorate","Sharqia Governorate","Qalyubia Governorate","Minya Governorate",
        "Beni Suef Governorate","Qena Governorate","Matrouh Governorate","New Valley Governorate",
        "North Sinai Governorate","South Sinai Governorate"],
    "Nigeria": ["Lagos State","Kano State","Rivers State","Kaduna State","Oyo State","Enugu State",
        "Delta State","Anambra State","Edo State","Ogun State","Cross River State",
        "Benue State","Plateau State","Ondo State","Imo State","Abia State","Bauchi State",
        "Borno State","Sokoto State","Katsina State","Akwa Ibom State","Niger State",
        "Zamfara State","Kebbi State","Jigawa State","Kogi State","Osun State",
        "Nasarawa State","Kwara State","Taraba State","Gombe State","Yobe State",
        "Adamawa State","Ebonyi State","Bayelsa State","Ekiti State","FCT Abuja"],
    "Philippines": ["Metro Manila","Cebu","Davao","Rizal","Cavite","Laguna","Bulacan",
        "Pampanga","Batangas","Iloilo","Negros Occidental","Pangasinan","Ilocos Sur",
        "Ilocos Norte","Tarlac","Zambales","Bataan","Aurora","Quezon Province",
        "Camarines Sur","Camarines Norte","Albay","Sorsogon","Masbate","Catanduanes",
        "Isabela","Cagayan","Nueva Vizcaya","Quirino","Benguet","Mountain Province",
        "Ifugao","Abra","Kalinga","Apayao","Bohol","Negros Oriental","Siquijor",
        "Leyte","Southern Leyte","Biliran","Samar","Eastern Samar","Northern Samar",
        "Capiz","Aklan","Antique","Guimaras","Misamis Oriental","Misamis Occidental",
        "Bukidnon","Camiguin","Lanao del Norte","Lanao del Sur","Surigao del Norte",
        "Surigao del Sur","Dinagat Islands","Agusan del Norte","Agusan del Sur",
        "North Cotabato","South Cotabato","Sultan Kudarat","Sarangani","Maguindanao",
        "Zamboanga del Norte","Zamboanga del Sur","Zamboanga Sibugay"," Basilan",
        "Sulu","Tawi-Tawi","Davao del Sur","Davao del Norte","Davao Oriental",
        "Davao Occidental","Compostela Valley","South Cotabato","Cotabato"],
    "Vietnam": ["Ho Chi Minh City","Hanoi","Da Nang","Hai Phong","Can Tho","An Giang",
        "Ba Ria-Vung Tau","Bac Giang","Bac Kan","Bac Lieu","Bac Ninh","Ben Tre",
        "Binh Dinh","Binh Duong","Binh Phuoc","Binh Thuan","Ca Mau","Cao Bang",
        "Dak Lak","Dak Nong","Dien Bien","Dong Nai","Dong Thap","Gia Lai","Ha Giang",
        "Ha Nam","Ha Tinh","Hai Duong","Hau Giang","Hoa Binh","Hung Yen","Khanh Hoa",
        "Kien Giang","Kon Tum","Lai Chau","Lam Dong","Lang Son","Lao Cai","Long An",
        "Nam Dinh","Nghe An","Ninh Binh","Ninh Thuan","Phu Tho","Phu Yen","Quang Binh",
        "Quang Nam","Quang Ngai","Quang Ninh","Quang Tri","Soc Trang","Son La",
        "Tay Ninh","Thai Binh","Thai Nguyen","Thanh Hoa","Thua Thien Hue","Tien Giang",
        "Tra Vinh","Tuyen Quang","Vinh Long","Vinh Phuc","Yen Bai"],
    "Thailand": ["Bangkok","Chiang Mai","Chonburi","Nonthaburi","Pathum Thani","Nakhon Ratchasima",
        "Khon Kaen","Phuket","Chiang Rai","Ubon Ratchathani","Songkhla","Nakhon Si Thammarat",
        "Udon Thani","Surat Thani","Rayong","Saraburi","Phitsanulok","Kanchanaburi",
        "Lampang","Ratchaburi","Nan","Phra Nakhon Si Ayutthaya","Trang","Chumphon",
        "Nakhon Pathom","Phetchaburi","Prachuap Khiri Khan","Ranong","Satun","Trat",
        "Lopburi","Sing Buri","Lai","Phichit","Phitsanulok","Sukhothai","Tak","Uttaradit",
        "Kalasin","Khon Kaen","Maha Sarakham","Nong Khai","Nong Bua Lamphu","Sakon Nakhon",
        "Yasothon","Amnat Charoen","Bueng Kan","Loei","Mukdahan","Nakhon Phanom",
        "Udon Thani","Narathiwat","Pattani","Yala","Nakhon Si Thammarat","Phatthalung",
        "Surat Thani","Ratchaburi","Krabi","Phang Nga","Phuket","Ranong","Satun",
        "Trang","Chumphon","Surat Thani","Nakhon Si Thammarat","Phatthalung","Songkhla",
        "Pattani","Yala","Narathiwat"],
    "Iran": ["Tehran Province","Isfahan Province","Fars Province","Khorasan Razavi Province",
        "East Azerbaijan Province","West Azerbaijan Province","Khuzestan Province",
        "Mazandaran Province","Kerman Province","Sistan and Baluchestan Province",
        "Alborz Province","Qom Province","Gilan Province","Markazi Province",
        "Hormozgan Province","Kurdistan Province","Kermanshah Province","Golestan Province",
        "Hamedan Province","Qazvin Province","Lorestan Province","Zanjan Province",
        "Ardabil Province","Bushehr Province","Chaharmahal and Bakhtiari Province",
        "Ilam Province","Kohgiluyeh and Boyer-Ahmad Province","North Khorasan Province",
        "Semnan Province","South Khorasan Province","Yazd Province"],
}

def main():
    try:
        with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
            queue = json.load(f)
    except Exception:
        queue = []
    existing = {q['url'] for q in queue}
    n0 = len(queue)
    added = 0

    # 1. 国家级搜索
    for country in COUNTRIES:
        for tpl in KEYWORDS:
            q = tpl.format(loc=country)
            url = f"https://www.google.com/maps/search/{quote(q)}"
            if url in existing: continue
            existing.add(url)
            queue.append({'country': country.replace(' ', '_'), 'city': '',
                          'query': q, 'url': url, 'status': 'pending', 'level': 'country'})
            added += 1

    # 2. 州/省级搜索 (大国, 每州16词)
    for country, states in STATES.items():
        for state in states:
            for tpl in KEYWORDS:
                q = tpl.format(loc=f"{state} {country}")
                url = f"https://www.google.com/maps/search/{quote(q)}"
                if url in existing: continue
                existing.add(url)
                queue.append({'country': country.replace(' ', '_'), 'city': state,
                              'query': q, 'url': url, 'status': 'pending', 'level': 'state'})
                added += 1

    # 保存
    tmp = QUEUE_FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(queue, f, ensure_ascii=False)
    os.replace(tmp, QUEUE_FILE)

    print(f"v4 扩展完成:")
    print(f"  原队列: {n0:,} -> 新队列: {len(queue):,} (新增 {added:,} URL)")
    # 统计
    levels = Counter(q.get('level', 'city') for q in queue)
    print(f"  搜索层级: {dict(levels)}")
    print(f"  国家级搜索: {levels.get('country', 0):,} URL (覆盖 {len(COUNTRIES)} 国)")
    print(f"  州/省级搜索: {levels.get('state', 0):,} URL (覆盖 {len(STATES)} 大国)")
    print(f"  城市级搜索: {levels.get('city', 0):,} URL (已有)")
    print(f"  总国家: {len(set(q['country'] for q in queue))}")

if __name__ == '__main__':
    main()
