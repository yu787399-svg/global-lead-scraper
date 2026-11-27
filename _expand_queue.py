"""快速扩队列 - 优化版"""
import json, os, urllib.parse, sys, time

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')

t0 = time.time()
with open(QUEUE, 'r', encoding='utf-8') as f:
    queue = json.load(f)

print(f"原始: {len(queue):,} URL | {time.time()-t0:.1f}s")

# 提取城市对 (用 dict 比 set 快)
city_pairs = list(dict.fromkeys((item['country'], item['city']) for item in queue))
print(f"城市对: {len(city_pairs):,}")

# 提取原始关键词
base_kws = list(dict.fromkeys(
    item['query'].rsplit(' ', 1)[0].strip() 
    for item in queue 
    if len(item['query'].rsplit(' ', 1)) == 2
))
print(f"原始关键词: {len(base_kws)}")

# 新关键词
NEW_KWS = [
    # 电动车
    'electric vehicle manufacturer', 'ev manufacturer', 'electric car factory',
    'electric vehicle dealership', 'electric vehicle supplier',
    'ev exporter', 'electric vehicle exporter',
    # 电摩
    'electric motorcycle', 'electric scooter manufacturer', 'electric motorbike',
    'ebike manufacturer', 'ebike factory', 'electric bike supplier',
    'electric two wheeler', 'e rickshaw manufacturer',
    # 电池
    'battery manufacturer', 'battery factory', 'lithium battery',
    'lithium ion battery manufacturer', 'li-ion battery factory',
    'ev battery manufacturer', 'electric vehicle battery supplier',
    'car battery manufacturer', 'automotive battery factory',
    'battery pack manufacturer', 'battery cell factory',
    'lithium iron phosphate', 'lifepo4 battery manufacturer',
    'nmc battery manufacturer', 'solid state battery',
    # 储能
    'energy storage', 'energy storage system', 'energy storage solution',
    'energy storage manufacturer', 'bess', 'bess manufacturer',
    'bess supplier', 'ess energy storage', 'grid energy storage',
    'utility scale storage', 'commercial energy storage',
    'industrial energy storage', 'renewable energy storage',
    'solar battery storage', 'battery energy storage system',
    # 仓库
    'battery warehouse', 'energy storage warehouse',
    'electric vehicle warehouse', 'ev warehouse', 'ebike warehouse',
    'industrial warehouse', 'logistics warehouse', 'distribution warehouse',
    # 进口商/批发
    'battery wholesaler', 'electric vehicle wholesaler', 'ev wholesaler',
    'ebike wholesaler', 'battery importer', 'energy storage importer',
    'electric vehicle importer', 'ev importer', 'ebike importer',
    'distributor', 'battery distributor', 'ev distributor',
    'dealer', 'trading company', 'import export company', 'exporter',
    # 零部件
    'electric motor manufacturer', 'bms battery management system',
    'bms manufacturer', 'ev controller', 'electric drivetrain',
    # 电池回收/测试
    'battery recycling', 'lithium battery recycling',
    'ev battery recycling', 'battery refurbishment', 'battery testing',
    # 太阳能配套
    'solar battery', 'solar energy storage', 'solar inverter',
    'solar panel manufacturer', 'photovoltaic manufacturer',
    # 家用储能
    'home battery storage', 'residential battery', 'household battery',
    'backup battery', 'portable battery',
]

all_kws = list(dict.fromkeys(base_kws + NEW_KWS))
print(f"总关键词: {len(all_kws)}")

# 已有 URL set
existing = set(item['url'] for item in queue)
print(f"已有 URL: {len(existing):,}")

# 生成 (分批打印进度)
new_items = []
total_combo = len(city_pairs) * len(all_kws)
done = 0
t1 = time.time()

for country, city in city_pairs:
    for kw in all_kws:
        query = f"{kw} {city}"
        url = f"https://www.google.com/maps/search/{urllib.parse.quote(query)}"
        if url not in existing:
            new_items.append({
                'country': country, 'city': city,
                'query': query, 'url': url, 'status': 'pending'
            })
            existing.add(url)
        done += 1
        if done % 500000 == 0:
            elapsed = time.time() - t1
            rate = done / max(elapsed, 1)
            print(f"  进度: {done:,}/{total_combo:,} | {rate:.0f}/s | 新增 {len(new_items):,}")

print(f"生成完成: {len(new_items):,} 新 URL | {time.time()-t1:.0f}s")

# 保存
queue.extend(new_items)
with open(QUEUE, 'w', encoding='utf-8') as f:
    json.dump(queue, f)

print(f"\n✅ 扩展完成!")
print(f"   原始: {len(queue) - len(new_items):,}")
print(f"   新增: {len(new_items):,}")
print(f"   总计: {len(queue):,}")
print(f"   总耗时: {time.time()-t0:.0f}s")
