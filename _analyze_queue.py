"""深度分析队列状态 + 计算还能扩多少"""
import json, os
from collections import Counter

BASE = r"."
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')

with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
    queue = json.load(f)

total = len(queue)
pending = [q for q in queue if q.get('status') != 'done']
done = [q for q in queue if q.get('status') == 'done']
failed = [q for q in queue if q.get('status') == 'failed']

print(f"📦 队列总数: {total:,}")
print(f"   ✅ 已完成: {len(done):,}")
print(f"   ⏳ 待处理: {len(pending):,}")
print(f"   ❌ 失败:   {len(failed):,}")

# 按国家看
print(f"\n🌍 待处理 TOP 25 国家:")
pc = Counter(q['country'] for q in pending)
for c, n in pc.most_common(25):
    print(f"   {c:25s}: {n:6d}")

# 估算还能产多少企业
# 每个 Maps URL 平均提 ~20 家, 去重后 ~10-15 家
avg_per_url = 15
potential_from_pending = len(pending) * avg_per_url
print(f"\n📈 仅待处理队列可产: ~{potential_from_pending:,} 家 (≈ {len(pending)} URL × {avg_per_url} 家/URL)")

# 如果要 200 万
target = 2_000_000
current = 79_103
need = target - current
print(f"\n🎯 目标 {target:,} | 现有 {current:,} | 还需 {need:,}")

# 计算还需要多少新 URL
extra_urls_needed = need // avg_per_url
print(f"📌 还需要约 {extra_urls_needed:,} 条新 Google Maps 搜索 URL")

# 看看当前关键词×城市有多少组合已用
print(f"\n🔍 当前队列的查询模式分析...")
queries = set(q['query'] for q in queue)
countries = set(q['country'] for q in queue)
print(f"   唯一 query: {len(queries):,}")
print(f"   覆盖国家: {len(countries)}")

# 算一下理论最大值
# 假设每个国家 20 城市 × 40 关键词 = 800 URL/国
# 100 国 = 80,000
# 但我们可以：每个国家 50 城市 × 100 关键词 = 5000 URL/国
# 200 国 = 1,000,000 URL → 15M 企业！

print(f"\n💡 扩展空间:")
print(f"   当前: ~{len(queries):,} 个搜索 query")
print(f"   如果扩到 50 万 query → 理论 750 万企业")
print(f"   如果扩到 100 万 query → 理论 1500 万企业")
