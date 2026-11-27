"""生成新关键词 URL 追加到 queue"""
import json, os

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')

with open(QUEUE, 'r', encoding='utf-8') as f:
    queue = json.load(f)

# 贸易城市（全球主要批发市场城市）
TRADE_CITIES = [
    # 中国贸易中心 (用户说排除中国，但用英文搜索中国城市看看)
    # 不对，用户排除中国，跳过
    # 东南亚
    ('Singapore', 'Singapore'), ('Kuala Lumpur', 'Malaysia'), ('Johor Bahru', 'Malaysia'),
    ('Jakarta', 'Indonesia'), ('Surabaya', 'Indonesia'), ('Bandung', 'Indonesia'),
    ('Manila', 'Philippines'), ('Cebu', 'Philippines'), ('Davao', 'Philippines'),
    ('Bangkok', 'Thailand'), ('Hat Yai', 'Thailand'), ('Chiang Mai', 'Thailand'),
    ('Ho Chi Minh', 'Vietnam'), ('Hanoi', 'Vietnam'), ('Da Nang', 'Vietnam'),
    # 印度/南亚
    ('Mumbai', 'India'), ('Delhi', 'India'), ('Bangalore', 'India'), ('Chennai', 'India'),
    ('Kolkata', 'India'), ('Hyderabad', 'India'), ('Ahmedabad', 'India'), ('Pune', 'India'),
    ('Karachi', 'Pakistan'), ('Lahore', 'Pakistan'), ('Islamabad', 'Pakistan'),
    ('Dhaka', 'Bangladesh'), ('Chittagong', 'Bangladesh'),
    ('Kathmandu', 'Nepal'), ('Colombo', 'Sri Lanka'),
    # 中东
    ('Dubai', 'UAE'), ('Abu Dhabi', 'UAE'), ('Sharjah', 'UAE'),
    ('Doha', 'Qatar'), ('Riyadh', 'Saudi Arabia'), ('Jeddah', 'Saudi Arabia'),
    ('Tehran', 'Iran'), ('Istanbul', 'Turkey'),
    # 欧洲
    ('Hamburg', 'Germany'), ('Rotterdam', 'Netherlands'), ('Antwerp', 'Belgium'),
    ('Marseille', 'France'), ('Barcelona', 'Spain'), ('Genoa', 'Italy'),
    ('Piraeus', 'Greece'), ('Klaipeda', 'Lithuania'),
    ('London', 'United Kingdom'), ('Manchester', 'United Kingdom'),
    # 北美
    ('Los Angeles', 'United States'), ('New York', 'United States'), ('Miami', 'United States'),
    ('Houston', 'United States'), ('Chicago', 'United States'),
    ('Vancouver', 'Canada'), ('Toronto', 'Canada'),
    # 南美
    ('Sao Paulo', 'Brazil'), ('Rio de Janeiro', 'Brazil'), ('Santos', 'Brazil'),
    ('Buenos Aires', 'Argentina'), ('Lima', 'Peru'), ('Callao', 'Peru'),
    # 非洲
    ('Johannesburg', 'South Africa'), ('Cape Town', 'South Africa'), ('Durban', 'South Africa'),
    ('Lagos', 'Nigeria'), ('Nairobi', 'Kenya'), ('Mombasa', 'Kenya'),
    ('Cairo', 'Egypt'), ('Alexandria', 'Egypt'),
    # 大洋洲
    ('Sydney', 'Australia'), ('Melbourne', 'Australia'), ('Brisbane', 'Australia'),
]

# 新增关键词（批发市场 + 贸易公司 + 储能/电动车）
NEW_KEYWORDS = [
    # 批发市场电动车
    'wholesale electric vehicle',
    'wholesale ebike',
    'wholesale electric scooter',
    'electric vehicle market',
    'ebike market',
    # 贸易公司 + 电动车
    'electric vehicle trade company',
    'ev trading company',
    'ebike trading company',
    'electric vehicle importer exporter',
    'ev import export',
    # 贸易公司 + 储能
    'energy storage trade company',
    'battery storage trading',
    'residential storage importer',
    'home energy storage distributor',
    # 贸易公司 + 电池
    'lithium battery trade',
    'battery cell importer',
    'battery module distributor',
    # 太阳能贸易
    'solar panel trade company',
    'solar inverter importer',
    'photovoltaic distributor',
    # 中英文贸易
    '贸易公司 电动车',
    '国际贸易 储能',
    '进出口公司 电池',
    '批发 电动车',
    '批发市场 电摩',
]

existing_urls = {q['url'] for q in queue}
added = 0

for city, country in TRADE_CITIES:
    for kw in NEW_KEYWORDS:
        # 构造 Google Maps URL
        query = f"{kw} {city}"
        url = f"https://www.google.com/maps/search/?api=1&query={query.replace(' ', '+')}"
        
        if url not in existing_urls:
            queue.append({
                'country': country.replace(' ', '_'),
                'city': city,
                'query': query,
                'url': url,
                'source': 'trade_cities_v2'
            })
            existing_urls.add(url)
            added += 1

# 保存
with open(QUEUE, 'w', encoding='utf-8') as f:
    json.dump(queue, f, ensure_ascii=False)

print(f"✅ 新增 {added:,} URL")
print(f"总 queue: {len(queue):,} URL")
print()
print("新增的关键词（批发市场 + 贸易城市）:")
for kw in NEW_KEYWORDS:
    cnt = len([q for q in queue if kw.lower() in q['query'].lower()])
    print(f"  {cnt:>4}  {kw}")
print()
print(f"覆盖 {len(TRADE_CITIES)} 个贸易城市")
print(f"爬虫会自动接着爬！")
