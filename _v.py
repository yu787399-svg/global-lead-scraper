import json
with open(r".\_global_queue.json") as f:
    q = json.load(f)
miami = [x for x in q if x.get('city') == 'Miami']
print(f"Miami URLs: {len(miami)}")
for m in miami[:5]:
    print(f"  query: {m['query'][:60]}")
    print(f"  url: {m['url'][:100]}")
