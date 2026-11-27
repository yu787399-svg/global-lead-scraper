import json, os, random
from batch_runner import load_progress
from keyword_builder import build_queries
from global_countries import COUNTRIES

# 10 countries, 1 URL each - single URL per browser to minimize cross-contamination
COUNTRIES_10 = [
    'United_States', 'Russia', 'Germany', 'India', 'Spain',
    'Japan', 'France', 'United_Kingdom', 'Italy', 'South_Korea'
]
progress = load_progress()
done = set(progress.get('done_tasks', []))

batches = []
for country in COUNTRIES_10:
    info = COUNTRIES[country]
    lang = info.get('lang', 'en')
    cities = info['cities']
    random.shuffle(cities)

    selected = None
    for city in cities:
        queries = build_queries(lang, city, country, max_per_city=24, simple=False)
        for q in queries:
            url = f'https://www.google.com/maps/search/{q.replace(" ","+")}'
            if url not in done:
                selected = {'country': country, 'city': city, 'query': q, 'url': url}
                break
        if selected:
            break

    if selected:
        batches.append(selected)
        # Save individual batch file
        json.dump([selected], open(f'_batch10_{country}.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
        
        # Get count
        import glob, csv
        try:
            files = glob.glob(f'{country}/*.csv')
            count = sum(len(list(csv.reader(open(f,encoding='utf-8-sig'))))-1 for f in files)
        except:
            count = 0
        print(f'OK {country} ({lang}): {city} - {q[:50]}... | current: {count}')

json.dump(batches, open('_batch10_all.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
print(f'\nTotal: {len(batches)} single-URL batches created')
