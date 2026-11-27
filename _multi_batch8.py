import json, os, sys, random, glob, csv
from batch_runner import load_progress
from keyword_builder import build_queries
from global_countries import COUNTRIES

COUNTRIES_TO_SPRINT = ['United_States', 'Germany', 'United_Kingdom']
progress = load_progress()
done = set(progress.get('done_tasks', []))

for country in COUNTRIES_TO_SPRINT:
    if country not in COUNTRIES:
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

    sorted_cities = sorted(city_urls.items(), key=lambda x: -len(x[1]))
    random.shuffle(sorted_cities)
    selected = []
    for city, urls in sorted_cities:
        if len(selected) >= 5:
            break
        selected.append((country, city, urls[0][0], urls[0][1]))

    batch = [{'country':s[0],'city':s[1],'query':s[2],'url':s[3]} for s in selected]
    json.dump(batch, open(f'_batch_{country}.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
    try:
        files = glob.glob(f'{country}/*.csv')
        count = sum(len(list(csv.reader(open(f,encoding='utf-8-sig'))))-1 for f in files)
    except:
        count = 0
    print(f'✅ {country} ({lang}): 5 URLs, current: {count}')
