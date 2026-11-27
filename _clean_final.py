"""彻底清除瞎拼 URL"""
import json, os, re

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')
DONE = os.path.join(BASE, '_scraped_urls.json')

with open(QUEUE, 'r', encoding='utf-8') as f:
    q = json.load(f)

# 检查 URL 里 %20 解码后是不是真的有空格 (正常 query 应该有空格)
import urllib.parse

normal = []
weird = []

for item in q:
    url = item['url']
    if '/search/' not in url:
        weird.append(item)
        continue
    
    # 解码 search 部分
    search_part = url.split('/search/')[1]
    decoded = urllib.parse.unquote(search_part)
    
    # 正常的应该有空格
    if ' ' in decoded:
        normal.append(item)
    else:
        weird.append(item)

print(f"原 queue: {len(q):,}")
print(f"✅ 正常 (有空格): {len(normal):,}")
print(f"❌ 瞎拼 (无空格): {len(weird):,}")

# 瞎拼例子
for w in weird[:5]:
    decoded = urllib.parse.unquote(w['url'].split('/search/')[1])
    print(f"  WEIRD: query={w['query'][:50]} | decoded={decoded[:60]}")

# 保存干净的 queue
with open(QUEUE, 'w', encoding='utf-8') as f:
    json.dump(normal, f, ensure_ascii=False)
print(f"\n✅ 已保存: {len(normal):,}")

# 清洗 done
good_urls = {item['url'] for item in normal}
with open(DONE, 'r', encoding='utf-8') as f:
    done = set(json.load(f))
new_done = done & good_urls
print(f"Done: {len(done):,} → {len(new_done):,} (恢复 {len(done)-len(new_done):,})")
with open(DONE, 'w', encoding='utf-8') as f:
    json.dump(list(new_done), f)

from collections import Counter
pending = [x for x in normal if x['url'] not in new_done and x.get('country','') not in {'China','China_Import'}]
print(f"\n=== 最终 ===")
print(f"总 queue: {len(normal):,}")
print(f"待处理: {len(pending):,}")
print(f"预估数据 ({len(pending):,} × 5) = {len(pending)*5:,}")

cnt = Counter(x['country'] for x in pending)
for c, n in cnt.most_common(15):
    print(f"  {c}: {n:,}")
