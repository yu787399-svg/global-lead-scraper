"""
深度冲刺批次生成器
用法: python _deep_next.py <国家名>
从指定国家的不同城市各取1个未完成URL，组成5-URL批次
使用完整24查询模式（非simple），因为大国Google Maps覆盖丰富
"""
import json, os, sys, random
from batch_runner import load_progress
from keyword_builder import build_queries
from global_countries import COUNTRIES

if len(sys.argv) < 2:
    print('用法: python _deep_next.py <国家名>')
    print('示例: python _deep_next.py United_States')
    sys.exit(1)

country = sys.argv[1]
if country not in COUNTRIES:
    print(f'错误: 国家 {country} 不存在于COUNTRIES')
    sys.exit(1)

info = COUNTRIES[country]
lang = info.get('lang', 'en')
cities = info['cities']
progress = load_progress()
done = set(progress.get('done_tasks', []))

# 查找该国已完成的城市URL数，优先选择未充分探索的城市
city_urls = {}  # city -> list of (query, url)
for city in cities:
    queries = build_queries(lang, city, country, max_per_city=24, simple=False)
    pending = []
    for q in queries:
        url = f'https://www.google.com/maps/search/{q.replace(" ","+")}'
        if url not in done:
            pending.append((q, url))
    if pending:
        city_urls[city] = pending

if not city_urls:
    print(f'警告: {country} 所有URL已完成!')
    sys.exit(0)

# 优先选择剩余URL多的城市（未充分探索）
sorted_cities = sorted(city_urls.items(), key=lambda x: -len(x[1]))
random.shuffle(sorted_cities)  # 在剩余量相近的城市间随机

# 从不同城市各取1个URL
selected = []
for city, urls in sorted_cities:
    if len(selected) >= 5:
        break
    q, url = urls[0]  # 取该城市第一个未完成URL
    selected.append((country, city, q, url))

print(f'深度冲刺: {country} ({lang})')
print(f'可用城市: {len(city_urls)}/{len(cities)}, 总待处理URL: {sum(len(v) for v in city_urls.values())}')
print(f'本批选中 {len(selected)} 个URL（来自 {len(set(s[1] for s in selected))} 个不同城市）:')
for i, (c, city, q, url) in enumerate(selected):
    print(f'URL{i+1}: {city} | {q}')
    print(f'         {url}')

json.dump([{'country':s[0],'city':s[1],'query':s[2],'url':s[3]} for s in selected],
          open('_mini_batch.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
