import json
with open(r".\_global_queue.json") as f:
    q = json.load(f)

# 找瞎拼的
weird = [x for x in q if 'NashvillebNashville' in x.get('query','') or 'MiamibMiami' in x.get('query','')]
print(f"瞎拼 Nashville/Miami: {len(weird)}")
for w in weird[:3]:
    print("  query=" + w['query'][:80])
    print("  city=" + w.get('city',''))
    print("  country=" + w.get('country',''))

# 找所有 query 里没有空格的
no_space = [x for x in q if ' ' not in x.get('query','')]
print(f"\nquery 无空格: {len(no_space):,}")
for w in no_space[:5]:
    print("  " + w['query'][:80])
