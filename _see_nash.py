"""看 NashvillexNashv 实际是什么"""
import json, urllib.parse
with open(r".\_global_queue.json") as f:
    q = json.load(f)
nash = [x for x in q if 'Nashville' in x.get('city','')]
print(f"Nashville: {len(nash)} URLs")
# 看前 10 个的完整 query 和 url
for n in nash[:10]:
    decoded = urllib.parse.unquote(n['url'])
    print(f"  query: {n['query'][:80]}")
    print(f"  url decoded: {decoded[:120]}")
    print()
