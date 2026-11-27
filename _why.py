import json, sys
sys.stdout.reconfigure(encoding='utf-8')

with open(r".\_global_queue.json") as f:
    q = json.load(f)

weird = [x for x in q if 'NashvillebNashville' in x.get('query','')]
print(f"Weird Nashville: {len(weird)}")

GOOD_KEYWORDS = [
    'battery', 'energy', 'storage', 'electric', 'electrical',
    'ev', 'ebike', 'e-bike', 'electric bike', 'motor', 'e-motor',
    'warehouse', 'wholesale', 'supplier', 'manufacturer', 'factory',
    'importer', 'import', 'export', 'distributor', 'supply',
    'power', 'lithium', 'li-ion', 'recycling', 'rechargeable',
    'solar', 'backup', 'inverter', 'charger', 'charging',
]

# 检查每个瞎拼的有没有 good keyword
for w in weird[:3]:
    qq = w['query'].lower()
    has = [kw for kw in GOOD_KEYWORDS if kw in qq]
    print(f"\nquery: {w['query'][:80]}")
    print(f"has good kw: {has}")
    print(f"city: {w['city']}")
