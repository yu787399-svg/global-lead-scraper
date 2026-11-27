"""第二轮扩关键词 — 更多同义词"""
import json, os, urllib.parse, time

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')

t0 = time.time()
with open(QUEUE, 'r', encoding='utf-8') as f:
    queue = json.load(f)
print(f"当前: {len(queue):,} URL")

# 从现有队列提取所有城市
city_pairs = list(dict.fromkeys((item['country'], item['city']) for item in queue))
print(f"城市对: {len(city_pairs):,}")

# 追加更多关键词 (同义词/变体)
MORE_KWS = [
    # 电动车变体
    'electric car', 'ev sales', 'ev service', 'electric vehicle parts',
    'ev parts supplier', 'ev conversion', 'electric van', 'electric truck',
    # 电摩变体
    'electric scooter', 'electric bike shop', 'electric motor parts',
    'ebike dealer', 'electric cycle', 'electric moped',
    # 电池变体
    'lithium ion battery pack', 'lithium battery supplier',
    'rechargeable battery manufacturer', 'battery assembly',
    'battery components', 'battery raw materials', 'battery supply',
    'battery wholesale', 'battery distribution',
    # 储能变体
    'energy storage battery', 'power storage manufacturer',
    'battery storage system', 'stationary battery',
    'energy storage project', 'energy storage technology',
    # 仓库变体
    'battery logistics', 'battery storage facility',
    'energy storage warehouse', 'battery depot',
    'distribution center battery', 'cold storage battery',
    # 进口商变体
    'battery trading', 'energy storage trading',
    'electric vehicle trading', 'import agent', 'export agent',
    'sourcing agent', 'procurement', 'supply chain',
    # 维修/服务
    'battery service center', 'battery repair', 'battery maintenance',
    'ev service center', 'electric vehicle repair', 'ev maintenance',
    # 租赁
    'battery leasing', 'battery rental', 'energy storage leasing',
    'battery subscription', 'battery swap', 'battery exchange',
    # 家用/小型
    'portable energy storage', 'home backup battery',
    'solar home battery', 'residential energy storage',
    'small energy storage', 'mini energy storage',
    # 工业/商业
    'commercial battery', 'industrial battery storage',
    'industrial battery supplier', 'commercial battery storage',
    # 电网
    'grid connected storage', 'grid battery', 'transmission battery',
    'distribution storage', 'smart grid storage',
]

existing = set(item['url'] for item in queue)
print(f"已有 URL: {len(existing):,}")

new_items = []
for country, city in city_pairs:
    for kw in MORE_KWS:
        query = f"{kw} {city}"
        url = f"https://www.google.com/maps/search/{urllib.parse.quote(query)}"
        if url not in existing:
            new_items.append({
                'country': country, 'city': city,
                'query': query, 'url': url, 'status': 'pending'
            })
            existing.add(url)

print(f"新增: {len(new_items):,} | {time.time()-t0:.1f}s")
queue.extend(new_items)
with open(QUEUE, 'w', encoding='utf-8') as f:
    json.dump(queue, f)
print(f"✅ 总计: {len(queue):,} | {time.time()-t0:.1f}s")
