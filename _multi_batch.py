import json, os, sys, random
from batch_runner import load_progress
from keyword_builder import build_queries
from global_countries import COUNTRIES

# Top30 countries to sprint in parallel
COUNTRIES_TO_SPRINT = [
    'United_States', 'Germany', 'Russia', 'France', 'India',
    'United_Kingdom', 'Italy', 'Japan', 'South_Korea', 'Brazil'
]

progress = load_progress()
done = set(progress.get('done_tasks', []))

all_batches = {}
for country in COUNTRIES_TO_SPRINT:
    if country not in COUNTRIES:
        print(f'⚠️ {country} not in COUNTRIES, skipping')
        continue
    info = COUNTRIES[country]
    lang = info.get('lang', 'en')
    cities = info['cities']

    city_urls = {}
    for city in cities:
        queries = build_queries(lang, city, country, max_per_city=24, simple=False)
        pending = [(q, f'https://www.google.com/maps/search/{q.replace(" ","+")}') for q in queries if f'https://www.google.com/maps/search/{q.replace(" ","+")}' not in done]
        if pending:
            city_urls[city] = pending

    if not city_urls:
        print(f'⚠️ {country} has no pending URLs')
        continue

    sorted_cities = sorted(city_urls.items(), key=lambda x: -len(x[1]))
    random.shuffle(sorted_cities)
    selected = []
    for city, urls in sorted_cities:
        if len(selected) >= 5:
            break
        selected.append((country, city, urls[0][0], urls[0][1]))

    batch = [{'country':s[0],'city':s[1],'query':s[2],'url':s[3]} for s in selected]
    all_batches[country] = batch
    json.dump(batch, open(f'_batch_{country}.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)

    # Get current count
    import glob, csv
    try:
        files = glob.glob(f'{country}/*.csv')
        count = sum(len(list(csv.reader(open(f,encoding='utf-8-sig'))))-1 for f in files)
    except:
        count = 0
    print(f'✅ {country} ({lang}): 5 URLs from {len(batch)} cities, current count: {count}')

json.dump(all_batches, open('_all_batches.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
print(f'\n📦 Generated {len(all_batches)} country batches')
