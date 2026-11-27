import json, os, sys, random, glob, csv
from batch_runner import load_progress
from keyword_builder import build_queries
from global_countries import COUNTRIES

# North Korea batch - all 4 cities
COUNTRIES_TO_SPRINT = ['North_Korea']
progress = load_progress()
done = set(progress.get('done_tasks', []))

for country in COUNTRIES_TO_SPRINT:
    if country not in COUNTRIES:
        print(f'❌ {country} not in COUNTRIES')
        continue
    info = COUNTRIES[country]
    lang = info.get('lang', 'ko')
    cities = info['cities']

    selected = []
    for city in cities:
        queries = build_queries(lang, city, country, max_per_city=24, simple=True)
        # Also try English queries since NK may not have Korean results
        queries_en = build_queries('en', city, country, max_per_city=24, simple=True)
        all_queries = queries + queries_en
        for q in all_queries:
            url = f'https://www.google.com/maps/search/{q.replace(" ","+")}'
            if url not in done and len(selected) < 5:
                selected.append((country, city, q, url))
                break

    batch = [{'country':s[0],'city':s[1],'query':s[2],'url':s[3]} for s in selected]
    json.dump(batch, open(f'_batch_{country}.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
    print(f'✅ {country} ({lang}): {len(selected)} URLs')
    for s in selected:
        print(f'   {s[1]}: {s[2]}')
