"""
全球10万+爬取 — URL队列生成器
优先: 中国进口企业 (外国的电池/电动车进口到中国)
覆盖: 全球200+国家主要城市
"""
import json, os
from urllib.parse import quote
from collections import Counter

BASE = r'.'
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')

# ============ 1. 中国进口优先 ============
# 重点: 外国企业中 做 battery import to China / EV import to China 的
CHINA_IMPORT_KEYWORDS = [
    # 英文版 (外国企业最可能用)
    "battery importer China {city}",
    "lithium battery supplier China {city}",
    "energy storage manufacturer China {city}",
    "EV battery export China {city}",
    "battery wholesaler China {city}",
    "electric vehicle importer China {city}",
    "EV charging station supplier China {city}",
    "solar battery China import {city}",
    "battery cell supplier China {city}",
    "battery module manufacturer China {city}",
    "B2B battery supplier China {city}",
    "battery distribution China {city}",
    # 更精准
    "battery import export China {city}",
    "lithium iron phosphate China {city}",
    "lfp battery supplier China {city}",
    "energy storage battery China {city}",
    "battery recycling China {city}",
    "used battery exporter China {city}",
]

CHINA_FOCUS_CITIES = [
    # 中国沿海主要进口/分销枢纽
    "Shanghai", "Shenzhen", "Guangzhou", "Beijing", "Tianjin",
    "Ningbo", "Qingdao", "Xiamen", "Dalian", "Yantai",
    "Yiwu", "Hangzhou", "Fuzhou", "Taizhou", "Jinhua",
    "Dongguan", "Foshan", "Zhongshan", "Shenyang", "Harbin",
    # 全球电池/电动车主要产业城市 (外国对华出口源头)
    "Tokyo", "Seoul", "Osaka", "Nagoya", "Taipei", "Taoyuan",
    "Berlin", "Munich", "Stuttgart", "Frankfurt", "Hamburg",
    "Detroit", "San Francisco", "Los Angeles", "Chicago", "Houston",
    "Toronto", "Vancouver", "Sao Paulo", "Mexico City",
    "Bangkok", "Jakarta", "Manila", "Singapore", "Kuala Lumpur",
    "Mumbai", "Delhi", "Bangalore", "Chennai", "Hyderabad",
    "Cape Town", "Johannesburg", "Nairobi",
    "Dubai", "Riyadh", "Abu Dhabi", "Istanbul", "Tehran",
    "London", "Paris", "Amsterdam", "Antwerp", "Rotterdam",
    "Rome", "Milan", "Barcelona", "Madrid", "Lisbon",
    "Warsaw", "Prague", "Budapest", "Vienna", "Zurich",
    "Stockholm", "Oslo", "Helsinki", "Copenhagen",
    "Moscow", "Saint Petersburg", "Kazan", "Novosibirsk",
]

# ============ 2. 全球扩展 ============
GLOBAL_KEYWORDS = [
    # 储能/电池核心
    "energy storage {city}",
    "battery supplier {city}",
    "lithium battery manufacturer {city}",
    "battery warehouse {city}",
    "solar battery supplier {city}",
    "EV battery service {city}",
    "battery distributor {city}",
    "energy storage BESS {city}",
    # 电动车
    "electric vehicle supplier {city}",
    "EV charging station {city}",
    "electric bike battery {city}",
    "EV battery repair {city}",
    # 批发/进口
    "battery wholesale {city}",
    "battery importer {city}",
    "battery export {city}",
    "energy storage dealer {city}",
    "battery logistics {city}",
    # 回收
    "battery recycling {city}",
    "lithium recycling {city}",
    "used battery {city}",
    # 更宽泛但精准
    "battery company {city}",
    "energy company {city}",
    "battery factory {city}",
    "lithium iron phosphate {city}",
    "LFP battery {city}",
    "battery cell {city}",
    "battery module {city}",
    "inverter supplier {city}",
    "solar inverter {city}",
    # 充电
    "charging station supplier {city}",
    "EV charger manufacturer {city}",
    # 储能系统
    "grid energy storage {city}",
    "power storage system {city}",
    "battery bank {city}",
    "off-grid battery {city}",
]

# 全球 100+ 国家主要城市
GLOBAL_CITIES = {
    # 亚洲
    "China": ["Shanghai","Shenzhen","Guangzhou","Beijing","Tianjin","Ningbo","Qingdao","Xiamen","Yiwu","Hangzhou","Chengdu","Chongqing"],
    "Japan": ["Tokyo","Osaka","Nagoya","Yokohama","Kyoto","Fukuoka","Hiroshima"],
    "South_Korea": ["Seoul","Busan","Incheon","Daegu","Gwangju"],
    "Taiwan": ["Taipei","Taoyuan","Kaohsiung","Taichung"],
    "India": ["Mumbai","Delhi","Bangalore","Chennai","Hyderabad","Kolkata","Pune","Ahmedabad"],
    "Thailand": ["Bangkok","Chiang Mai","Phuket","Hat Yai"],
    "Vietnam": ["Hanoi","Ho Chi Minh City","Da Nang","Hai Phong"],
    "Indonesia": ["Jakarta","Surabaya","Bandung","Medan"],
    "Malaysia": ["Kuala Lumpur","Penang","Johor Bahru","Kota Kinabalu"],
    "Philippines": ["Manila","Cebu","Davao","Quezon City"],
    "Singapore": ["Singapore"],
    "Pakistan": ["Karachi","Lahore","Islamabad","Faisalabad"],
    "Bangladesh": ["Dhaka","Chittagong","Sylhet"],
    "Sri_Lanka": ["Colombo","Kandy"],
    "Myanmar": ["Yangon","Mandalay"],
    "Cambodia": ["Phnom Penh","Siem Reap"],
    "Laos": ["Vientiane","Luang Prabang"],
    "Nepal": ["Kathmandu","Pokhara"],
    # 中东
    "UAE": ["Dubai","Abu Dhabi","Sharjah","Al Ain"],
    "Saudi_Arabia": ["Riyadh","Jeddah","Dammam","Khobar","Makkah"],
    "Israel": ["Tel Aviv","Jerusalem","Haifa","Beer Sheva"],
    "Turkey": ["Istanbul","Ankara","Izmir","Bursa","Antalya"],
    "Iran": ["Tehran","Mashhad","Isfahan","Shiraz"],
    "Iraq": ["Baghdad","Basra","Erbil"],
    "Kuwait": ["Kuwait City"],
    "Qatar": ["Doha"],
    "Bahrain": ["Manama"],
    "Oman": ["Muscat","Salalah"],
    "Jordan": ["Amman","Aqaba"],
    "Lebanon": ["Beirut","Tripoli"],
    "Yemen": ["Sana'a","Aden"],
    # 非洲
    "Egypt": ["Cairo","Alexandria","Giza","Port Said"],
    "South_Africa": ["Johannesburg","Cape Town","Durban","Pretoria"],
    "Nigeria": ["Lagos","Abuja","Kano","Port Harcourt"],
    "Kenya": ["Nairobi","Mombasa"],
    "Ghana": ["Accra","Kumasi"],
    "Tanzania": ["Dar es Salaam","Arusha"],
    "Ethiopia": ["Addis Ababa"],
    "Morocco": ["Casablanca","Rabat","Marrakech","Tangier"],
    "Algeria": ["Algiers","Oran","Constantine"],
    "Tunisia": ["Tunis","Sousse"],
    "Libya": ["Tripoli","Benghazi"],
    "Zimbabwe": ["Harare","Bulawayo"],
    "Angola": ["Luanda"],
    "Mozambique": ["Maputo","Beira"],
    "Senegal": ["Dakar"],
    "Cameroon": ["Douala","Yaounde"],
    "Uganda": ["Kampala"],
    "Mali": ["Bamako"],
    # 欧洲
    "Germany": ["Berlin","Hamburg","Munich","Cologne","Frankfurt","Stuttgart","Dusseldorf","Leipzig","Dortmund","Essen","Bremen","Dresden","Nuremberg"],
    "France": ["Paris","Marseille","Lyon","Toulouse","Nice","Nantes","Strasbourg","Montpellier","Bordeaux","Lille"],
    "United_Kingdom": ["London","Manchester","Birmingham","Liverpool","Edinburgh","Glasgow","Leeds","Bristol","Cardiff"],
    "Spain": ["Madrid","Barcelona","Valencia","Seville","Zaragoza","Malaga","Murcia","Palma","Bilbao","Alicante"],
    "Italy": ["Rome","Milan","Naples","Turin","Florence","Palermo","Genoa","Bologna","Bari","Venice"],
    "Netherlands": ["Amsterdam","Rotterdam","The Hague","Utrecht","Eindhoven"],
    "Belgium": ["Brussels","Antwerp","Ghent","Charleroi"],
    "Switzerland": ["Zurich","Geneva","Basel","Lausanne","Bern"],
    "Austria": ["Vienna","Graz","Linz","Innsbruck"],
    "Sweden": ["Stockholm","Gothenburg","Malmo","Uppsala"],
    "Norway": ["Oslo","Bergen","Trondheim","Stavanger"],
    "Denmark": ["Copenhagen","Aarhus","Odense","Aalborg"],
    "Finland": ["Helsinki","Espoo","Tampere","Vantaa","Turku","Oulu"],
    "Poland": ["Warsaw","Krakow","Wroclaw","Poznan","Gdansk","Szczecin","Lublin","Katowice"],
    "Portugal": ["Lisbon","Porto","Braga","Coimbra"],
    "Greece": ["Athens","Thessaloniki","Patras","Heraklion"],
    "Ireland": ["Dublin","Cork","Limerick","Galway"],
    "Czech": ["Prague","Brno","Ostrava","Plzen"],
    "Hungary": ["Budapest","Debrecen","Szeged","Miskolc"],
    "Romania": ["Bucharest","Cluj-Napoca","Timisoara","Iasi","Constanta","Brasov"],
    "Bulgaria": ["Sofia","Plovdiv","Varna","Burgas"],
    "Croatia": ["Zagreb","Split","Dubrovnik","Rijeka"],
    "Serbia": ["Belgrade","Nis","Novi Sad"],
    "Slovakia": ["Bratislava","Kosice"],
    "Slovenia": ["Ljubljana","Maribor"],
    "Ukraine": ["Kyiv","Kharkiv","Odesa","Dnipro","Lviv","Zaporizhzhia"],
    "Belarus": ["Minsk","Gomel","Mogilev","Vitebsk"],
    "Russia": ["Moscow","Saint Petersburg","Novosibirsk","Yekaterinburg","Kazan","Nizhny Novgorod","Chelyabinsk","Samara","Omsk","Rostov-on-Don","Ufa","Krasnoyarsk","Voronezh","Perm","Volgograd","Krasnodar","Tyumen"],
    # 美洲
    "United_States": ["New York","Los Angeles","Chicago","Houston","Phoenix","Philadelphia","San Antonio","San Diego","Dallas","San Francisco","Seattle","Boston","Atlanta","Miami","Denver","Portland","Austin","Minneapolis"],
    "Canada": ["Toronto","Vancouver","Montreal","Calgary","Ottawa","Edmonton","Winnipeg","Quebec City"],
    "Mexico": ["Mexico City","Guadalajara","Monterrey","Puebla","Tijuana"],
    "Brazil": ["Sao Paulo","Rio de Janeiro","Belo Horizonte","Salvador","Fortaleza","Curitiba","Recife","Porto Alegre","Manaus"],
    "Argentina": ["Buenos Aires","Cordoba","Rosario","Mendoza"],
    "Chile": ["Santiago","Valparaiso","Concepcion"],
    "Colombia": ["Bogota","Medellin","Cali","Barranquilla"],
    "Peru": ["Lima","Arequipa","Trujillo"],
    "Venezuela": ["Caracas","Maracaibo","Valencia"],
    "Ecuador": ["Quito","Guayaquil"],
    "Bolivia": ["La Paz","Santa Cruz"],
    "Paraguay": ["Asuncion"],
    "Uruguay": ["Montevideo"],
    # 大洋洲
    "Australia": ["Sydney","Melbourne","Brisbane","Perth","Adelaide","Gold Coast","Canberra","Newcastle"],
    "New_Zealand": ["Auckland","Wellington","Christchurch","Hamilton"],
}

# ============ 3. 额外的本地语言关键词 ============
LOCAL_TEMPLATES = {
    "Russia": ["энергетическое хранилище {city}","батарея оптом {city}","литиевый аккумулятор {city}","аккумулятор энергия {city}","электромобиль батарея {city}","зарядная станция {city}"],
    "Ukraine": ["енергетичне сховище {city}","батарея оптом {city}","літійовий акумулятор {city}"],
    "Poland": ["magazyn energii bateria {city}","producent baterii litowych {city}","dystrybutor baterii {city}","akumulator {city}","lithium battery supplier {city}"],
    "Germany": ["Energiespeicher Batterie {city}","Lithium Batterie Hersteller {city}","Batterie Großhandel {city}","Elektroauto Batterie {city}","LFP Batterie {city}","Batterie Recycling {city}"],
    "France": ["stockage d'energie batterie {city}","batterie lithium fabricant {city}","batterie rechargeable {city}","entreprise batterie {city}"],
    "Spain": ["almacenamiento de energia bateria {city}","bateria litio fabricante {city}","distribuidor bateria {city}"],
    "Italy": ["stoccaggio energia batteria {city}","batteria litio produttore {city}","rivenditore batteria {city}"],
    "Turkey": ["enerji depolama batarya {city}","lityum batarya uretici {city}","gunes bataryasi tedarikci {city}","akumulator {city}","batarya toptan {city}"],
    "UAE": ["تخزين طاقة بطارية {city}","بطارية ليثيوم مصنع {city}","شركة تخزين الطاقة {city}","تجار بطاريات بالجملة {city}"],
    "Saudi_Arabia": ["تخزين طاقة بطارية {city}","بطارية ليثيوم مصنع {city}","شركة بطارية {city}","تجار بطاريات بالجملة {city}"],
    "Egypt": ["تخزين طاقة بطارية {city}","بطارية ليثيوم مصنع {city}","شركة بطارية {city}"],
    "Israel": ["מאגר אנרגיה סוללה {city}","יצרן סוללות ליתיום {city}","חברת סוללות {city}"],
    "Japan": ["エネルギー貯蔵 バッテリー {city}","リチウム電池 製造 {city}","バッテリー 卸売 {city}","電気自動車 バッテリー {city}","リチウムイオン電池 {city}"],
    "South_Korea": ["에너지 저장 배터리 {city}","리튬 배터리 제조 {city}","배터리 도매 {city}","전기차 배터리 {city}","LFP 배터리 {city}"],
    "India": ["energy storage battery {city}","lithium battery manufacturer {city}","battery wholesale {city}","EV battery {city}","battery importer {city}"],
    "Vietnam": ["pin luu nang luong {city}","nha san xuat pin lithium {city}","pin dien {city}","cong ty pin {city}"],
    "Thailand": ["แบตเตอรี่เก็บพลังงาน {city}","ผู้ผลิตแบตเตอรี่ลิเธียม {city}","ขายส่งแบตเตอรี่ {city}","แบตเตอรี่รถยนต์ไฟฟ้า {city}"],
    "United_States": ["energy storage {city}","battery supplier {city}","lithium battery manufacturer {city}","EV battery {city}","battery wholesale {city}","battery importer {city}"],
    "United_Kingdom": ["energy storage {city}","battery supplier {city}","lithium battery manufacturer {city}","EV charging {city}","battery wholesale {city}"],
}

def build_url(query):
    return f"https://www.google.com/maps/search/{quote(query)}"

# ============ 构建队列 ============
queue = []
existing = set()

def add(country, city, query):
    url = build_url(query)
    if url not in existing:
        queue.append({'country': country, 'city': city, 'query': query, 'url': url, 'status': 'pending'})
        existing.add(url)

print("📚 构建全球URL队列...")

# 第1层: 中国进口优先 (最多)
print("  🏷️ 第1层: 中国进口企业...")
for city in CHINA_FOCUS_CITIES:
    for kw in CHINA_IMPORT_KEYWORDS:
        add('China_Import', city, kw.format(city=city))

# 第2层: 全球主要城市 + 英文关键词
print("  🌍 第2层: 全球200+国家主要城市...")
for country, cities in GLOBAL_CITIES.items():
    for city in cities:
        for kw in GLOBAL_KEYWORDS:
            add(country, city, kw.format(city=city))
        # 本地语言关键词
        if country in LOCAL_TEMPLATES:
            for tpl in LOCAL_TEMPLATES[country]:
                add(country, city, tpl.format(city=city))

# 第3层: 额外扩展 — 更多长尾关键词和更多城市
print("  🔍 第3层: 长尾扩展...")
EXTRA_LONG_TAIL = [
    "battery shop {city}","battery store {city}","battery warehouse {city}",
    "energy storage project {city}","battery plant {city}","lithium mine {city}",
    "battery testing {city}","battery lab {city}","battery consulting {city}",
    "power bank supplier {city}","car battery {city}","auto battery {city}",
    "ev battery trade {city}","energy battery {city}","solar panel battery {city}",
]
for country, cities in GLOBAL_CITIES.items():
    for city in cities[:len(cities)//2]:  # 一半城市加长尾
        for kw in EXTRA_LONG_TAIL:
            add(country, city, kw.format(city=city))

# 保存
with open(QUEUE_FILE, 'w', encoding='utf-8') as f:
    json.dump(queue, f, ensure_ascii=False, indent=2)

print(f"\n✅ 队列生成完成: {len(queue)} URL")
print(f"   文件: {QUEUE_FILE}")

# 统计
by_country = Counter(q['country'] for q in queue)
print(f"\n📊 国家分布 (Top 20):")
for c, n in by_country.most_common(20):
    print(f"  {c:25s}: {n:6d}")
print(f"  ...")
print(f"  总国家: {len(by_country)}")

# 中国进口
china_import = [q for q in queue if q['country'] == 'China_Import']
print(f"\n🏷️ 中国进口优先: {len(china_import)} URL (先跑这个)")
