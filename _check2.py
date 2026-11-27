import json, urllib.parse
with open(r".\_global_queue.json") as f:
    q = json.load(f)

# 找 United_States Miami 相关的
miami = [x for x in q if 'Miami' in x.get('city','') and x.get('country') == 'United_States']
print(f"Miami URLs: {len(miami):,}")
for m in miami[:5]:
    decoded = urllib.parse.unquote(m['url'])
    print(f"  city={m['city']} | query={m['query'][:50]}")
    print(f"    url: {decoded[:120]}")
    print()
