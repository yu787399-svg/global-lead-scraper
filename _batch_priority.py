import json, os, random
from batch_runner import load_progress
from keyword_builder import build_queries
from global_countries import COUNTRIES

# Focus: US (3 URLs for 1000 milestone) + Russia (1) + Germany (1) = 5 parallel
# Use high-yield dimensions: EV charging stations + energy storage
COUNTRIES_PRIORITY = [
    ('United_States', 3),  # priority: hit 1000
    ('Russia', 1),
    ('Germany', 1),
]
progress = load_progress()
done = set(progress.get('done_tasks', []))

all_batches = []
for country, num_urls in COUNTRIES_PRIORITY:
    info = COUNTRIES[country]
    lang = info.get('lang', 'en')
    cities = info['cities']
    random.shuffle(cities)

    selected = []
    for city in cities:
        if len(selected) >= num_urls:
            break
        # Get all pending queries for this city
        queries = build_queries(lang, city, country, max_per_city=24, simple=False)
        # Prioritize high-yield dimensions
        priority_keywords = ['charging', 'storage', 'solar', 'battery', 'wholesale', 'dealer', 'manufacturer']
        priority_queries = []
        other_queries = []
        for q in queries:
            if any(kw in q.lower() for kw in priority_keywords):
                priority_queries.append(q)
            else:
                other_queries.append(q)
        # Try priority first, then others
        for q in priority_queries + other_queries:
            url = f'https://www.google.com/maps/search/{q.replace(" ","+")}'
            if url not in done and all(s[3] != url for s in selected):
                selected.append((country, city, q, url))
                break

    for s in selected:
        batch = {'country': s[0], 'city': s[1], 'query': s[2], 'url': s[3]}
        all_batches.append(batch)
        json.dump([batch], open(f'_batch_p_{s[0]}_{len(all_batches)}.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)

    import glob, csv
    try:
        files = glob.glob(f'{country}/*.csv')
        count = sum(len(list(csv.reader(open(f,encoding='utf-8-sig'))))-1 for f in files)
    except:
        count = 0
    print(f'OK {country}: {len(selected)} URLs | current: {count}')
    for s in selected:
        print(f'   {s[1]}: {s[2][:60]}')

json.dump(all_batches, open('_batch_priority_all.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
print(f'\nTotal: {len(all_batches)} priority single-URL batches')
