import json, urllib.parse
with open(r".\_global_queue.json") as f:
    q = json.load(f)
nash = [x for x in q if 'Nashville' in x.get('city','')]
print(f"Nashville: {len(nash)}")
for n in nash[:5]:
    d = urllib.parse.unquote(n['url'])
    print("  query=" + n['query'][:80])
    print("  url=" + d[:120])
