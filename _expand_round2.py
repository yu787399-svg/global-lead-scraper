"""扩展全球URL队列 — 第二轮冲10万+"""
import json, os
from urllib.parse import quote

BASE = r'.'
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')

def load_queue():
    if os.path.exists(QUEUE_FILE):
        try:
            with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            # JSON损坏 — 用临时文件或重建
            print("⚠️ 原队列损坏, 重建...")
    return []

queue = load_queue()
print(f"📥 原队列: {len(queue)} URL")

# 修复损坏/重置failed
for q in queue:
    if q.get('status') == 'failed':
        q['status'] = 'pending'

existing_urls = {q['url'] for q in queue}

def build_url(query):
    return f"https://www.google.com/maps/search/{quote(query)}"

def add(country, city, query):
    url = build_url(query)
    if url not in existing_urls:
        queue.append({'country': country, 'city': city, 'query': query, 'url': url, 'status': 'pending'})
        existing_urls.add(url)

# ============ 第2轮: 更多长尾关键词 + 更多城市 ============
EXTRA_KEYWORDS = [
    # 更具体的企业类型
    "battery trader {city}","battery broker {city}","battery importer {city}","battery exporter {city}",
    "battery agent {city}","battery distributor {city}","battery wholesaler {city}",
    # 储能系统集成
    "energy storage integrator {city}","battery system integrator {city}","ess integrator {city}",
    "solar installer {city}","solar contractor {city}","solar energy company {city}",
    "pv installer {city}","pv contractor {city}","photovoltaic company {city}",
    # EV相关
    "ev dealership {city}","ev importer {city}","ev exporter {city}","electric car dealer {city}",
    "ev battery specialist {city}","ev battery trader {city}","ev parts supplier {city}",
    # 电池制造
    "lithium battery plant {city}","battery manufacturing plant {city}","battery production {city}",
    "lithium ion battery {city}","lithium polymer battery {city}","solid state battery {city}",
    "battery research {city}","battery development {city}","battery lab {city}",
    # 充电基础设施
    "ev charging network {city}","charging infrastructure {city}","ev charging solution {city}",
    "ev charging operator {city}","electric vehicle supply equipment {city}",
    # 储能应用
    "commercial energy storage {city}","industrial energy storage {city}","utility scale storage {city}",
    "residential energy storage {city}","backup battery {city}","uninterruptible power supply {city}",
    "ups battery {city}","telecom battery {city}","data center battery {city}",
    # 电池回收/循环
    "battery recycling plant {city}","lithium recycling {city}","battery collection {city}",
    "used battery buyer {city}","old battery disposal {city}","battery refurbishment {city}",
    # 中国进口专用
    "battery supplier from china {city}","lithium battery china {city}","import battery china {city}",
    "china battery manufacturer {city}","chinese battery supplier {city}",
    "chinese ev supplier {city}","ev from china {city}","electric vehicle from china {city}",
    # 更多长尾
    "energy storage solution {city}","energy storage technology {city}","energy storage equipment {city}",
    "battery energy storage {city}","bess supplier {city}","bess manufacturer {city}",
    "battery management system {city}","bms supplier {city}","bms manufacturer {city}",
    "power conversion system {city}","pcs supplier {city}","pcs manufacturer {city}",
    # 电动车类型
    "electric bike supplier {city}","ebike battery {city}","electric scooter battery {city}",
    "electric forklift battery {city}","electric golf cart battery {city}",
    # 供应链
    "battery supply chain {city}","lithium supply {city}","cobalt supply {city}",
    "nickel supply {city}","graphene battery {city}","sodium ion battery {city}",
]

# 全球更多城市 (第二轮扩展)
MORE_CITIES = {
    "China": ["Suzhou","Nanjing","Wuhan","Chengdu","Chongqing","Xi'an","Changsha","Qingdao","Dalian","Kunming","Shenyang","Harbin","Xiamen","Fuzhou","Jinan","Zhengzhou","Hefei","Nanchang","Guiyang","Kunming"],
    "China_Import": ["Shanghai","Shenzhen","Guangzhou","Beijing","Ningbo","Qingdao","Xiamen","Yiwu","Hong Kong","Shenzhen","Suzhou","Dongguan","Foshan","Zhongshan"],
    "United_States": ["Seattle","Portland","Phoenix","Atlanta","Denver","Detroit","Boston","Washington DC","Philadelphia","Chicago","Houston","Dallas","Austin","Tampa","Charlotte","Raleigh","Nashville","Memphis","Minneapolis","St Louis","Kansas City","Cleveland","Pittsburgh","Cincinnati","Indianapolis","Milwaukee","Columbus","Orlando","Miami","New Orleans","Louisville","Baltimore","Richmond","Jacksonville"],
    "Russia": ["Moscow","Saint Petersburg","Novosibirsk","Yekaterinburg","Kazan","Nizhny Novgorod","Chelyabinsk","Samara","Omsk","Rostov-on-Don","Ufa","Krasnoyarsk","Voronezh","Perm","Volgograd","Krasnodar","Saratov","Tyumen","Tolyatti","Izhevsk","Barnaul","Ulyanovsk","Irkutsk","Khabarovsk","Khabarovsk","Vladivostok"],
    "Germany": ["Berlin","Hamburg","Munich","Cologne","Frankfurt","Stuttgart","Dusseldorf","Leipzig","Dortmund","Essen","Bremen","Dresden","Nuremberg","Hanover","Bonn","Mannheim","Karlsruhe","Augsburg","Wiesbaden","Mainz","Essen","Duisburg","Bochum","Wuppertal","Bielefeld","Bonn"],
    "Japan": ["Tokyo","Osaka","Nagoya","Yokohama","Kyoto","Fukuoka","Hiroshima","Sendai","Kobe","Kawasaki","Sapporo","Kitakyushu","Nara","Nagasaki","Chiba","Saitama"],
    "South_Korea": ["Seoul","Busan","Incheon","Daegu","Gwangju","Daejeon","Ulsan","Seongnam","Hwaseong","Suwon"],
    "India": ["Mumbai","Delhi","Bangalore","Chennai","Hyderabad","Kolkata","Pune","Ahmedabad","Jaipur","Lucknow","Kochi","Visakhapatnam","Patna","Indore","Surat","Thiruvananthapuram"],
    "United_Kingdom": ["London","Manchester","Birmingham","Liverpool","Edinburgh","Glasgow","Leeds","Bristol","Cardiff","Belfast","Sheffield","Nottingham","Southampton","Plymouth","Birmingham","Leicester","Sunderland","Newcastle","Stoke","Coventry","Brighton","Wolverhampton","Bolton","Bournemouth"],
    "France": ["Paris","Marseille","Lyon","Toulouse","Nice","Nantes","Strasbourg","Montpellier","Bordeaux","Lille","Rennes","Reims","Saint-Etienne","Toulon","Le Havre","Grenoble","Dijon","Aix-en-Provence","Clermont-Ferrand","Angers"],
    "Italy": ["Rome","Milan","Naples","Turin","Florence","Palermo","Genoa","Bologna","Bari","Venice","Cagliari","Verona","Catania","Padua","Trieste","Brescia","Parma","Perugia","Ancona"],
    "Spain": ["Madrid","Barcelona","Valencia","Seville","Zaragoza","Malaga","Murcia","Palma","Bilbao","Alicante","Las Palmas","Vigo","Granada","Córdoba","Valladolid","Palma de Mallorca","Gijón","Salamanca"],
    "Brazil": ["Sao Paulo","Rio de Janeiro","Belo Horizonte","Salvador","Fortaleza","Curitiba","Recife","Porto Alegre","Manaus","Brasilia","Goiânia","Florianópolis","Vitória","João Pessoa","Aracaju","Maceió","Palmas"],
    "Canada": ["Toronto","Vancouver","Montreal","Calgary","Ottawa","Edmonton","Winnipeg","Quebec City","Hamilton","Kitchener","London","Victoria","Saskatoon","Halifax","Winnipeg"],
    "Australia": ["Sydney","Melbourne","Brisbane","Perth","Adelaide","Gold Coast","Canberra","Newcastle","Wollongong","Geelong","Townsville","Cairns"],
    "Mexico": ["Mexico City","Guadalajara","Monterrey","Puebla","Tijuana","León","Juárez","Cancún","Mérida","Querétaro","San Luis Potosí"],
    "Poland": ["Warsaw","Krakow","Wroclaw","Poznan","Gdansk","Szczecin","Bydgoszcz","Lublin","Katowice","Bialystok","Torun","Zielona Góra","Rzeszów","Opole","Kielce","Radom"],
    "Netherlands": ["Amsterdam","Rotterdam","The Hague","Utrecht","Eindhoven","Groningen","Tilburg","Almere","Breda","Nijmegen","Arnhem","Haarlem","Enschede","Apeldoorn"],
    "Belgium": ["Brussels","Antwerp","Ghent","Charleroi","Liège","Bruges","Namur","Leuven","Mons","Ostend"],
    "Switzerland": ["Zurich","Geneva","Basel","Lausanne","Bern","Winterthur","Lucerne","St Gallen","Lugano","Biel"],
    "Austria": ["Vienna","Graz","Linz","Innsbruck","Salzburg","Villach","Wels","Sankt Pölten","Dornbirn"],
    "Sweden": ["Stockholm","Gothenburg","Malmo","Uppsala","Linköping","Örebro","Helsingborg","Jönköping","Umeå","Lund"],
    "Norway": ["Oslo","Bergen","Trondheim","Stavanger","Drammen","Fredrikstad","Kristiansand","Tromsø"],
    "Denmark": ["Copenhagen","Aarhus","Odense","Aalborg","Esbjerg","Randers","Kolding","Horsens","Vejle","Roskilde"],
    "Finland": ["Helsinki","Espoo","Tampere","Vantaa","Turku","Oulu","Jyväskylä","Lahti","Kuopio","Rovaniemi"],
    "Ukraine": ["Kyiv","Kharkiv","Odesa","Dnipro","Zaporizhzhia","Lviv","Kryvyi Rih","Mykolaiv","Mariupol","Kherson","Chernivtsi","Ivano-Frankivsk","Uzhhorod","Sumy","Chernihiv","Poltava","Khmelnytskyi","Ternopil"],
    "Belarus": ["Minsk","Gomel","Mogilev","Vitebsk","Hrodna","Brest","Orsha","Pinsk","Mazyr","Bobruisk","Baranovichi","Barysaw"],
    "Kazakhstan": ["Almaty","Astana","Shymkent","Karaganda","Aktobe","Taraz","Pavlodar","Oskemen","Aktau","Kyzylorda","Semey","Kostanay"],
    "Turkey": ["Istanbul","Ankara","Izmir","Bursa","Antalya","Konya","Adana","Gaziantep","Diyarbakir","Kayseri","Mersin","Eskişehir","Samsun","Denizli","Trabzon","Kütahya","Afyon","Isparta","Aydın","Muğla"],
    "UAE": ["Dubai","Abu Dhabi","Sharjah","Ajman","Ras Al Khaimah","Fujairah","Umm Al Quwain","Al Ain"],
    "Saudi_Arabia": ["Riyadh","Jeddah","Dammam","Khobar","Taif","Tabuk","Abha","Jizan","Najran","Buraidah","Unaizah","Qatif","Dhahran","Al-Kharj","Majmaah"],
    "Egypt": ["Cairo","Alexandria","Giza","Port Said","Suez","Hurghada","Luxor","Aswan","Mansoura","Tanta","Zagazig","Ismailia","Beni Suef","Fayoum","Minya","Sohag","Qena"],
    "Israel": ["Tel Aviv","Jerusalem","Haifa","Rishon LeZion","Petah Tikva","Beer Sheva","Ashdod","Netanya","Bnei Brak","Holon","Ramat Gan","Bat Yam","Herzliya","Kfar Saba"],
    "Iran": ["Tehran","Mashhad","Isfahan","Shiraz","Tabriz","Karaj","Qom","Ahvaz","Kermanshah","Urmia","Zahedan","Kerman","Hamadan","Yazd"],
    "Romania": ["Bucharest","Cluj-Napoca","Timisoara","Iasi","Constanta","Brasov","Galati","Craiova","Ploiesti","Oradea","Braila","Arad","Pitesti","Sibiu","Tg. Mures","Baia Mare"],
    "Czech": ["Prague","Brno","Ostrava","Plzen","Liberec","Olomouc","České Budějovice","Hradec Králové","Pardubice","Zlín","Kladno","Most","Opava","Jihlava"],
    "Hungary": ["Budapest","Debrecen","Szeged","Miskolc","Pécs","Győr","Nyíregyháza","Kecskemét","Székesfehérvár","Szombathely","Érd","Sopron","Veszprém","Békéscsaba"],
    "Greece": ["Athens","Thessaloniki","Patras","Heraklion","Larissa","Volos","Rhodes","Ioannina","Chania","Kavala","Thebes","Kalamata","Agrinio","Tripoli"],
    "Portugal": ["Lisbon","Porto","Braga","Coimbra","Faro","Aveiro","Viseu","Évora","Guimarães","Setúbal","Funchal","Ponta Delgada","Castelo Branco"],
    "Ireland": ["Dublin","Cork","Limerick","Galway","Waterford","Drogheda","Dundalk","Swords","Bray","Kilkenny"],
    "New_Zealand": ["Auckland","Wellington","Christchurch","Hamilton","Tauranga","Dunedin","Palmerston North","Napier","Rotorua","Queenstown"],
    "South_Africa": ["Johannesburg","Cape Town","Durban","Pretoria","Port Elizabeth","Bloemfontein","East London","Polokwane","Nelspruit","Kimberley","Pietermaritzburg"],
    "Nigeria": ["Lagos","Abuja","Kano","Port Harcourt","Ibadan","Benin City","Kaduna","Enugu","Zaria","Jos","Sokoto","Uyo"],
    "Kenya": ["Nairobi","Mombasa","Kisumu","Nakuru","Eldoret","Thika","Malindi","Kisii","Kitale","Garissa"],
    "Morocco": ["Casablanca","Rabat","Marrakech","Tangier","Agadir","Fes","Meknes","Oujda","Tetouan","Essaouira"],
    "Algeria": ["Algiers","Oran","Constantine","Blida","Annaba","Batna","Djelfa","Sétif","Biskra","Tlemcen"],
    "Brazil": ["Sao Paulo","Rio de Janeiro","Belo Horizonte","Salvador","Fortaleza","Curitiba","Recife","Porto Alegre","Manaus","Brasilia","Goiânia","Florianópolis","Vitória","João Pessoa","Aracaju","Maceió","Palmas"],
    "Argentina": ["Buenos Aires","Cordoba","Rosario","Mendoza","La Plata","Mar del Plata","Salta","Tucumán","Santa Fe","San Juan","Resistencia","Corrientes"],
    "Chile": ["Santiago","Valparaiso","Concepcion","La Serena","Antofagasta","Temuco","Rancagua","Puerto Montt","Arica","Iquique"],
    "Colombia": ["Bogota","Medellin","Cali","Barranquilla","Cartagena","Cúcuta","Bucaramanga","Pereira","Santa Marta","Ibagué","Villavicencio"],
    "Peru": ["Lima","Arequipa","Trujillo","Chiclayo","Iquitos","Cusco","Piura","Pucallpa","Huancayo","Tacna"],
    "Vietnam": ["Hanoi","Ho Chi Minh City","Da Nang","Hai Phong","Can Tho","Nha Trang","Hue","Danang","Bien Hoa","Vung Tau","Ba Ria","Long Xuyen"],
    "Thailand": ["Bangkok","Chiang Mai","Phuket","Hat Yai","Chonburi","Nonthaburi","Songkhla","Udon Thani","Nakhon Ratchasima","Rayong","Sri Racha","Pattaya"],
    "Indonesia": ["Jakarta","Surabaya","Bandung","Medan","Semarang","Makassar","Palembang","Denpasar","Balikpapan","Pontianak","Banjarmasin","Manado"],
    "Malaysia": ["Kuala Lumpur","Penang","Johor Bahru","Kota Kinabalu","Kuching","Ipoh","Shah Alam","Petaling Jaya","Malacca","Terengganu","Kedah"],
    "Philippines": ["Manila","Cebu","Davao","Quezon City","Zamboanga","Taguig","Antipolo","Cagayan de Oro","Baguio","Iloilo","Bacolod","Marikina"],
    "Pakistan": ["Karachi","Lahore","Islamabad","Faisalabad","Multan","Peshawar","Quetta","Sialkot","Gujranwala","Rawalpindi","Abbottabad"],
    "Bangladesh": ["Dhaka","Chittagong","Sylhet","Khulna","Rajshahi","Mymensingh","Barisal","Comilla","Narayanganj"],
    "Sri_Lanka": ["Colombo","Kandy","Negombo","Galle","Jaffna","Trincomalee","Kurunegala","Anuradhapura"],
}

print(f"\n🔍 第2轮扩展: {len(EXTRA_KEYWORDS)} 关键词 × 更多城市")

added = 0
for country, cities in MORE_CITIES.items():
    for city in cities:
        for kw in EXTRA_KEYWORDS:
            add(country, city, kw.format(city=city))
            added += 1

# 保存
with open(QUEUE_FILE, 'w', encoding='utf-8') as f:
    json.dump(queue, f, ensure_ascii=False, indent=2)

from collections import Counter
pending = [q for q in queue if q['status'] != 'done']
pc = Counter(q['country'] for q in pending)

print(f"\n✅ 扩展完成!")
print(f"   新增: {added} URL")
print(f"   队列总计: {len(queue)} URL")
print(f"   待处理: {len(pending)}")
print(f"\n📊 待处理Top 20国家:")
for c, n in pc.most_common(20):
    print(f"   {c:25s}: {n:5d}")
