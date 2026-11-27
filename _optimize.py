"""关键词优化分析 — 找出最高产的关键词模式"""
import os, json, csv, re
from collections import Counter

BASE = r"."

# ===== 1. 从 CSV 提取实际命中的关键词基 =====
saved_queries = []
for d in os.listdir(BASE):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'): continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if not os.path.exists(csvp): continue
    with open(csvp,'r',encoding='utf-8-sig',errors='replace') as f:
        r = csv.DictReader(f)
        for row in r:
            saved_queries.append(row.get('query',''))

print(f"📊 CSV 总数据: {len(saved_queries):,} 条")

# ===== 2. 分析关键词基（去掉城市名后的核心词）=====
# 城市名通常是 query 最后 1-2 个词
# 方法：从 queue 里提取所有城市
with open(os.path.join(BASE, '_global_queue.json'), 'r', encoding='utf-8') as f:
    queue = json.load(f)

# 提取每个 query 的关键词基
# 先收集所有 city 名和 country
cities = set()
for q in queue:
    cities.add(q.get('city',''))

# 生成常见大城市（单/双词）
BIG_CITIES = [
    'New York', 'Los Angeles', 'Chicago', 'Houston', 'Philadelphia', 'Phoenix', 'San Antonio',
    'San Diego', 'Dallas', 'San Jose', 'Austin', 'Jacksonville', 'San Francisco', 'Seattle',
    'Washington', 'Boston', 'Denver', 'Atlanta', 'Miami', 'Nashville', 'Tampa', 'Portland',
    # 德国
    'Berlin', 'Munich', 'Hamburg', 'Frankfurt', 'Cologne', 'Stuttgart', 'Dusseldorf', 'Dortmund',
    # 英国
    'London', 'Manchester', 'Birmingham', 'Liverpool', 'Leeds', 'Edinburgh', 'Glasgow',
    # 法国
    'Paris', 'Lyon', 'Marseille', 'Toulouse', 'Nice', 'Bordeaux',
    # 日本
    'Tokyo', 'Osaka', 'Kyoto', 'Nagoya', 'Sapporo', 'Fukuoka', 'Kobe', 'Hiroshima', 'Yokohama',
    # 中国香港/台湾
    'Hong Kong', 'Taipei', 'Kaohsiung', 'Taichung',
    # 东南亚
    'Singapore', 'Bangkok', 'Jakarta', 'Kuala Lumpur', 'Manila', 'Ho Chi Minh', 'Vietnam',
    'Yangon', 'Phnom Penh', 'Vientiane',
    # 南亚
    'Mumbai', 'Delhi', 'Bangalore', 'Chennai', 'Kolkata', 'Hyderabad', 'Karachi', 'Lahore', 'Dhaka',
    # 中东
    'Dubai', 'Abu Dhabi', 'Doha', 'Riyadh', 'Jeddah', 'Tehran', 'Istanbul', 'Baghdad',
    'Amman', 'Beirut', 'Makkah', 'Medina',
    # 非洲
    'Cairo', 'Johannesburg', 'Cape Town', 'Lagos', 'Nairobi', 'Dar es Salaam', 'Casablanca',
    'Marrakech', 'Kinshasa', 'Lusaka', 'Maputo', 'Luanda',
    # 拉美
    'Sao Paulo', 'Rio de Janeiro', 'Buenos Aires', 'Mexico City', 'Santiago', 'Lima',
    'Bogota', 'Caracas', 'Panama City', 'San Jose', 'Guatemala City',
    # 其他
    'Toronto', 'Vancouver', 'Montreal', 'Ottawa',
    'Sydney', 'Melbourne', 'Brisbane', 'Perth', 'Auckland', 'Wellington',
    'Moscow', 'St Petersburg', 'Novosibirsk', 'Yekaterinburg',
    'Seoul', 'Pyongyang',
    'Warsaw', 'Krakow', 'Berlin', 'Vienna', 'Prague', 'Budapest', 'Rome', 'Milan',
    'Madrid', 'Barcelona', 'Lisbon', 'Amsterdam', 'Brussels', 'Stockholm', 'Oslo', 'Helsinki',
    'Athens', 'Thessaloniki', 'Sofia', 'Bucharest', 'Belgrade', 'Zagreb', 'Ljubljana', 'Bratislava',
    'Vilnius', 'Riga', 'Tallinn', 'Kyiv', 'Kharkiv', 'Odessa', 'Minsk', 'Almaty', 'Tashkent',
    'Kabul', 'Islamabad', 'Peshawar', 'Kathmandu', 'Colombo', 'Male',
]

def extract_keyword_base(query):
    """从 query 中去掉城市名，提取核心关键词"""
    q = query.strip()
    # 先尝试匹配双词城市
    for city in BIG_CITIES:
        if city.lower() in q.lower():
            idx = q.lower().rfind(city.lower())
            base = q[:idx].strip()
            if base:
                return base
    # 再尝试匹配单词城市
    for city in BIG_CITIES:
        if ' ' not in city:  # 单词城市
            words = q.split()
            if words and words[-1].lower() == city.lower():
                return ' '.join(words[:-1])
    # fallback：去掉最后一个词当城市
    words = q.split()
    if len(words) > 2:
        return ' '.join(words[:-1])
    return q

# 聚合
base_counter = Counter()
for q in saved_queries:
    base = extract_keyword_base(q)
    base_counter[base] += 1

print(f"\n=== 🎯 最高产关键词基 (按命中总数) TOP 60 ===\n")
print(f"{'命中数':>7}  {'关键词基'}")
print("-" * 70)
for base, cnt in base_counter.most_common(60):
    print(f"{cnt:>7}  {base}")

# ===== 3. 当前 queue 里用了哪些关键词基 =====
print(f"\n{'='*70}")
print(f"\n=== 📋 当前 queue 的关键词基覆盖情况 ===\n")
queue_bases = Counter()
for q in queue:
    base = extract_keyword_base(q['query'])
    queue_bases[base] += 1

print(f"关键词基数: {len(queue_bases)}")
print(f"每个关键词平均覆盖: {len(queue)/max(len(queue_bases),1):.0f} 个城市")
print()

# 看看 TOP 20 高产基是否在 queue 里都有
TOP_BASES = [b for b, _ in base_counter.most_common(30)]
missing = [b for b in TOP_BASES if b not in queue_bases]
print(f"TOP 30 高产基中 **不在** queue 里的: {len(missing)} 个")
if missing:
    for m in missing[:10]:
        print(f"  ❌ {m}")

present = [b for b in TOP_BASES if b in queue_bases]
print(f"TOP 30 高产基中 **已在** queue 里的: {len(present)} 个")

# ===== 4. 预估：如果用 TOP 20 高产基 × 全部 54 国 631 城 =====
print(f"\n{'='*70}")
print(f"\n=== 🚀 优化方案 ===\n")

TOP_BASES_20 = [b for b, _ in base_counter.most_common(20)]
print(f"TOP 20 高产关键词基 (每个都已被证明有效):\n")
for i, b in enumerate(TOP_BASES_20):
    cnt = base_counter[b]
    print(f"  {i+1:>2}. {b:<45s} → {cnt:,} 条")

# 算一下：如果只用这 20 个关键词 × 631 城 = 12,620 URL
# 每个 URL 平均命中 ~7.2 家，白名单命中率 77%
estimated_urls = 20 * 631
estimated_per_url = 7.2 * 0.77  # 有效匹配
estimated_total = estimated_urls * estimated_per_url
print(f"\n优化 queue 大小: {estimated_urls:,} URL (vs 当前 317,594)")
print(f"预估产出: ~{estimated_total:,.0f} 条精准数据")
print(f"预估速度提升: {317594/estimated_urls:.1f}x (去掉无效搜索)")
