"""
直接用关键词 × 全球主要城市 → 生成 Google Maps URL
===============================================
不依赖现有队列，直接生成全新 URL 列表
"""
import json, os, urllib.parse, time

BASE = r"."
OUT = os.path.join(BASE, '_google_urls.json')

t0 = time.time()

# ============ 用户要的关键词 ============
KEYWORDS = [
    # 电动车
    'electric vehicle manufacturer', 'ev manufacturer', 'electric car factory',
    'electric vehicle dealership', 'electric vehicle supplier',
    'ev exporter', 'electric vehicle exporter',
    # 电摩
    'electric motorcycle', 'electric scooter manufacturer', 'electric motorbike',
    'ebike manufacturer', 'ebike factory', 'electric bike supplier',
    'electric two wheeler', 'e rickshaw manufacturer',
    # 电池
    'battery manufacturer', 'battery factory', 'lithium battery',
    'lithium ion battery manufacturer', 'li-ion battery factory',
    'ev battery manufacturer', 'electric vehicle battery supplier',
    'car battery manufacturer', 'automotive battery factory',
    'battery pack manufacturer', 'battery cell factory',
    'lithium iron phosphate', 'lifepo4 battery manufacturer',
    'nmc battery manufacturer', 'solid state battery',
    # 储能
    'energy storage', 'energy storage system', 'energy storage solution',
    'energy storage manufacturer', 'bess', 'bess manufacturer',
    'bess supplier', 'ess energy storage', 'grid energy storage',
    'utility scale storage', 'commercial energy storage',
    'industrial energy storage', 'renewable energy storage',
    'solar battery storage', 'battery energy storage system',
    # 仓库
    'battery warehouse', 'energy storage warehouse',
    'electric vehicle warehouse', 'ev warehouse', 'ebike warehouse',
    'industrial warehouse', 'logistics warehouse', 'distribution warehouse',
    # 进口商/批发
    'battery wholesaler', 'electric vehicle wholesaler', 'ev wholesaler',
    'ebike wholesaler', 'battery importer', 'energy storage importer',
    'electric vehicle importer', 'ev importer', 'ebike importer',
    'distributor', 'battery distributor', 'ev distributor',
    'dealer', 'trading company', 'import export company', 'exporter',
    # 零部件
    'electric motor manufacturer', 'bms battery management system',
    'bms manufacturer', 'ev controller', 'electric drivetrain',
    # 电池回收/测试
    'battery recycling', 'lithium battery recycling',
    'ev battery recycling', 'battery refurbishment', 'battery testing',
    # 太阳能配套
    'solar battery', 'solar energy storage', 'solar inverter',
    'solar panel manufacturer', 'photovoltaic manufacturer',
    # 家用储能
    'home battery storage', 'residential battery', 'household battery',
    'backup battery', 'portable battery',
]

# ============ 全球主要城市 (按国家) ============
CITIES = {
    'United_States': [
        'New York', 'Los Angeles', 'Chicago', 'Houston', 'Phoenix',
        'Philadelphia', 'San Antonio', 'San Diego', 'Dallas', 'San Jose',
        'Austin', 'Jacksonville', 'Fort Worth', 'Columbus', 'Charlotte',
        'Indianapolis', 'San Francisco', 'Seattle', 'Denver', 'Boston',
        'Atlanta', 'Miami', 'Washington', 'Nashville', 'Baltimore',
        'Louisville', 'Milwaukee', 'Albuquerque', 'Tucson', 'Portland',
        'Sacramento', 'Kansas City', 'Las Vegas', 'Cleveland', 'Pittsburgh',
        'Cincinnati', 'Minneapolis', 'Orlando', 'Tampa', 'Raleigh',
        'Omaha', 'St. Louis', 'Detroit', 'Memphis', 'New Orleans',
    ],
    'United_Kingdom': [
        'London', 'Manchester', 'Birmingham', 'Glasgow', 'Liverpool',
        'Leeds', 'Sheffield', 'Edinburgh', 'Bristol', 'Cardiff',
        'Belfast', 'Newcastle', 'Nottingham', 'Southampton', 'Oxford',
        'Cambridge', 'Brighton', 'Hull', 'Plymouth', 'Reading',
    ],
    'Germany': [
        'Berlin', 'Munich', 'Hamburg', 'Frankfurt', 'Cologne',
        'Stuttgart', 'Dusseldorf', 'Leipzig', 'Dortmund', 'Essen',
        'Bremen', 'Dresden', 'Hanover', 'Nuremberg', 'Mannheim',
        'Karlsruhe', 'Augsburg', 'Wiesbaden', 'Munster', 'Chemnitz',
    ],
    'France': [
        'Paris', 'Marseille', 'Lyon', 'Toulouse', 'Nice',
        'Nantes', 'Strasbourg', 'Montpellier', 'Bordeaux', 'Lille',
        'Rennes', 'Reims', 'Saint Etienne', 'Toulon', 'Le Havre',
        'Grenoble', 'Dijon', 'Angers', 'Nîmes', 'Villeurbanne',
    ],
    'Japan': [
        'Tokyo', 'Osaka', 'Kyoto', 'Yokohama', 'Nagoya',
        'Sapporo', 'Fukuoka', 'Kobe', 'Hiroshima', 'Sendai',
        'Chiba', 'Kawasaki', 'Saitama', 'Kitakyushu', 'Okinawa',
        'Nagasaki', 'Matsuyama', 'Kanazawa', 'Niigata', 'Asahikawa',
    ],
    'South_Korea': [
        'Seoul', 'Busan', 'Incheon', 'Daegu', 'Daejeon',
        'Gwangju', 'Suwon', 'Ulsan', 'Jeonju', 'Jeju',
    ],
    'India': [
        'Mumbai', 'Delhi', 'Bangalore', 'Hyderabad', 'Chennai',
        'Kolkata', 'Ahmedabad', 'Pune', 'Jaipur', 'Surat',
        'Kanpur', 'Nagpur', 'Indore', 'Thiruvananthapuram', 'Kochi',
        'Bhopal', 'Lucknow', 'Patna', 'Varanasi', 'Mysore',
    ],
    'Brazil': [
        'Sao Paulo', 'Rio de Janeiro', 'Brasilia', 'Salvador', 'Fortaleza',
        'Belo Horizonte', 'Manaus', 'Curitiba', 'Recife', 'Porto Alegre',
        'Guarulhos', 'Campinas', 'Sao Luis', 'Maceio', 'Goiania',
    ],
    'Russia': [
        'Moscow', 'Saint Petersburg', 'Novosibirsk', 'Yekaterinburg', 'Kazan',
        'Nizhny Novgorod', 'Chelyabinsk', 'Samara', 'Omsk', 'Rostov-on-Don',
        'Ufa', 'Krasnoyarsk', 'Voronezh', 'Perm', 'Volgograd',
    ],
    'Canada': [
        'Toronto', 'Vancouver', 'Montreal', 'Calgary', 'Ottawa',
        'Edmonton', 'Winnipeg', 'Quebec City', 'Hamilton', 'Kitchener',
    ],
    'Australia': [
        'Sydney', 'Melbourne', 'Brisbane', 'Perth', 'Adelaide',
        'Gold Coast', 'Canberra', 'Newcastle', 'Wollongong', 'Hobart',
    ],
    'Italy': [
        'Rome', 'Milan', 'Naples', 'Turin', 'Florence',
        'Venice', 'Bologna', 'Genoa', 'Palermo', 'Bari',
        'Verona', 'Padua', 'Trieste', 'Brescia', 'Cagliari',
    ],
    'Spain': [
        'Madrid', 'Barcelona', 'Valencia', 'Seville', 'Zaragoza',
        'Malaga', 'Murcia', 'Palma de Mallorca', 'Bilbao', 'Alicante',
    ],
    'Netherlands': [
        'Amsterdam', 'Rotterdam', 'The Hague', 'Utrecht', 'Eindhoven',
        'Groningen', 'Tilburg', 'Almere', 'Breda', 'Nijmegen',
    ],
    'Belgium': [
        'Brussels', 'Antwerp', 'Ghent', 'Charleroi', 'Liege',
        'Bruges', 'Namur', 'Leuven', 'Mons', 'Ostend',
    ],
    'Poland': [
        'Warsaw', 'Krakow', 'Lodz', 'Wroclaw', 'Poznan',
        'Gdansk', 'Szczecin', 'Bydgoszcz', 'Lublin', 'Katowice',
    ],
    'Sweden': [
        'Stockholm', 'Gothenburg', 'Malmö', 'Uppsala', 'Linkoping',
        'Orebro', 'Vasteras', 'Helsingborg', 'Jonkoping', 'Umea',
    ],
    'Norway': [
        'Oslo', 'Bergen', 'Trondheim', 'Stavanger', 'Drammen',
        'Fredrikstad', 'Kristiansand', 'Tromso', 'Alesund', 'Bodø',
    ],
    'Finland': [
        'Helsinki', 'Espoo', 'Tampere', 'Vantaa', 'Turku',
        'Oulu', 'Jyväskylä', 'Lahti', 'Kuopio', 'Rovaniemi',
    ],
    'Denmark': [
        'Copenhagen', 'Aarhus', 'Odense', 'Aalborg', 'Esbjerg',
        'Randers', 'Kolding', 'Horsens', 'Vejle', 'Roskilde',
    ],
    'Switzerland': [
        'Zurich', 'Geneva', 'Basel', 'Lausanne', 'Bern',
        'Winterthur', 'Lucerne', 'St. Gallen', 'Lugano', 'Biel',
    ],
    'Austria': [
        'Vienna', 'Graz', 'Linz', 'Salzburg', 'Innsbruck',
        'Klagenfurt', 'Villach', 'Wels', 'Sankt Pölten', 'Dornbirn',
    ],
    'Portugal': [
        'Lisbon', 'Porto', 'Braga', 'Coimbra', 'Faro',
        'Aveiro', 'Évora', 'Funchal', 'Setúbal', 'Viseu',
    ],
    'Greece': [
        'Athens', 'Thessaloniki', 'Patras', 'Heraklion', 'Larissa',
        'Volos', 'Rhodes', 'Ioannina', 'Chania', 'Kavala',
    ],
    'Turkey': [
        'Istanbul', 'Ankara', 'Izmir', 'Bursa', 'Adana',
        'Gaziantep', 'Konya', 'Antalya', 'Kayseri', 'Mersin',
    ],
    'Israel': [
        'Jerusalem', 'Tel Aviv', 'Haifa', 'Rishon LeZion', 'Petah Tikva',
        'Ashdod', 'Netanya', 'Beer Sheva', 'Bnei Brak', 'Holon',
    ],
    'UAE': [
        'Dubai', 'Abu Dhabi', 'Sharjah', 'Al Ain', 'Ajman',
        'Fujairah', 'Ras Al Khaimah', 'Umm Al Quwain', 'Khor Fakkan', 'Madinat Zayed',
    ],
    'Saudi_Arabia': [
        'Riyadh', 'Jeddah', 'Mecca', 'Medina', 'Dammam',
        'Taif', 'Khobar', 'Tabuk', 'Buraidah', 'Abha',
    ],
    'South_Africa': [
        'Johannesburg', 'Cape Town', 'Durban', 'Pretoria', 'Port Elizabeth',
        'Bloemfontein', 'East London', 'Polokwane', 'Nairobi', 'Tshwane',
    ],
    'Mexico': [
        'Mexico City', 'Guadalajara', 'Monterrey', 'Puebla', 'Tijuana',
        'León', 'Juárez', 'Cancún', 'Mérida', 'Querétaro',
    ],
    'Argentina': [
        'Buenos Aires', 'Córdoba', 'Rosario', 'Mendoza', 'La Plata',
        'Mar del Plata', 'Salta', 'Tucumán', 'Santa Fe', 'San Juan',
    ],
    'Chile': [
        'Santiago', 'Valparaíso', 'Concepción', 'La Serena', 'Antofagasta',
        'Temuco', 'Iquique', 'Rancagua', 'Punta Arenas', 'Arica',
    ],
    'Colombia': [
        'Bogotá', 'Medellín', 'Cali', 'Barranquilla', 'Cartagena',
        'Cúcuta', 'Bucaramanga', 'Pereira', 'Santa Marta', 'Ibagué',
    ],
    'Singapore': [
        'Singapore',
    ],
    'Malaysia': [
        'Kuala Lumpur', 'George Town', 'Johor Bahru', 'Ipoh', 'Kuching',
        'Kota Kinabalu', 'Shah Alam', 'Malacca', 'Alor Setar', 'Kota Bharu',
    ],
    'Thailand': [
        'Bangkok', 'Chiang Mai', 'Pattaya', 'Phuket', 'Hat Yai',
        'Nakhon Ratchasima', 'Udon Thani', 'Khon Kaen', 'Ayutthaya', 'Chonburi',
    ],
    'Vietnam': [
        'Ho Chi Minh City', 'Hanoi', 'Da Nang', 'Hai Phong', 'Can Tho',
        'Biên Hòa', 'Nha Trang', 'Hue', 'Vung Tau', 'Đà Lạt',
    ],
    'Indonesia': [
        'Jakarta', 'Surabaya', 'Bandung', 'Medan', 'Semarang',
        'Makassar', 'Depok', 'Batam', 'Palembang', 'Bali',
    ],
    'Philippines': [
        'Manila', 'Quezon City', 'Davao City', 'Cebu City', 'Zamboanga City',
        'Taguig', 'Antipolo', 'Cagayan de Oro', 'Baguio', 'Iloilo City',
    ],
    'New_Zealand': [
        'Auckland', 'Wellington', 'Christchurch', 'Hamilton', 'Tauranga',
        'Dunedin', 'Palmerston North', 'Napier', 'Rotorua', 'Queenstown',
    ],
    'Ireland': [
        'Dublin', 'Cork', 'Limerick', 'Galway', 'Waterford',
        'Drogheda', 'Dundalk', 'Swords', 'Bray', 'Kilkenny',
    ],
    'Czech_Republic': [
        'Prague', 'Brno', 'Ostrava', 'Plzen', 'Liberec',
        'Olomouc', 'Ceske Budejovice', 'Hradec Kralove', 'Pardubice', 'Zlin',
    ],
    'Hungary': [
        'Budapest', 'Debrecen', 'Szeged', 'Miskolc', 'Pécs',
        'Győr', 'Nyíregyháza', 'Kecskemét', 'Székesfehérvár', 'Szombathely',
    ],
    'Romania': [
        'Bucharest', 'Cluj-Napoca', 'Timișoara', 'Iași', 'Constanța',
        'Craiova', 'Brașov', 'Galați', 'Ploiești', 'Oradea',
    ],
    'Bulgaria': [
        'Sofia', 'Plovdiv', 'Varna', 'Burgas', 'Ruse',
        'Stara Zagora', 'Pleven', 'Sliven', 'Dobrich', 'Shumen',
    ],
    'Croatia': [
        'Zagreb', 'Split', 'Rijeka', 'Osijek', 'Zadar',
        'Pula', 'Slavonski Brod', 'Karlovac', 'Varaždin', 'Dubrovnik',
    ],
    'Serbia': [
        'Belgrade', 'Novi Sad', 'Niš', 'Kragujevac', 'Subotica',
        'Zrenjanin', 'Pančevo', 'Čačak', 'Novi Pazar', 'Kraljevo',
    ],
    'Ukraine': [
        'Kyiv', 'Kharkiv', 'Odesa', 'Dnipro', 'Donetsk',
        'Zaporizhzhia', 'Lviv', 'Kryvyi Rih', 'Mykolaiv', 'Mariupol',
    ],
    'Belarus': [
        'Minsk', 'Gomel', 'Mogilev', 'Vitebsk', 'Grodno',
        'Brest', 'Baranovichi', 'Bobruisk', 'Pinsk', 'Mozyr',
    ],
    'Kazakhstan': [
        'Almaty', 'Astana', 'Karaganda', 'Shymkent', 'Aktobe',
        'Taraz', 'Pavlodar', 'Ust-Kamenogorsk', 'Semey', 'Kostanay',
    ],
    'Egypt': [
        'Cairo', 'Alexandria', 'Giza', 'Shubra El-Kheima', 'Port Said',
        'Suez', 'Luxor', 'Aswan', 'Mansoura', 'Tanta',
    ],
    'Kenya': [
        'Nairobi', 'Mombasa', 'Kisumu', 'Nakuru', 'Eldoret',
        'Thika', 'Malindi', 'Kitale', 'Garissa', 'Kakamega',
    ],
    'Nigeria': [
        'Lagos', 'Kano', 'Ibadan', 'Port Harcourt', 'Benin City',
        'Kaduna', 'Enugu', 'Zaria', 'Jos', 'Ilorin',
    ],
    'Morocco': [
        'Casablanca', 'Rabat', 'Marrakech', 'Fez', 'Tangier',
        'Agadir', 'Meknes', 'Oujda', 'Tetouan', 'Safi',
    ],
}

# 加载已有队列 (如果有) 去重
existing = set()
if os.path.exists(os.path.join(BASE, '_global_queue.json')):
    with open(os.path.join(BASE, '_global_queue.json'), 'r', encoding='utf-8') as f:
        old = json.load(f)
        existing = set(item['url'] for item in old)
        print(f"已有 URL: {len(existing):,}")

# 生成
new_urls = []
total = sum(len(cs) for cs in CITIES.values()) * len(KEYWORDS)
print(f"总组合: {total:,} ({len(CITIES)} 国 × {sum(len(cs) for cs in CITIES.values())} 城 × {len(KEYWORDS)} 词)")

for country, cities in CITIES.items():
    for city in cities:
        for kw in KEYWORDS:
            query = f"{kw} {city}"
            url = f"https://www.google.com/maps/search/{urllib.parse.quote(query)}"
            if url not in existing:
                new_urls.append({
                    'country': country,
                    'city': city,
                    'query': query,
                    'url': url,
                    'status': 'pending'
                })
                existing.add(url)

print(f"新 URL: {len(new_urls):,} | {time.time()-t0:.1f}s")

# 合并到现有队列
queue = []
if os.path.exists(os.path.join(BASE, '_global_queue.json')):
    with open(os.path.join(BASE, '_global_queue.json'), 'r', encoding='utf-8') as f:
        queue = json.load(f)

queue.extend(new_urls)
with open(os.path.join(BASE, '_global_queue.json'), 'w', encoding='utf-8') as f:
    json.dump(queue, f)

print(f"\n✅ 完成!")
print(f"   新增: {len(new_urls):,}")
print(f"   总计: {len(queue):,}")
print(f"   耗时: {time.time()-t0:.1f}s")
