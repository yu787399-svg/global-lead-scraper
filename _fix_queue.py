"""
清洗坏 queue + 重新生成好 URL
============================
坏 URL 特征: query 是瞎拼的 (如 MiamibMiamia...)
好 URL 特征: query 包含实际行业关键词
"""
import json, os, re
from urllib.parse import quote
from collections import Counter

BASE = r"."
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')
DONE_FILE = os.path.join(BASE, '_scraped_urls.json')

# ===== 行业关键词 (必须包含至少一个) =====
GOOD_KEYWORDS = [
    'battery', 'energy', 'storage', 'electric', 'electrical',
    'ev', 'ebike', 'e-bike', 'electric bike', 'motor', 'e-motor',
    'warehouse', 'wholesale', 'supplier', 'manufacturer', 'factory',
    'importer', 'import', 'export', 'distributor', 'supply',
    'power', 'lithium', 'li-ion', 'recycling', 'rechargeable',
    'solar', 'backup', 'inverter', 'charger', 'charging',
    '储能', '电池', '电动', '批发', '仓库', '进口', '制造',
    '電池', '儲能', '倉庫', '批發', '進口', '製造',
    '電動', 'バッテリー', '蓄電', '倉庫', '輸入', '製造',
    '電動', '배터리', '에너지', '저장', '창고', '도매', '수입',
    '電池', '儲能', '倉庫', '批發', '進口', '製造',
]

def is_good_query(query):
    """检查 query 是否包含至少一个行业关键词"""
    q_lower = query.lower()
    for kw in GOOD_KEYWORDS:
        if kw.lower() in q_lower:
            return True
    return False

# ===== 1. 清洗 queue =====
print("📥 清洗 queue...")
with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
    old_queue = json.load(f)

good_queue = []
bad_count = 0
for item in old_queue:
    q = item.get('query', '')
    if is_good_query(q):
        good_queue.append(item)
    else:
        bad_count += 1

print(f"   原 queue: {len(old_queue):,}")
print(f"   好 URL: {len(good_queue):,}")
print(f"   坏 URL (瞎拼): {bad_count:,} ({bad_count*100//max(len(old_queue),1)}%)")

# 去重
seen_urls = set()
dedup_queue = []
for item in good_queue:
    if item['url'] not in seen_urls:
        dedup_queue.append(item)
        seen_urls.add(item['url'])
print(f"   去重后: {len(dedup_queue):,}")

# 保存
with open(QUEUE_FILE, 'w', encoding='utf-8') as f:
    json.dump(dedup_queue, f, ensure_ascii=False)
print(f"   ✅ 已保存 _global_queue.json")

# ===== 2. 清洗 scraped_urls =====
print("\n🧹 清洗 done 文件...")
good_urls = {item['url'] for item in dedup_queue}
if os.path.exists(DONE_FILE):
    with open(DONE_FILE, 'r', encoding='utf-8') as f:
        old_done = set(json.load(f))
    # 只保留 queue 里还有的 URL (因为 queue 变了)
    new_done = old_done & good_urls
    print(f"   原 done: {len(old_done):,}")
    print(f"   清洗后: {len(new_done):,}")
    print(f"   恢复可爬: {len(old_done - good_urls):,} URL")
    with open(DONE_FILE, 'w', encoding='utf-8') as f:
        json.dump(list(new_done), f)
    print(f"   ✅ 已保存 _scraped_urls.json")

# ===== 3. 统计 =====
pending = [q for q in dedup_queue if q['url'] not in (new_done if os.path.exists(DONE_FILE) else set())]
print(f"\n📊 最终状态:")
print(f"   总 queue: {len(dedup_queue):,}")
print(f"   已完成: {len(new_done if os.path.exists(DONE_FILE) else 0):,}")
print(f"   待处理: {len(pending):,}")
print(f"   预估数据 ({len(pending):,} × 5家/URL) = {len(pending)*5:,} 家企业")
