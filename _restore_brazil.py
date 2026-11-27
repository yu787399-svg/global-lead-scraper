# 恢复 Brazil_energy.csv 基线 + 重置巴西队列状态 (v2)
# 1) prealign_bak(9/8快照) + 当前文件(今日新抓) + 号码池巴西号码(重建9/8后丢失行) → 合并去重
# 2) 队列里 Brazil 已 done 的条目 → 重置为 pending
import csv, json, os

BASE = r'.'
CSV = BASE + r'\Brazil\Brazil_energy.csv'
BAK = BASE + r'\Brazil\Brazil_energy.csv.prealign_bak'
QUEUE = BASE + r'\_global_queue.json'
POOL = os.path.join(os.environ['APPDATA'], 'WhatsAppBot', 'outreach', 'pool.ndjson')
FIELDS = ['country','city','company','phone','category','address','query','source','first_seen','place_url']

def load(path):
    with open(path, 'r', encoding='utf-8-sig', errors='replace') as f:
        return [r for r in csv.DictReader(f)]

seen = set()
merged = []
def key_of(r):
    return (r.get('company','').strip().lower(), (r.get('phone') or '').strip().lower())

for src in [BAK, CSV]:   # bak 优先（老数据），当前文件的新行补充
    try:
        rows = load(src)
    except Exception as e:
        print('LOAD FAIL', src, e)
        continue
    n = 0
    for r in rows:
        k = key_of(r)
        if k in seen or not r.get('company'):
            continue
        seen.add(k)
        merged.append(r)
        n += 1
    print(f'{os.path.basename(src)}: +{n} (total {len(merged)})')

# 号码池巴西号码重建（9/8 之后被吃掉的历史行：池里有 phone+company）
n = 0
with open(POOL, 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        ph = (r.get('phone') or '').replace(r'\D', '').replace('+', '')
        ph = ''.join(c for c in (r.get('phone') or '') if c.isdigit())
        if not ph.startswith('55') or len(ph) < 12:
            continue
        comp = (r.get('name') or r.get('company') or '').strip()
        k = (comp.lower(), '+' + ph)
        if k in seen or not comp:
            continue
        seen.add(k)
        merged.append({'country': 'Brazil', 'city': r.get('city', '') or '', 'company': comp,
                       'phone': '+' + ph, 'category': '', 'address': '', 'query': 'pool_rebuild',
                       'source': 'pool_rebuild', 'first_seen': '2026-11-24 (pool)', 'place_url': ''})
        n += 1
print(f'pool_rebuild: +{n} (total {len(merged)})')

with open(CSV + '.tmp', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction='ignore')
    w.writeheader()
    w.writerows(merged)
os.replace(CSV + '.tmp', CSV)
print('CSV RESTORED rows=', len(merged))

# 队列重置
q = json.load(open(QUEUE, encoding='utf-8'))
reset = 0
for item in q:
    if item.get('country') == 'Brazil' and item.get('status') == 'done':
        item['status'] = 'pending'
        reset += 1
with open(QUEUE + '.tmp', 'w', encoding='utf-8') as f:
    json.dump(q, f, ensure_ascii=False)
os.replace(QUEUE + '.tmp', QUEUE)
print('QUEUE RESET done->pending:', reset)
