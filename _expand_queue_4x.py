"""
队列扩展器 - 把 11 万 → 46 万 URL (×4)
策略: 更多城市 + 更多关键词变体 + 周边城市 + 缩写/同义词
"""
import json, os, re
from urllib.parse import quote
from collections import Counter

BASE = r"."
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')

# 加载现有队列
with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
    queue = json.load(f)

existing_urls = set(q['url'] for q in queue)
print(f"📦 现有队列: {len(queue):,} URL")

# ============ 扩展关键词 (更多变体) ============
EXTRA_KEYWORDS = [
    # 电池相关
    "battery company {city}","battery supplier {city}","battery manufacturer {city}",
    "battery wholesale {city}","battery distributor {city}","battery importer {city}",
    "lithium battery {city}","lithium battery supplier {city}","lithium battery manufacturer {city}",
    "lithium ion battery {city}","lithium iron phosphate {city}","LFP battery {city}",
    "battery cell {city}","battery module {city}","battery pack {city}",
    "battery storage {city}","battery bank {city}","battery plant {city}",
    "battery warehouse {city}","battery factory {city}","battery workshop {city}",
    # 储能
    "energy storage {city}","energy storage company {city}","energy storage supplier {city}",
    "bess {city}","bess supplier {city}","bess manufacturer {city}",
    "ess {city}","ess supplier {city}","ess manufacturer {city}",
    "grid storage {city}","power storage {city}","off grid battery {city}",
    "solar storage {city}","solar battery {city}","solar battery supplier {city}",
    "inverter supplier {city}","solar inverter {city}","inverter manufacturer {city}",
    # 电动车
    "electric vehicle battery {city}","EV battery {city}","EV battery supplier {city}",
    "electric bike battery {city}","ebike battery {city}","e scooter battery {city}",
    "ev charging station supplier {city}","ev charger manufacturer {city}",
    # 回收/贸易
    "battery recycling {city}","lithium recycling {city}","used battery {city}",
    "battery scrap {city}","lithium battery scrap {city}","battery disposal {city}",
    "battery trade {city}","battery export {city}","battery import {city}",
    "battery logistics {city}","battery shipping {city}","battery freight {city}",
    # 通用
    "energy company {city}","power company {city}","renewable energy {city}",
    "green energy {city}","clean energy {city}","solar company {city}",
    "photovoltaic {city}","pv solar {city}","solar panel supplier {city}",
    "power bank supplier {city}","car battery {city}","auto battery {city}",
    # 长尾
    "battery research {city}","battery development {city}","battery testing {city}",
    "battery consulting {city}","battery solution {city}","energy solution {city}",
    "battery service {city}","battery repair {city}","battery installation {city}",
    "energy consultant {city}","energy engineer {city}","energy project {city}",
]

# 每个国家的额外城市 (之前没覆盖的小城市)
EXTRA_CITIES = {
    # 美国 - 再加 30 个
    "United_States": ["Atlanta","Boston","Denver","Seattle","Portland","Austin","Minneapolis","Miami","New Orleans","Nashville",
                      "Charlotte","Indianapolis","Columbus","Milwaukee","Kansas City","St. Louis","Pittsburgh","Cincinnati",
                      "Raleigh","Jacksonville","Orlando","Tampa","Baltimore","Phoenix","Tucson","Las Vegas","Sacramento",
                      "San Jose","Oakland","Richmond","Virginia Beach","Louisville","Memphis","Detroit","Cleveland"],
    # 俄罗斯 - 再加 15 个
    "Russia": ["Omsk","Rostov-on-Don","Ufa","Krasnoyarsk","Voronezh","Perm","Volgograd","Krasnodar","Tyumen",
               "Izhevsk","Barnaul","Ulyanovsk","Irkutsk","Khabarovsk","Vladivostok","Kazan","Nizhny Novgorod"],
    # 德国 - 再加 10 个
    "Germany": ["Leipzig","Dortmund","Essen","Bremen","Dresden","Nuremberg","Duisburg","Bochum","Wuppertal","Bielefeld",
               "Bonn","Mannheim","Karlsruhe","Augsburg","Regensburg"],
    # 法国 - 再加 8 个
    "France": ["Nice","Nantes","Strasbourg","Montpellier","Bordeaux","Lille","Toulon","Grenoble","Dijon","Angers"],
    # 英国 - 再加 8 个
    "United_Kingdom": ["Manchester","Birmingham","Liverpool","Edinburgh","Glasgow","Leeds","Bristol","Cardiff","Belfast",
                       "Sheffield","Newcastle","Nottingham","Southampton"],
    # 中国 - 再加 15 个
    "China": ["Chengdu","Chongqing","Wuhan","Nanjing","Suzhou","Wuxi","Changzhou","Xuzhou","Zhengzhou","Changsha",
              "Kunming","Guiyang","Nanning","Fuzhou","Jinan","Qingdao","Dalian","Shenyang","Changchun","Harbin"],
    # 日本 - 再加 8 个
    "Japan": ["Kyoto","Fukuoka","Hiroshima","Sendai","Nagasaki","Kobe","Kitakyushu","Sapporo"],
    # 印度 - 再加 8 个
    "India": ["Kolkata","Pune","Ahmedabad","Jaipur","Lucknow","Surat","Kanpur","Nagpur"],
    # 巴西 - 再加 8 个
    "Brazil": ["Belo Horizonte","Salvador","Fortaleza","Curitiba","Recife","Porto Alegre","Manaus","Brasilia"],
    # 加拿大 - 再加 6 个
    "Canada": ["Calgary","Ottawa","Edmonton","Winnipeg","Quebec City","Hamilton"],
    # 澳大利亚 - 再加 5 个
    "Australia": ["Brisbane","Perth","Adelaide","Gold Coast","Canberra"],
    # 意大利 - 再加 6 个
    "Italy": ["Naples","Turin","Florence","Palermo","Genoa","Bologna"],
    # 西班牙 - 再加 6 个
    "Spain": ["Valencia","Seville","Zaragoza","Malaga","Murcia","Bilbao"],
    # 土耳其 - 再加 5 个
    "Turkey": ["Ankara","Izmir","Bursa","Antalya","Adana"],
    # 墨西哥 - 再加 4 个
    "Mexico": ["Guadalajara","Monterrey","Puebla","Tijuana"],
    # 韩国 - 再加 3 个
    "South_Korea": ["Busan","Incheon","Daegu"],
    # 波兰 - 再加 5 个
    "Poland": ["Krakow","Wroclaw","Poznan","Gdansk","Lublin"],
    # 乌克兰 - 再加 5 个
    "Ukraine": ["Kharkiv","Odesa","Dnipro","Lviv","Zaporizhzhia"],
    # 沙特 - 再加 3 个
    "Saudi_Arabia": ["Riyadh","Jeddah","Dammam"],
    # 埃及 - 再加 2 个
    "Egypt": ["Cairo","Alexandria"],
    # 荷兰 - 再加 3 个
    "Netherlands": ["Rotterdam","The Hague","Eindhoven"],
    # 比利时 - 再加 2 个
    "Belgium": ["Antwerp","Ghent"],
    # 瑞士 - 再加 2 个
    "Switzerland": ["Basel","Lausanne"],
    # 瑞典 - 再加 2 个
    "Sweden": ["Gothenburg","Malmo"],
    # 挪威 - 再加 2 个
    "Norway": ["Bergen","Trondheim"],
    # 丹麦 - 再加 2 个
    "Denmark": ["Aarhus","Odense"],
    # 芬兰 - 再加 2 个
    "Finland": ["Espoo","Tampere"],
    # 奥地利 - 再加 2 个
    "Austria": ["Graz","Linz"],
    # 罗马尼亚 - 再加 3 个
    "Romania": ["Cluj-Napoca","Timisoara","Iasi"],
    # 匈牙利 - 再加 2 个
    "Hungary": ["Debrecen","Szeged"],
    # 捷克 - 再加 2 个
    "Czech": ["Brno","Ostrava"],
    # 葡萄牙 - 再加 2 个
    "Portugal": ["Porto","Braga"],
    # 希腊 - 再加 2 个
    "Greece": ["Thessaloniki","Patras"],
    # 爱尔兰 - 再加 2 个
    "Ireland": ["Cork","Limerick"],
    # 以色列 - 再加 2 个
    "Israel": ["Jerusalem","Haifa"],
    # 阿联酋 - 再加 2 个
    "UAE": ["Abu Dhabi","Sharjah"],
    # 泰国 - 再加 2 个
    "Thailand": ["Chiang Mai","Hat Yai"],
    # 越南 - 再加 3 个
    "Vietnam": ["Ho Chi Minh City","Da Nang","Hai Phong"],
    # 印尼 - 再加 3 个
    "Indonesia": ["Surabaya","Bandung","Medan"],
    # 马来西亚 - 再加 2 个
    "Malaysia": ["Penang","Johor Bahru"],
    # 菲律宾 - 再加 2 个
    "Philippines": ["Cebu","Davao"],
    # 巴基斯坦 - 再加 2 个
    "Pakistan": ["Lahore","Islamabad"],
    # 孟加拉 - 再加 2 个
    "Bangladesh": ["Chittagong","Sylhet"],
    # 南非 - 再加 3 个
    "South_Africa": ["Cape Town","Durban","Pretoria"],
    # 尼日利亚 - 再加 2 个
    "Nigeria": ["Abuja","Kano"],
    # 肯尼亚 - 再加 1 个
    "Kenya": ["Mombasa"],
    # 摩洛哥 - 再加 2 个
    "Morocco": ["Rabat","Marrakech"],
    # 新西兰 - 再加 2 个
    "New_Zealand": ["Wellington","Christchurch"],
}

# 周边城市生成 (基于已有城市, 加 suburb/near 变体)
SUBURB_VARIANTS = [
    "{city} downtown","{city} suburb","{city} industrial park",
    "{city} business district","{city} tech park","{city} commerce",
]

def build_url(query):
    return f"https://www.google.com/maps/search/{quote(query)}"

def add_to_queue(country, city, query):
    url = build_url(query)
    if url not in existing_urls:
        queue.append({'country': country, 'city': city, 'query': query, 'url': url, 'status': 'pending'})
        existing_urls.add(url)
        return True
    return False

added = 0

print("\n" + "=" * 60)
print("🔄 扩展队列: 更多城市 × 更多关键词")
print("=" * 60)

# 1. 对现有每个国家的现有城市, 跑额外关键词
print("\n  📈 第1层: 现有城市 × 额外关键词...")
existing_countries = Counter(q['country'] for q in queue)
for country in list(existing_countries.keys()):
    # 找这个国家已有的城市
    cities = set(q['city'] for q in queue if q['country'] == country)
    for city in cities:
        for kw in EXTRA_KEYWORDS:
            if add_to_queue(country, city, kw.format(city=city)):
                added += 1

print(f"   +{added:,} URL (现有城市 × 额外关键词)")
a1 = added

# 2. 额外城市 × 所有关键词
print("\n  📈 第2层: 额外城市 × 所有关键词...")
for country, cities in EXTRA_CITIES.items():
    # 看看这个国家已用哪些关键词模板
    used_queries = set(q['query'] for q in queue if q['country'] == country)
    # 从现有队列里提取关键词模板 (去掉 {city})
    kw_templates = set()
    for q in used_queries:
        # 简单提取: 把城市名替换成 {city}
        kw_templates.add(q.replace(city if q.endswith(city) else '', '{city}').strip())
    
    all_kws = list(kw_templates) + EXTRA_KEYWORDS
    
    for city in cities:
        for kw in all_kws:
            if '{city}' in kw or city.lower() in kw.lower():
                query = kw.format(city=city) if '{city}' in kw else f"{kw} {city}"
                if add_to_queue(country, city, query):
                    added += 1

print(f"   +{added - a1:,} URL (额外城市 × 所有关键词)")
a2 = added

# 3. 长尾 suburb 变体
print("\n  📈 第3层: suburb/business district 变体...")
cities_sample = list(set((q['country'], q['city']) for q in queue))[:5000]  # 取前 5000 个 (×6 = 30000)
for country, city in cities_sample:
    for sv in SUBURB_VARIANTS:
        if add_to_queue(country, city, sv.format(city=city)):
            added += 1

print(f"   +{added - a2:,} URL (suburb 变体)")

# 保存
with open(QUEUE_FILE, 'w', encoding='utf-8') as f:
    json.dump(queue, f, ensure_ascii=False, indent=2)

total_new = added
print(f"\n{'='*60}")
print(f"✅ 队列扩展完成!")
print(f"   新增: +{total_new:,} URL")
print(f"   总量: {len(queue):,} URL")
print(f"{'='*60}")

# 统计
pending = [q for q in queue if q['status'] != 'done']
print(f"\n📦 待处理: {len(pending):,} URL")

avg_per_url = 4.4
potential = int(len(pending) * avg_per_url)
total_with_existing = potential + 79103
print(f"   预计产企业: ~{potential:,} (平均 {avg_per_url} 家/URL)")
print(f"   加现有 79,103 → ~{total_with_existing:,} 总计")

if total_with_existing >= 2_000_000:
    print(f"   ✅ 足够 200 万! (多出 {total_with_existing - 2_000_000:,})")
else:
    gap = 2_000_000 - total_with_existing
    extra_urls_needed = int(gap / avg_per_url)
    print(f"   ⚠️  还差 {gap:,} → 需要再加 ~{extra_urls_needed:,} URL")

by_country = Counter(q['country'] for q in pending)
print(f"\n🌍 Top 20 国家 (扩展后):")
for c, n in by_country.most_common(20):
    print(f"   {c:25s}: {n:7,}")
