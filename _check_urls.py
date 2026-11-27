import json, re
with open(r".\_global_queue.json") as f:
    q = json.load(f)

weird = []
for item in q:
    url = item['url']
    if 'search/' not in url: continue
    search_part = url.split('search/')[1]
    # 没有空格 (%20) 且没有 unicode
    if '%20' not in search_part and '%E' not in search_part:
        weird.append(item)

print(f"无空格的 ASCII URL: {len(weird):,}")
for w in weird[:10]:
    u = w['url']
    print(f"  {w['country']}/{w['city']}: {w['query'][:40]} | {u.split('search/')[1][:80]}")

# 好 URL 重新统计
good = []
for x in q:
    if 'search/' not in x['url']: continue
    sp = x['url'].split('search/')[1]
    if '%20' in sp: good.append(x)
print(f"\n好 URL (有空格): {len(good):,}")
