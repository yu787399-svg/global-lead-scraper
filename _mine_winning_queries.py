"""挖掘冠军查询模板 — 从 90 万历史数据中统计产出最高的查询，
把 winning template 套用到新城市列表（同语言国家），生成高产出 URL 合并进队列。
"""
import json, os, csv, re
from urllib.parse import quote
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')

BAD_WORDS = ('recycl', 'charging', 'charger', 'cold', 'supermarket', 'restaurant', 'hotel', 'self storage', 'freight')

# ============ 1. 统计每个 query 的历史产出行数 ============
qcount = Counter()
for d in os.listdir(BASE):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'):
        continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if not os.path.exists(csvp):
        continue
    try:
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            for row in csv.DictReader(f):
                q = (row.get('query') or '').strip()
                if q:
                    qcount[q] += 1
    except Exception:
        pass

print(f"历史 CSV 中出现过 {len(qcount):,} 个不同 query")

# ============ 2. query → (country, city) 映射（来自队列） ============
with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
    queue = json.load(f)
existing = {q['url'] for q in queue}
q2meta = {q['query']: (q['country'], q['city']) for q in queue}

# ============ 3. 提取 winning templates（产出 >= 50 行的 query） ============
winners = [(q, n) for q, n in qcount.most_common(2000) if n >= 20]
print(f"产出>=50行的冠军 query: {len(winners)} 个 (覆盖 {sum(n for _, n in winners):,} 行数据)")

# template: 把城市名替换回 {c}
templates = []  # (template, country, sample_city, rows)
for q, n in winners:
    if any(b in q.lower() for b in BAD_WORDS):
        continue
    meta = q2meta.get(q)
    if not meta:
        continue
    country, city = meta
    if city and city.lower() in q.lower():
        tpl = re.sub(re.escape(city), '{c}', q, flags=re.IGNORECASE)
        templates.append((tpl, country, city, n))

print(f"可用 templates: {len(templates)} 个")
for tpl, c, city, n in templates[:15]:
    print(f"   [{n:>6,} rows] {tpl}  ({c})")

# ============ 4. 城市池 ============
import importlib.util
spec = importlib.util.spec_from_file_location("exp2", os.path.join(BASE, "_expand_queue_v2.py"))
exp2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(exp2)  # __name__ != '__main__'，只拿字典
# 合并 NEW_CITIES + MORE_CITIES（按国家去重合并）
ALL_CITIES = {}
for c, cs in exp2.NEW_CITIES.items():
    ALL_CITIES.setdefault(c, [])
    ALL_CITIES[c].extend(cs)
for c, cs in getattr(exp2, 'MORE_CITIES', {}).items():
    ALL_CITIES.setdefault(c, [])
    ALL_CITIES[c].extend([x for x in cs if x not in ALL_CITIES[c]])

def is_ascii(s):
    return all(ord(ch) < 128 for ch in s)

# ============ 5. 生成新 URL：本地语言模板→同国家；英文模板→全部国家（限量） ============
added = 0
n0 = len(queue)
ascii_budget = 150  # 英文模板只取最强的150个（按历史产出排序）
ascii_used = 0
for tpl, country, sample_city, rows in templates:
    non_ascii = not is_ascii(tpl.replace('{c}', ''))
    if non_ascii:
        targets = [(country, ALL_CITIES.get(country, []))]
    else:
        if ascii_used >= ascii_budget:
            continue
        ascii_used += 1
        targets = [(tc, cs[:25]) for tc, cs in ALL_CITIES.items()]

    for tc, cities in targets:
        for city in cities:
            q = tpl.replace('{c}', city)
            url = f"https://www.google.com/maps/search/{quote(q)}"
            if url in existing:
                continue
            existing.add(url)
            queue.append({'country': tc, 'city': city, 'query': q, 'url': url, 'status': 'pending'})
            added += 1

# ============ 6. 保存 ============
tmp = QUEUE_FILE + '.tmp'
with open(tmp, 'w', encoding='utf-8') as f:
    json.dump(queue, f, ensure_ascii=False)
os.replace(tmp, QUEUE_FILE)

print(f"\n队列: {n0:,} → {len(queue):,} (新增 {added:,} 冠军模板 URL)")
