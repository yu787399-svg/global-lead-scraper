"""第三轮扩 — 更多长尾关键词 + 更多同义词"""
import json, os, urllib.parse, time

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')

t0 = time.time()
with open(QUEUE, 'r', encoding='utf-8') as f:
    queue = json.load(f)
print(f"当前: {len(queue):,} URL")

city_pairs = list(dict.fromkeys((item['country'], item['city']) for item in queue))
print(f"城市对: {len(city_pairs):,}")

# 第三轮关键词
KWS3 = [
    # 电动车长尾
    'electric car dealer', 'ev showroom', 'electric car rental',
    'ev charging equipment', 'electric vehicle conversion kit',
    'ev retrofit', 'electric vehicle technology', 'ev engineering',
    'electric car importer', 'vehicle importer electric',
    
    # 电摩长尾
    'ebike shop', 'electric scooter dealer', 'ebike rental',
    'electric moped dealer', 'electric cycle shop', 'ev two wheeler',
    'electric scooter parts', 'ebike parts',
    
    # 电池长尾
    'lithium battery pack supplier', 'lithium battery importer',
    'battery manufacturing company', 'battery fabrication',
    'lithium battery wholesale', 'ev battery wholesale',
    'battery testing service', 'battery inspection service',
    'battery certification', 'battery laboratory',
    'rechargeable battery supplier', 'secondary battery',
    
    # 储能长尾
    'energy storage consulting', 'energy storage engineering',
    'energy storage design', 'bess engineering', 'bess design',
    'energy storage project developer', 'storage project',
    'battery storage project', 'industrial battery storage system',
    'commercial battery storage system',
    
    # 仓库长尾
    'battery shipping', 'battery freight', 'battery transport',
    'energy storage shipping', 'ev logistics', 'ebike logistics',
    'battery cold chain', 'battery storage container',
    
    # 进口商/贸易长尾
    'battery trade', 'energy storage trade', 'battery sourcing',
    'global battery supplier', 'global ev supplier',
    'china battery importer', 'import lithium battery',
    'ev import export', 'ebike import export',
    
    # 维修/服务长尾
    'battery maintenance service', 'battery care', 'battery inspection',
    'electric vehicle service centre', 'ev body shop',
    'electric vehicle repair shop',
    
    # 租赁/交换长尾
    'battery as a service', 'baas', 'battery swap station',
    'battery exchange station', 'battery rental service',
    
    # 电网/储能
    'smart grid battery', 'grid scale battery storage',
    'utility battery storage', 'power grid storage',
    'renewable energy battery', 'solar wind storage',
]

existing = set(item['url'] for item in queue)

new_items = []
for country, city in city_pairs:
    for kw in KWS3:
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
print(f"✅ 总计: {len(queue):,}")
