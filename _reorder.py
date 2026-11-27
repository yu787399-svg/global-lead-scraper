"""
重排 queue：贸易城市 URL 放最前面（优先爬）
其他 URL 排后面
"""
import json, os

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')
DONE = os.path.join(BASE, '_scraped_urls.json')

with open(QUEUE, 'r', encoding='utf-8') as f:
    queue = json.load(f)

# 贸易城市识别关键词（query 里含这些的都是新加的贸易城市 URL）
TRADE_MARKERS = [
    'trade company', 'trading company', 'trade', 'import export',
    'wholesale electric', 'wholesale ebike', 'wholesale electric scooter',
    'electric vehicle market', 'ebike market',
    'importer exporter', 'importer', 'exporter',
    '贸易', '批发', '进出口',
]

# 分两组
trade = []
normal = []

for q in queue:
    is_trade = any(m.lower() in q['query'].lower() for m in TRADE_MARKERS)
    if is_trade:
        trade.append(q)
    else:
        normal.append(q)

# 贸易城市放前，其他放后
reordered = trade + normal

# 重置已爬
with open(DONE, 'w', encoding='utf-8') as f:
    json.dump([], f)

with open(QUEUE, 'w', encoding='utf-8') as f:
    json.dump(reordered, f, ensure_ascii=False)

print(f"✅ Queue 已重排")
print(f"  🎯 贸易城市 URL（优先爬）: {len(trade):,}  → 放最前面")
print(f"  📋 普通 URL: {len(normal):,}")
print(f"  📊 总 queue: {len(reordered):,}")
print(f"  🔄 已重置 scraped_urls.json")
