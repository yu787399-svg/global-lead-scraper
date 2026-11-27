import json, os, random
from batch_runner import load_progress
from keyword_builder import build_queries
from global_countries import COUNTRIES

progress = load_progress()
done = set(progress.get('done_tasks', []))

# Find countries that already have data folders
data_dir = '.'
countries_with_data = set()
for d in os.listdir(data_dir):
    if os.path.isdir(os.path.join(data_dir, d)) and not d.startswith('_') and d not in ('__pycache__',):
        csvs = [f for f in os.listdir(os.path.join(data_dir, d)) if f.endswith('.csv')]
        if csvs:
            countries_with_data.add(d)

# Language map
LANG_MAP = {
    'United_States':'en','Germany':'de','France':'fr','United_Kingdom':'en',
    'Spain':'es','Italy':'it','Russia':'ru','Brazil':'pt','Mexico':'es',
    'Canada':'en','Australia':'en','South_Korea':'ko','Japan':'ja',
    'India':'hi','Turkey':'tr','Thailand':'th','Vietnam':'vi','Indonesia':'id',
    'Saudi_Arabia':'ar','South_Africa':'en','Nigeria':'en','Egypt':'ar',
    'Morocco':'ar','Poland':'pl','Netherlands':'nl','Malaysia':'ms',
    'Philippines':'en','Argentina':'es'
}

pending_new = []  # countries with NO data yet
pending_existing = []  # countries already have data

for country, info in COUNTRIES.items():
    lang = info.get('lang', LANG_MAP.get(country, 'en'))
    cities = info['cities'][:3]  # only first 3 cities for breadth
    # 小国家/无数据国家用simple模式（简单查询），已有数据国家用完整模式
    is_new = country not in countries_with_data
    simple_mode = is_new  # 新国家默认用简单查询，复杂多词在小国几乎0结果
    country_urls = []
    for city in cities:
        queries = build_queries(lang, city, country, max_per_city=4, simple=simple_mode)
        for q in queries[:4]:
            url = f'https://www.google.com/maps/search/{q.replace(" ","+")}'
            if url not in done:
                country_urls.append((country, city, q, url))
    if country_urls:
        if is_new:
            pending_new.extend(country_urls)
        else:
            pending_existing.extend(country_urls)

# Prioritize: all new countries first (breadth), then existing
random.shuffle(pending_new)
random.shuffle(pending_existing)
pending = pending_new + pending_existing

# Pick 5 URLs from different countries
selected = []
countries_used = set()
for item in pending:
    if item[0] not in countries_used:
        selected.append(item)
        countries_used.add(item[0])
    if len(selected) >= 5:
        break

print(f'新国家URL池: {len(pending_new)}, 已有数据国家URL池: {len(pending_existing)}')
print(f'本批选中 {len(selected)} 个URL（来自 {len(countries_used)} 个国家）:')
for i, (c, city, q, url) in enumerate(selected):
    print(f'URL{i+1}: {c}/{city} | {url}')
    
json.dump([{'country':s[0],'city':s[1],'query':s[2],'url':s[3]} for s in selected], 
          open('_mini_batch.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
