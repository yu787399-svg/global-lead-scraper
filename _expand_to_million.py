"""
扩展URL到百万级 — 去充电站关键词
重新生成干净队列 + 海量长尾
"""
import json, os
from urllib.parse import quote
from collections import Counter

BASE = r'.'
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')

# ============ 1. 先清掉原队列中含充电站关键词的 URL ============
print("📥 清理原队列中的充电站URL...")
old_queue = []
if os.path.exists(QUEUE_FILE):
    try:
        with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
            old_queue = json.load(f)
        print(f"   原队列: {len(old_queue)} URL")
    except:
        pass

# 充电站关键词 — 过滤掉
SKIP_KW = ['charging','charger','ladestation','ladeinfrastruktur','şarj','заряд',
           'محطة شحن','نقطة شحن','充电','充电桩','充电站','换电','charge point']

queue = []
skip_cnt = 0
for q in old_queue:
    query = q.get('query', '').lower()
    is_skip = False
    for kw in SKIP_KW:
        if kw.lower() in query:
            is_skip = True
            break
    if is_skip:
        skip_cnt += 1
        continue
    queue.append(q)

# 重置failed
for q in queue:
    if q.get('status') == 'failed':
        q['status'] = 'pending'

existing_urls = {q['url'] for q in queue}
print(f"   过滤掉充电站: {skip_cnt}")
print(f"   保留: {len(queue)} URL")

def build_url(query):
    return f"https://www.google.com/maps/search/{quote(query)}"

def add(country, city, query):
    url = build_url(query)
    if url not in existing_urls:
        queue.append({'country': country, 'city': city, 'query': query, 'url': url, 'status': 'pending'})
        existing_urls.add(url)

# ============ 2. 海量长尾关键词(全部去充电) ============
# 基础储能/电动车关键词 (60+)
BASE_KW = [
    # 储能系统
    "energy storage {city}","energy storage system {city}","energy storage solution {city}",
    "battery energy storage {city}","bess {city}","bess supplier {city}","bess manufacturer {city}",
    "ess energy storage {city}","ess supplier {city}","ess manufacturer {city}",
    "grid energy storage {city}","utility scale storage {city}","commercial energy storage {city}",
    "industrial energy storage {city}","residential energy storage {city}","home energy storage {city}",
    "battery bank {city}","battery bank supplier {city}","power bank supplier {city}",
    "backup battery {city}","uninterruptible power supply {city}","ups battery {city}",
    "telecom battery {city}","data center battery {city}",
    # 锂电池制造
    "lithium battery {city}","lithium ion battery {city}","lithium iron phosphate {city}",
    "lfp battery {city}","lfp battery supplier {city}","lfp battery manufacturer {city}",
    "lifepo4 battery {city}","lithium polymer battery {city}","solid state battery {city}",
    "sodium ion battery {city}","graphene battery {city}",
    "battery manufacturer {city}","battery factory {city}","battery plant {city}",
    "battery production {city}","battery cell {city}","battery module {city}",
    "battery cell supplier {city}","battery module supplier {city}",
    "prismatic cell {city}","pouch cell {city}","cylindrical cell {city}",
    # 太阳能/光伏
    "solar battery {city}","solar battery supplier {city}","solar storage {city}",
    "photovoltaic {city}","photovoltaic manufacturer {city}","solar panel manufacturer {city}",
    "solar inverter {city}","inverter supplier {city}","inverter manufacturer {city}",
    "wechselrichter {city}","solar company {city}","solar installer {city}",
    # 电动车
    "electric vehicle supplier {city}","electric vehicle manufacturer {city}","electric car dealer {city}",
    "ev battery {city}","ev battery supplier {city}","ev battery manufacturer {city}",
    "electric bike battery {city}","ebike battery {city}","electric scooter battery {city}",
    "electric forklift battery {city}","electric golf cart battery {city}",
    "electric vehicle importer {city}","electric vehicle exporter {city}",
    # 电池管理/PCS
    "battery management system {city}","bms supplier {city}","bms manufacturer {city}",
    "power conversion system {city}","pcs supplier {city}","pcs manufacturer {city}",
    # 回收/循环
    "battery recycling {city}","battery recycling plant {city}","lithium recycling {city}",
    "battery collection {city}","used battery buyer {city}","battery refurbishment {city}",
    "battery trade in {city}","old battery disposal {city}",
    # 贸易/进口/出口
    "battery wholesaler {city}","battery wholesale {city}","battery distributor {city}",
    "battery importer {city}","battery exporter {city}","battery trade {city}",
    "battery import export {city}","lithium battery trade {city}",
    "battery b2b {city}","battery broker {city}","battery trader {city}",
    "battery supplier {city}","energy company {city}","power company {city}",
    "battery supply chain {city}","battery logistics {city}","battery warehouse {city}",
    "lithium supply {city}","cobalt supply {city}","nickel supply {city}",
    # 研究/开发
    "battery research {city}","battery development {city}","battery lab {city}",
    "energy storage technology {city}","energy storage equipment {city}",
    # 储能集成
    "energy storage integrator {city}","battery system integrator {city}",
    "solar energy company {city}","solar energy system {city}",
    # 中国进口专用
    "battery supplier from china {city}","lithium battery china {city}","import battery china {city}",
    "china battery manufacturer {city}","chinese battery supplier {city}",
    "chinese ev supplier {city}","ev from china {city}","electric vehicle from china {city}",
]

# 本地语言关键词(去充电)
LOCAL_KW = {
    "Russia": ["энергетическое хранилище {city}","батарея оптом {city}","литиевый аккумулятор {city}",
               "аккумулятор энергия {city}","электромобиль батарея {city}","зарядная станция {city}".replace("заряд", "хранен")],
    "Germany": ["Energiespeicher Batterie {city}","Lithium Batterie Hersteller {city}","Batterie Großhandel {city}",
                "Elektroauto Batterie {city}","LFP Batterie {city}","Batterie Recycling {city}","Batterie Import {city}"],
    "France": ["stockage d'energie batterie {city}","batterie lithium fabricant {city}","batterie rechargeable {city}","entreprise batterie {city}"],
    "Spain": ["almacenamiento de energia bateria {city}","bateria litio fabricante {city}","distribuidor bateria {city}"],
    "Italy": ["stoccaggio energia batteria {city}","batteria litio produttore {city}","rivenditore batteria {city}"],
    "Turkey": ["enerji depolama batarya {city}","lityum batarya uretici {city}","gunes bataryasi tedarikci {city}","akumulator {city}","batarya toptan {city}"],
    "UAE": ["تخزين طاقة بطارية {city}","بطارية ليثيوم مصنع {city}","شركة تخزين الطاقة {city}","تجار بطاريات بالجملة {city}","بطارية شمسية {city}"],
    "Saudi_Arabia": ["تخزين طاقة بطارية {city}","بطارية ليثيوم مصنع {city}","شركة بطارية {city}","تجار بطاريات بالجملة {city}"],
    "Egypt": ["تخزين طاقة بطارية {city}","بطارية ليثيوم مصنع {city}","شركة بطارية {city}"],
    "Israel": ["מאגר אנרגיה סוללה {city}","יצרן סוללות ליתיום {city}","חברת סוללות {city}"],
    "Poland": ["magazyn energii bateria {city}","producent baterii litowych {city}","dystrybutor baterii {city}","akumulator {city}","lithium battery supplier {city}"],
    "Japan": ["エネルギー貯蔵 バッテリー {city}","リチウム電池 製造 {city}","バッテリー 卸売 {city}","電気自動車 バッテリー {city}","リチウムイオン電池 {city}"],
    "South_Korea": ["에너지 저장 배터리 {city}","리튬 배터리 제조 {city}","배터리 도매 {city}","전기차 배터리 {city}","LFP 배터리 {city}"],
    "India": ["energy storage battery {city}","lithium battery manufacturer {city}","battery wholesale {city}","EV battery {city}","battery importer {city}"],
    "Vietnam": ["pin luu nang luong {city}","nha san xuat pin lithium {city}","pin dien {city}","cong ty pin {city}"],
    "Thailand": ["แบตเตอรี่เก็บพลังงาน {city}","ผู้ผลิตแบตเตอรี่ลิเธียม {city}","ขายส่งแบตเตอรี่ {city}","แบตเตอรี่รถยนต์ไฟฟ้า {city}"],
}

# ============ 3. 全球城市(比前一轮多50%) ============
# 城市越多，长尾覆盖越广
CITIES = {
    "China": ["Shanghai","Shenzhen","Guangzhou","Beijing","Tianjin","Ningbo","Qingdao","Xiamen","Yiwu",
              "Suzhou","Nanjing","Wuhan","Chengdu","Chongqing","Xi'an","Changsha","Kunming","Shenyang",
              "Harbin","Dalian","Fuzhou","Jinan","Zhengzhou","Hefei","Nanchang","Guiyang","Wenzhou",
              "Changzhou","Wuxi","Nantong","Xuzhou","Yantai","Weihaï","Zibo","Shaoxing","Dongguan",
              "Foshan","Zhongshan","Huizhou","Tangshan","Baoshan","Luzhou","Zhanjiang","Beihai"],
    "China_Import": ["Shanghai","Shenzhen","Guangzhou","Beijing","Ningbo","Qingdao","Xiamen","Yiwu","Hong Kong",
                     "Suzhou","Dongguan","Foshan","Zhongshan","Shenzhen","Wenzhou","Changzhou"],
    "United_States": ["New York","Los Angeles","Chicago","Houston","Phoenix","Philadelphia","San Antonio",
                      "San Diego","Dallas","San Francisco","Seattle","Boston","Atlanta","Miami","Denver",
                      "Portland","Austin","Minneapolis","Washington DC","Detroit","Cleveland","Columbus",
                      "Charlotte","Indianapolis","Pittsburgh","Cincinnati","Nashville","Memphis","Baltimore",
                      "Richmond","Jacksonville","Tampa","Orlando","Louisville","Milwaukee","St Louis",
                      "Kansas City","San Jose","Santa Clara","Sunnyvale","Palo Alto","Milpitas","Fremont"],
    "Russia": ["Moscow","Saint Petersburg","Novosibirsk","Yekaterinburg","Kazan","Nizhny Novgorod",
               "Chelyabinsk","Samara","Omsk","Rostov-on-Don","Ufa","Krasnoyarsk","Voronezh","Perm",
               "Volgograd","Krasnodar","Saratov","Tyumen","Tolyatti","Izhevsk","Barnaul","Irkutsk",
               "Khabarovsk","Vladivostok","Yaroslavl","Kaluga","Tula","Ulyanovsk","Magnitogorsk"],
    "Germany": ["Berlin","Hamburg","Munich","Cologne","Frankfurt","Stuttgart","Dusseldorf","Leipzig",
                "Dortmund","Essen","Bremen","Dresden","Nuremberg","Hanover","Bonn","Mannheim","Karlsruhe",
                "Augsburg","Mainz","Essen","Duisburg","Bochum","Wuppertal","Bielefeld","Wiesbaden",
                "Krefeld","Aachen","Chemnitz","Braunschweig"],
    "Japan": ["Tokyo","Osaka","Nagoya","Yokohama","Kyoto","Fukuoka","Hiroshima","Sendai","Kobe","Kawasaki",
              "Sapporo","Kitakyushu","Nagasaki","Chiba","Saitama","Shizuoka","Okayama","Kumamoto","Kanazawa"],
    "South_Korea": ["Seoul","Busan","Incheon","Daegu","Gwangju","Daejeon","Ulsan","Seongnam","Hwaseong","Suwon",
                    "Changwon","Goyang","Bucheon","Jeonju","Cheongju"],
    "India": ["Mumbai","Delhi","Bangalore","Chennai","Hyderabad","Kolkata","Pune","Ahmedabad","Jaipur",
              "Lucknow","Kochi","Visakhapatnam","Patna","Indore","Surat","Thiruvananthapuram","Nagpur",
              "Kanpur","Varanasi","Bhopal","Patna","Vadodara","Rajkot"],
    "United_Kingdom": ["London","Manchester","Birmingham","Liverpool","Edinburgh","Glasgow","Leeds","Bristol",
                       "Cardiff","Belfast","Sheffield","Nottingham","Southampton","Plymouth","Leicester",
                       "Sunderland","Newcastle","Stoke","Coventry","Brighton","Wolverhampton","Bolton",
                       "Bournemouth","Luton","Reading","Oxford","Cambridge","York","Canterbury"],
    "France": ["Paris","Marseille","Lyon","Toulouse","Nice","Nantes","Strasbourg","Montpellier","Bordeaux",
               "Lille","Rennes","Reims","Saint-Etienne","Toulon","Le Havre","Grenoble","Dijon","Aix-en-Provence",
               "Clermont-Ferrand","Angers","Nancy","Metz","Brest","Tours","Limoges"],
    "Italy": ["Rome","Milan","Naples","Turin","Florence","Palermo","Genoa","Bologna","Bari","Venice",
              "Cagliari","Verona","Catania","Padua","Trieste","Brescia","Parma","Perugia","Ancona",
              "Messina","Reggio Calabria","Taranto"],
    "Spain": ["Madrid","Barcelona","Valencia","Seville","Zaragoza","Malaga","Murcia","Palma","Bilbao",
              "Alicante","Las Palmas","Vigo","Granada","Córdoba","Valladolid","Gijón","Salamanca",
              "San Sebastian","Tenerife","Gran Canaria"],
    "Brazil": ["Sao Paulo","Rio de Janeiro","Belo Horizonte","Salvador","Fortaleza","Curitiba","Recife",
               "Porto Alegre","Manaus","Brasilia","Goiânia","Florianópolis","Vitória","João Pessoa","Aracaju",
               "Maceió","Palmas","Porto Velho","Boa Vista","Rio Branco"],
    "Canada": ["Toronto","Vancouver","Montreal","Calgary","Ottawa","Edmonton","Winnipeg","Quebec City",
               "Hamilton","Kitchener","London","Victoria","Saskatoon","Halifax","Regina","Fredericton","Charlottetown"],
    "Australia": ["Sydney","Melbourne","Brisbane","Perth","Adelaide","Gold Coast","Canberra","Newcastle",
                  "Wollongong","Geelong","Townsville","Cairns","Darwin","Hobart","Launceston"],
    "Mexico": ["Mexico City","Guadalajara","Monterrey","Puebla","Tijuana","León","Juárez","Cancún",
               "Mérida","Querétaro","San Luis Potosí","Aguascalientes","Morelia","Veracruz"],
    "Poland": ["Warsaw","Krakow","Wroclaw","Poznan","Gdansk","Szczecin","Bydgoszcz","Lublin","Katowice",
               "Bialystok","Torun","Zielona Góra","Rzeszów","Opole","Kielce","Radom","Czestochowa","Gliwice"],
    "Netherlands": ["Amsterdam","Rotterdam","The Hague","Utrecht","Eindhoven","Groningen","Tilburg","Almere",
                    "Breda","Nijmegen","Arnhem","Haarlem","Enschede","Apeldoorn","'s-Hertogenbosch","Amersfoort"],
    "Belgium": ["Brussels","Antwerp","Ghent","Charleroi","Liège","Bruges","Namur","Leuven","Mons","Ostend",
                 "Aalst","Kortrijk","Hasselt","Waremme"],
    "Switzerland": ["Zurich","Geneva","Basel","Lausanne","Bern","Winterthur","Lucerne","St Gallen","Lugano","Biel",
                    "Köniz","Aarau","Neuchâtel","Fribourg"],
    "Austria": ["Vienna","Graz","Linz","Innsbruck","Salzburg","Villach","Wels","Sankt Pölten","Dornbirn","Bregenz",
                "Klagenfurt","Steyr","Krems"],
    "Sweden": ["Stockholm","Gothenburg","Malmo","Uppsala","Linköping","Örebro","Helsingborg","Jönköping","Umeå",
               "Lund","Skövde","Borås","Sundsvall","Gävle","Växjö"],
    "Norway": ["Oslo","Bergen","Trondheim","Stavanger","Drammen","Fredrikstad","Kristiansand","Tromsø","Ålesund",
               "Sandnes","Arendal","Hamar"],
    "Denmark": ["Copenhagen","Aarhus","Odense","Aalborg","Esbjerg","Randers","Kolding","Horsens","Vejle","Roskilde",
                "Herning","Silkeborg","Næstved"],
    "Finland": ["Helsinki","Espoo","Tampere","Vantaa","Turku","Oulu","Jyväskylä","Lahti","Kuopio","Rovaniemi",
                "Vaasa","Pori","Joensuu","Lappeenranta"],
    "Ukraine": ["Kyiv","Kharkiv","Odesa","Dnipro","Zaporizhzhia","Lviv","Kryvyi Rih","Mykolaiv","Mariupol",
                "Kherson","Chernivtsi","Ivano-Frankivsk","Uzhhorod","Sumy","Chernihiv","Poltava","Khmelnytskyi",
                "Ternopil","Kremenchuk","Kamianske"],
    "Belarus": ["Minsk","Gomel","Mogilev","Vitebsk","Hrodna","Brest","Orsha","Pinsk","Mazyr","Bobruisk",
                "Baranovichi","Barysaw","Salihorsk","Zhodzina"],
    "Kazakhstan": ["Almaty","Astana","Shymkent","Karaganda","Aktobe","Taraz","Pavlodar","Oskemen","Aktau","Kyzylorda",
                   "Semey","Kostanay","Petropavl","Atyrau"],
    "Turkey": ["Istanbul","Ankara","Izmir","Bursa","Antalya","Konya","Adana","Gaziantep","Diyarbakir","Kayseri",
               "Mersin","Eskişehir","Samsun","Denizli","Kütahya","Afyon","Isparta","Aydın","Muğla","Kahramanmaraş"],
    "UAE": ["Dubai","Abu Dhabi","Sharjah","Ajman","Ras Al Khaimah","Fujairah","Umm Al Quwain","Al Ain","Khor Fakkan"],
    "Saudi_Arabia": ["Riyadh","Jeddah","Dammam","Khobar","Taif","Tabuk","Abha","Jizan","Najran","Buraidah",
                     "Unaizah","Qatif","Dhahran","Al-Kharj","Majmaah","Yanbu","Jubail"],
    "Egypt": ["Cairo","Alexandria","Giza","Port Said","Suez","Hurghada","Luxor","Aswan","Mansoura","Tanta",
              "Zagazig","Ismailia","Beni Suef","Fayoum","Minya","Sohag","Qena","Aswan"],
    "Israel": ["Tel Aviv","Jerusalem","Haifa","Rishon LeZion","Petah Tikva","Beer Sheva","Ashdod","Netanya",
               "Bnei Brak","Holon","Ramat Gan","Bat Yam","Herzliya","Kfar Saba","Modi'in"],
    "Romania": ["Bucharest","Cluj-Napoca","Timisoara","Iasi","Constanta","Brasov","Galati","Craiova","Ploiesti",
                "Oradea","Braila","Arad","Pitesti","Sibiu","Tg. Mures","Baia Mare","Buzau","Satu Mare"],
    "Czech": ["Prague","Brno","Ostrava","Plzen","Liberec","Olomouc","České Budějovice","Hradec Králové","Pardubice",
              "Zlín","Kladno","Most","Opava","Jihlava","Prostějov","Karviná","Frýdek-Místek"],
    "Hungary": ["Budapest","Debrecen","Szeged","Miskolc","Pécs","Győr","Nyíregyháza","Kecskemét","Székesfehérvár",
                "Szombathely","Érd","Sopron","Veszprém","Békéscsaba","Tatabánya","Kaposvár"],
    "Greece": ["Athens","Thessaloniki","Patras","Heraklion","Larissa","Volos","Rhodes","Ioannina","Chania",
               "Kavala","Thebes","Kalamata","Agrinio","Tripoli","Tyrnavos","Lamia"],
    "Portugal": ["Lisbon","Porto","Braga","Coimbra","Faro","Aveiro","Viseu","Évora","Guimarães","Setúbal",
                 "Funchal","Ponta Delgada","Castelo Branco","Covilhã","Leiria"],
    "Ireland": ["Dublin","Cork","Limerick","Galway","Waterford","Drogheda","Dundalk","Swords","Bray","Kilkenny",
                "Tralee","Athlone","Carlow","Lettekenny"],
    "New_Zealand": ["Auckland","Wellington","Christchurch","Hamilton","Tauranga","Dunedin","Palmerston North",
                    "Napier","Rotorua","Queenstown","New Plymouth","Invercargill","Nelson"],
    "South_Africa": ["Johannesburg","Cape Town","Durban","Pretoria","Port Elizabeth","Bloemfontein","East London",
                     "Polokwane","Nelspruit","Kimberley","Pietermaritzburg","Mangaung","Gqeberha"],
    "Nigeria": ["Lagos","Abuja","Kano","Port Harcourt","Ibadan","Benin City","Kaduna","Enugu","Zaria","Jos",
                "Sokoto","Uyo","Katsina","Maiduguri"],
    "Kenya": ["Nairobi","Mombasa","Kisumu","Nakuru","Eldoret","Thika","Malindi","Kisii","Kitale","Garissa"],
    "Morocco": ["Casablanca","Rabat","Marrakech","Tangier","Agadir","Fes","Meknes","Oujda","Tetouan",
                "Essaouira","Kenitra","Temara","Mohammedia"],
    "Algeria": ["Algiers","Oran","Constantine","Blida","Annaba","Batna","Djelfa","Sétif","Biskra","Tlemcen",
                "Skikda","Sidi Bel Abbès"],
    "Argentina": ["Buenos Aires","Cordoba","Rosario","Mendoza","La Plata","Mar del Plata","Salta","Tucumán",
                  "Santa Fe","San Juan","Resistencia","Corrientes","Neuquén","Bahía Blanca"],
    "Chile": ["Santiago","Valparaiso","Concepcion","La Serena","Antofagasta","Temuco","Rancagua","Puerto Montt",
              "Arica","Iquique","Coquimbo","Talcahuano"],
    "Colombia": ["Bogota","Medellin","Cali","Barranquilla","Cartagena","Cúcuta","Bucaramanga","Pereira","Santa Marta",
                 "Ibagué","Villavicencio","Manizales","Armenia"],
    "Peru": ["Lima","Arequipa","Trujillo","Chiclayo","Iquitos","Cusco","Piura","Pucallpa","Huancayo","Tacna",
             "Chimbote","Puno"],
    "Vietnam": ["Hanoi","Ho Chi Minh City","Da Nang","Hai Phong","Can Tho","Nha Trang","Hue","Bien Hoa","Vung Tau",
                "Ba Ria","Long Xuyen","Bac Giang","Thai Nguyen"],
    "Thailand": ["Bangkok","Chiang Mai","Phuket","Hat Yai","Chonburi","Nonthaburi","Songkhla","Udon Thani","Nakhon Ratchasima",
                 "Rayong","Sri Racha","Pattaya","Nakhon Pathom","Khon Kaen"],
    "Indonesia": ["Jakarta","Surabaya","Bandung","Medan","Semarang","Makassar","Palembang","Denpasar","Balikpapan",
                  "Pontianak","Banjarmasin","Manado","Batam","Yogyakarta","Malang"],
    "Malaysia": ["Kuala Lumpur","Penang","Johor Bahru","Kota Kinabalu","Kuching","Ipoh","Shah Alam","Petaling Jaya",
                 "Malacca","Alor Setar","Kuala Terengganu","Kota Bharu","Miri"],
    "Philippines": ["Manila","Cebu","Davao","Quezon City","Zamboanga","Taguig","Antipolo","Cagayan de Oro","Baguio",
                    "Iloilo","Bacolod","Marikina","Pasig","Valenzuela"],
    "Pakistan": ["Karachi","Lahore","Islamabad","Faisalabad","Multan","Peshawar","Quetta","Sialkot","Gujranwala",
                 "Rawalpindi","Abbottabad","Gujrat","Jhang","Bahawalpur"],
    "Bangladesh": ["Dhaka","Chittagong","Sylhet","Khulna","Rajshahi","Mymensingh","Barisal","Comilla","Narayanganj",
                   "Gazipur","Narsingdi"],
    "Sri_Lanka": ["Colombo","Kandy","Negombo","Galle","Jaffna","Trincomalee","Kurunegala","Anuradhapura","Matara"],
    "Iran": ["Tehran","Mashhad","Isfahan","Shiraz","Tabriz","Karaj","Qom","Ahvaz","Kermanshah","Urmia",
             "Zahedan","Kerman","Hamadan","Yazd","Ardabil"],
    "Iraq": ["Baghdad","Basra","Erbil","Mosul","Najaf","Karbala","Sulaymaniyah","Kirkuk","Nasiriyah","Duhok"],
}

# ============ 4. 生成! ============
added = 0

# 基础关键词 × 所有城市
for country, cities in CITIES.items():
    for city in cities:
        for kw in BASE_KW:
            add(country, city, kw.format(city=city))
            added += 1

# 本地语言关键词 × 对应城市
for country, kws in LOCAL_KW.items():
    cities = CITIES.get(country, [])
    for city in cities:
        for kw in kws:
            add(country, city, kw.format(city=city))
            added += 1

with open(QUEUE_FILE, 'w', encoding='utf-8') as f:
    json.dump(queue, f, ensure_ascii=False, indent=2)

pending = [q for q in queue if q['status'] != 'done']
pc = Counter(q['country'] for q in pending)

print(f"\n✅ 扩展完成!")
print(f"   新增: {added} URL")
print(f"   队列总计: {len(queue)} URL")
print(f"   待处理: {len(pending)}")
print(f"\n📊 待处理Top 25国家:")
for c, n in pc.most_common(25):
    print(f"   {c:25s}: {n:5d}")
print(f"\n🎯 预计每URL平均8条 → 理论可达 {len(pending)*8:,} 条")
