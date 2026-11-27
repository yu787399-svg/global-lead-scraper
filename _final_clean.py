"""终极清洗 — 狠一点"""
import json, os, re, sys
sys.stdout.reconfigure(encoding='utf-8')

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')
DONE = os.path.join(BASE, '_scraped_urls.json')

with open(QUEUE, 'r', encoding='utf-8') as f:
    q = json.load(f)

# 严格关键词 — 用 \b 词边界
GOOD = [
    'battery', 'energy', 'storage', 'electric', 'electrical',
    'ev', 'ebike', 'e-bike', 'electric bike', 'emotor', 'e-motor',
    'warehouse', 'wholesale', 'supplier', 'manufacturer', 'factory',
    'importer', 'import', 'export', 'distributor', 'distribution',
    'power', 'lithium', 'li-ion', 'recycling', 'rechargeable',
    'solar', 'backup', 'inverter', 'charger', 'charging',
    'motor', 'cycle', 'scooter',
    '储能', '电池', '电动', '批发', '仓库', '进口', '制造',
    '電池', '儲能', '倉庫', '批發', '進口', '製造', '電動',
    'バッテリー', '蓄電', '倉庫', '輸入', '製造', '電動',
    '배터리', '에너지', '저장', '창고', '도매', '수입', '전기',
]

# 瞎拼检测
def is_weird(query):
    if len(query) > 80: return True  # 太长
    # 同一个词重复 3+ 次
    words = query.lower().split()
    for w in set(words):
        if len(w) > 4 and words.count(w) >= 3:
            return True
    # 检查连续相同 city 名
    for city in ['Nashville', 'Miami', 'New York', 'Los Angeles', 'London', 'Berlin', 'Tokyo', 'Paris']:
        if city.lower() in query.lower() and query.lower().count(city.lower()) >= 2:
            # 检查是不是正常使用 (应该有空格分隔的关键词)
            pass  # 不直接过滤
    return False

# 检查是否有好关键词 (词边界)
def has_good_kw(query):
    ql = query.lower()
    for kw in GOOD:
        if ' ' in kw:  # 多词短语
            if kw.lower() in ql:
                return True
        else:  # 单词用词边界
            if re.search(r'\b' + re.escape(kw.lower()) + r'\b', ql):
                return True
    return False

good = []
bad = 0
weird_count = 0

for item in q:
    qq = item.get('query', '')
    if is_weird(qq):
        weird_count += 1
        bad += 1
        continue
    if not has_good_kw(qq):
        bad += 1
        continue
    good.append(item)

print(f"原 queue: {len(q):,}")
print(f"weird (长/重复): {weird_count:,}")
print(f"无关键词: {bad - weird_count:,}")
print(f"✅ 保留: {len(good):,}")

# 保存
with open(QUEUE, 'w', encoding='utf-8') as f:
    json.dump(good, f, ensure_ascii=False)
print(f"已保存 _global_queue.json")

# 清洗 done
good_urls = {item['url'] for item in good}
with open(DONE, 'r', encoding='utf-8') as f:
    old_done = set(json.load(f))
new_done = old_done & good_urls
print(f"Done: {len(old_done):,} → {len(new_done):,}")
with open(DONE, 'w', encoding='utf-8') as f:
    json.dump(list(new_done), f)

exc = {'China', 'China_Import'}
pending = [x for x in good if x['url'] not in new_done and x.get('country','') not in exc]
print(f"\n待处理: {len(pending):,}")
print(f"预估: {len(pending)*5:,} 家企业")
