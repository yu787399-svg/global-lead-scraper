"""
Deep scroll batch extract — 每次滚动 10 次加载最多 60 条
每城一个 CSV 输出
"""
import os, csv, sys, re
from datetime import datetime

BASE_DIR = r"."
FIELDS = ["country","city","company","phone","email","website","category","image_url","address","rating","reviews","source","first_seen"]

CATEGORY_MAP = {
    "electric_bike": "电动自行车店",
    "electric_motorcycle": "电动摩托车店", 
    "offroad_motorcycle": "越野摩托车/综合摩托店"
}

def parse_pipe(line):
    line = line.strip()
    if not line: return None
    parts = line.rsplit("|", 2)
    if len(parts) < 3: return None
    name, phone, cat = parts[0].strip(), parts[1].strip(), parts[2].strip()
    if cat not in CATEGORY_MAP: return None
    if phone:
        digits = re.findall(r'\d', phone)
        if len(digits) < 5 or len(digits) > 15: phone = ""
    # 清理 emoji
    name = re.sub(r'[\U00010000-\U0010ffff]', '', name).strip()
    return name, phone, CATEGORY_MAP[cat]

def get_city_csv_path(country, city):
    """每城一个 CSV"""
    safe_country = re.sub(r'[^\w]', '_', country)
    safe_city = re.sub(r'[^\w]', '_', city)
    os.makedirs(os.path.join(BASE_DIR, safe_country), exist_ok=True)
    return os.path.join(BASE_DIR, safe_country, f"{safe_city}_ebike.csv")

def import_city(country, city, pipe_text):
    """导入一个城市的数据（自动去重 + 合并到国家总表）"""
    csv_path = get_city_csv_path(country, city)
    existing = []
    if os.path.exists(csv_path):
        with open(csv_path, "r", encoding="utf-8-sig") as f:
            existing = list(csv.DictReader(f))
    
    existing_quads = set((r.get("company","").lower(), (r.get("phone") or "").lower()) for r in existing)
    
    added = 0
    for line in pipe_text.strip().split("\n"):
        parsed = parse_pipe(line)
        if not parsed: continue
        name, phone, cat_cn = parsed
        quad = (name.lower(), phone.lower())
        if quad in existing_quads: continue
        existing_quads.add(quad)
        existing.append({
            "country": country, "city": city, "company": name, "phone": phone,
            "email": "", "website": "", "category": cat_cn,
            "image_url": "", "address": "", "rating": "", "reviews": "",
            "source": "google_maps", "first_seen": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
        added += 1
    
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader(); writer.writerows(existing)
    
    return added, len(existing)

# === Deep Scroll Extract JS — 新模板 ===
# 1. Scroll 10 次到底（每次到底后 wait 让 feed 加载新卡片）
# 2. 等 3 秒
# 3. Extract 所有可见卡片（不限制数量，最多 60 条）
DEEP_SCROLL_JS = """
var f=document.querySelector('[role="feed"]');
if(f){
  for(var i=0;i<10;i++){f.scrollTop=f.scrollHeight;}
}
return 'SCROLLED_10X';
"""

DEEP_EXTRACT_JS = """
var feed=document.querySelector('[role="feed"]');
var out='';var s=new Set();
if(feed){
  var items=feed.querySelectorAll('a[href*="/place/"]');
  for(var i=0;i<items.length&&i<60;i++){
    var a=items[i];
    var name=(a.getAttribute('aria-label')||a.innerText||'').trim();
    var k=name.substring(0,30);if(s.has(k))continue;s.add(k);
    var parent=a.closest('article')||a.parentElement||a;
    var text=(parent.innerText||'').trim();
    var phone='';
    var pm=text.match(/[\\+]?\\d{1,3}[\\s\\.\\-\\(\\)]*\\d{1,4}[\\s\\.\\-\\(\\)]*\\d{2,4}[\\s\\.\\-\\(\\)]*\\d{2,4}[\\s\\.\\-\\(\\)]*\\d{2,4}/);
    if(!pm)pm=text.match(/0\\d[\\s\\.\\-]*\\d{2,4}[\\s\\.\\-]*\\d{3,4}[\\s\\.\\-]*\\d{3,4}/);
    if(pm){var pd=pm[0].replace(/[^\\d+]/g,'');if(pd.length>=5&&pd.length<=15)phone=pm[0].trim();}
    var cat='electric_bike';var lname=name.toLowerCase();
    if(lname.indexOf('moto')>=0||lname.indexOf('motorcycle')>=0||lname.indexOf('dealer')>=0)cat='offroad_motorcycle';
    if(lname.indexOf('moto')>=0&&lname.indexOf('electric')>=0)cat='electric_motorcycle';
    out+=name.replace(/[\\s]*[\\(（].*$/,'').trim().substring(0,120)+'|'+phone+'|'+cat+'\\n';
  }
}
return out;
"""

# === 每个国家的城市列表（多语言关键词）===
COUNTRIES_CITIES = {
    # 俄语国家
    "Russia": {
        "cities": ["Moscow", "Saint Petersburg", "Novosibirsk", "Yekaterinburg", "Kazan", 
                    "Nizhny Novgorod", "Chelyabinsk", "Samara", "Omsk", "Rostov-on-Don",
                    "Ufa", "Krasnoyarsk", "Voronezh", "Perm", "Volgograd", 
                    "Krasnodar", "Barnaul", "Ulyanovsk", "Irkutsk", "Khabarovsk"],
        "lang": "ru"
    },
    "Ukraine": {
        "cities": ["Kyiv", "Kharkiv", "Odesa", "Dnipro", "Lviv", "Zaporizhzhia", "Vinnytsia", "Mykolaiv"],
        "lang": "uk"
    },
    # 西欧
    "Germany": {
        "cities": ["Berlin", "Hamburg", "Munich", "Cologne", "Frankfurt", "Stuttgart", 
                    "Düsseldorf", "Leipzig", "Dortmund", "Essen", "Bremen"],
        "lang": "de"
    },
    "France": {
        "cities": ["Paris", "Marseille", "Lyon", "Toulouse", "Nice", "Nantes", 
                    "Montpellier", "Strasbourg", "Bordeaux", "Lille"],
        "lang": "fr"
    },
    "Poland": {
        "cities": ["Warsaw", "Kraków", "Łódź", "Wrocław", "Poznań", "Gdańsk", 
                    "Szczecin", "Bydgoszcz", "Lublin", "Katowice"],
        "lang": "pl"
    },
    "Italy": {
        "cities": ["Rome", "Milan", "Naples", "Turin", "Florence", "Bologna", 
                    "Genoa", "Verona", "Palermo", "Catania", "Venice"],
        "lang": "it"
    },
    "Spain": {
        "cities": ["Madrid", "Barcelona", "Valencia", "Seville", "Zaragoza", 
                    "Málaga", "Bilbao", "Murcia", "Palma", "Alicante", "Cordoba", "Granada"],
        "lang": "es"
    },
    # 东南亚
    "Thailand": {
        "cities": ["Bangkok", "Chiang Mai", "Phuket", "Pattaya", "Nakhon Ratchasima", "Khon Kaen", "Hat Yai", "Chiang Rai"],
        "lang": "en"
    },
    "Vietnam": {
        "cities": ["Ho Chi Minh City", "Hanoi", "Da Nang", "Can Tho", "Hai Phong", "Nha Trang"],
        "lang": "en"
    },
    "Indonesia": {
        "cities": ["Jakarta", "Surabaya", "Bandung", "Medan", "Makassar", "Semarang", "Depok"],
        "lang": "en"
    },
    # 南美
    "Brazil": {
        "cities": ["São Paulo", "Rio de Janeiro", "Brasília", "Salvador", "Fortaleza", 
                    "Belo Horizonte", "Manaus", "Curitiba", "Recife", "Porto Alegre"],
        "lang": "en"
    },
    "Mexico": {
        "cities": ["Mexico City", "Guadalajara", "Monterrey", "Puebla", "Tijuana", 
                    "León", "Juárez", "Cancún", "Mérida", "Querétaro"],
        "lang": "en"
    },
    # 中东
    "United_Arab_Emirates": {
        "cities": ["Dubai", "Abu Dhabi", "Sharjah", "Al Ain", "Ajman", "Ras Al Khaimah"],
        "lang": "en"
    },
    "Egypt": {
        "cities": ["Cairo", "Alexandria", "Giza", "Sharm El Sheikh", "Hurghada", "Port Said"],
        "lang": "en"
    },
    # 美加
    "United_States": {
        "cities": ["New York City", "Los Angeles", "San Francisco", "Chicago", "Houston", 
                    "Phoenix", "Philadelphia", "San Antonio", "San Diego", "Dallas",
                    "Austin", "Seattle", "Miami", "Boston", "Washington DC"],
        "lang": "en"
    },
    "Canada": {
        "cities": ["Toronto", "Vancouver", "Montreal", "Calgary", "Ottawa", "Edmonton", 
                    "Winnipeg", "Quebec City", "Hamilton", "Kitchener"],
        "lang": "en"
    },
    # 大洋洲
    "Australia": {
        "cities": ["Sydney", "Melbourne", "Brisbane", "Perth", "Adelaide", "Gold Coast", "Canberra"],
        "lang": "en"
    },
    "South_Africa": {
        "cities": ["Johannesburg", "Cape Town", "Durban", "Pretoria", "Port Elizabeth", "Bloemfontein"],
        "lang": "en"
    },
    # 南亚
    "India": {
        "cities": ["Delhi", "Mumbai", "Bangalore", "Hyderabad", "Chennai", 
                    "Kolkata", "Pune", "Ahmedabad", "Jaipur", "Lucknow"],
        "lang": "en"
    },
    # 东亚
    "Japan": {
        "cities": ["Tokyo", "Osaka", "Kyoto", "Nagoya", "Fukuoka", "Sapporo", 
                    "Yokohama", "Hiroshima", "Sendai", "Kobe"],
        "lang": "en"
    },
    "South_Korea": {
        "cities": ["Seoul", "Busan", "Incheon", "Daegu", "Daejeon", "Gwangju", "Ulsan", "Jeju"],
        "lang": "en"
    },
    # 英国
    "United_Kingdom": {
        "cities": ["London", "Manchester", "Birmingham", "Edinburgh", "Glasgow", 
                    "Liverpool", "Bristol", "Leeds", "Sheffield", "Nottingham"],
        "lang": "en"
    },
}

# === 关键词生成器 ===
def build_urls(country_en, city, lang):
    """根据语言为每个城市生成 5 个搜索 URL"""
    queries = {
        "ru": [
            f"электровелосипед магазин {city}",
            f"электромотоцикл магазин {city}",
            f"мотосалон {city}",
            f"магазин мототехники {city}",
            f"электросамокат магазин {city}",
        ],
        "uk": [
            f"електровелосипед магазин {city}",
            f"електромотоцикл магазин {city}",
            f"мотосалон {city}",
            f"магазин мотоциклів {city}",
            f"електросамокат магазин {city}",
        ],
        "de": [
            f"Elektrofahrrad Geschäft {city}",
            f"Elektromotorrad Geschäft {city}",
            f"Motorrad Geschäft {city}",
            f"Motorrad Händler {city}",
            f"Elektro scooter Geschäft {city}",
        ],
        "fr": [
            f"Vélo électrique {city}",
            f"Magasin moto électrique {city}",
            f"Concessionnaire moto {city}",
            f"Réparation moto {city}",
            f"Trottinette électrique {city}",
        ],
        "pl": [
            f"Rower elektryczny {city}",
            f"Motocykl elektryczny {city}",
            f"Motocykl sklep {city}",
            f"Dealer motocyklowy {city}",
            f"Hulajnoga elektryczna {city}",
        ],
        "it": [
            f"Bicicletta elettrica {city}",
            f"Motociclo elettrico {city}",
            f"Concessionaria moto {city}",
            f"Officina moto {city}",
            f"Scooter elettrico {city}",
        ],
        "es": [
            f"Bicicleta eléctrica {city}",
            f"Motocicleta eléctrica {city}",
            f"Concesionario moto {city}",
            f"Taller moto {city}",
            f"Scooter eléctrico {city}",
        ],
        "en": [
            f"Electric bicycle shop {city}",
            f"Electric motorcycle shop {city}",
            f"Motorcycle dealer {city}",
            f"Motorcycle repair {city}",
            f"E-bike store {city}",
        ],
    }
    qs = queries.get(lang, queries["en"])
    return [f"https://www.google.com/maps/search/{q.replace(' ', '+')}" for q in qs]

# === 打印所有待搜索的 URL ===
print("="*70)
print("  全球地毯式爬取 — 所有城市 × 5 关键词 = 总 URL 数")
print("="*70)
total_urls = 0
for country, info in COUNTRIES_CITIES.items():
    cities = info["cities"]
    urls = len(cities) * 5
    total_urls += urls
    print(f"  {country:20s}: {len(cities):2d} cities × 5 = {urls:4d} URLs")

print(f"\n★ 总计: {len(COUNTRIES_CITIES)} countries × {total_urls} URLs ★")
print(f"  每个城市深度滚动 extract，预计每城 30-80 店铺")
print(f"  全球目标: {len(COUNTRIES_CITIES)}×50 cities×50 shops ≈ 125,000+ shops")
print(f"\n--- 下一个要爬的城市 ---")

# === 批量生成 URL 给 browser_use ===
BATCH_SIZE = 9  # browser_use 每次最多 9 URL
all_tasks = []
for country, info in COUNTRIES_CITIES.items():
    for city in info["cities"]:
        urls = build_urls(country, city, info["lang"])
        for i, url in enumerate(urls):
            all_tasks.append((country, city, url, i+1))

print(f"\n  共 {len(all_tasks)} 个 URL 待爬取")
print(f"  每次 browser_use 跑 {BATCH_SIZE} 个 URL")
print(f"  需要 {len(all_tasks)//BATCH_SIZE + 1} 轮 browser_use")

# === 生成第一批 URL（当前进度之后的）===
# 输出下一批 9 个 URL 供 browser_use
print("\n" + "="*70)
print("  下一批 9 个 URL（browser_use 直接用）")
print("="*70)
batch_9 = all_tasks[:9]
for i, (country, city, url, qi) in enumerate(batch_9):
    print(f"[{i+1}] {country}/{city} query{qi}")
    print(f"    {url}")
print(f"\n总进度: 1/{len(all_tasks)//BATCH_SIZE + 1} 批次")
