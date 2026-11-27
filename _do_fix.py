import json, os, sys
from collections import Counter

BASE = r"."
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')
DONE_FILE = os.path.join(BASE, '_scraped_urls.json')

sys.stdout.reconfigure(encoding='utf-8')

GOOD_KEYWORDS = [
    'battery', 'energy', 'storage', 'electric', 'electrical',
    'ev', 'ebike', 'e-bike', 'electric bike', 'motor', 'e-motor',
    'warehouse', 'wholesale', 'supplier', 'manufacturer', 'factory',
    'importer', 'import', 'export', 'distributor', 'supply',
    'power', 'lithium', 'li-ion', 'recycling', 'rechargeable',
    'solar', 'backup', 'inverter', 'charger', 'charging',
]

def is_good_query(query):
    q_lower = query.lower()
    for kw in GOOD_KEYWORDS:
        if kw.lower() in q_lower:
            return True
    return False

print("Loading queue...")
with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
    old_queue = json.load(f)
print(f"  Raw queue: {len(old_queue):,}")

# 先解码 URL 检查 query
good_queue = []
bad_count = 0
for item in old_queue:
    q = item.get('query', '')
    if is_good_query(q):
        good_queue.append(item)
    else:
        bad_count += 1

print(f"  Good (has kw): {len(good_queue):,}")
print(f"  Bad (no kw): {bad_count:,}")

# 看几个坏的例子
bad_examples = []
for item in old_queue:
    q = item.get('query', '')
    if not is_good_query(q) and len(bad_examples) < 10:
        bad_examples.append(q[:60])
for b in bad_examples:
    print(f"  BAD example: {b}")

# 去重
seen_urls = set()
dedup_queue = []
for item in good_queue:
    if item['url'] not in seen_urls:
        dedup_queue.append(item)
        seen_urls.add(item['url'])
print(f"  Dedup: {len(dedup_queue):,}")

# 保存
with open(QUEUE_FILE, 'w', encoding='utf-8') as f:
    json.dump(dedup_queue, f, ensure_ascii=False)
print(f"Saved _global_queue.json: {len(dedup_queue):,}")

# 清洗 done
good_urls = {item['url'] for item in dedup_queue}
if os.path.exists(DONE_FILE):
    with open(DONE_FILE, 'r', encoding='utf-8') as f:
        old_done = set(json.load(f))
    new_done = old_done & good_urls
    print(f"\nDone file: {len(old_done):,} -> {len(new_done):,}")
    with open(DONE_FILE, 'w', encoding='utf-8') as f:
        json.dump(list(new_done), f)

# 统计
pending = [q for q in dedup_queue if q['url'] not in (new_done if os.path.exists(DONE_FILE) else set())]
print(f"\n=== FINAL ===")
print(f"Total queue: {len(dedup_queue):,}")
print(f"Done: {len(new_done if os.path.exists(DONE_FILE) else 0):,}")
print(f"PENDING: {len(pending):,}")
print(f"Est data ({len(pending):,} × 5) = {len(pending)*5:,}")

# 国家分布
cnt = Counter(q['country'] for q in pending)
for c, n in cnt.most_common(15):
    print(f"  {c}: {n:,}")
