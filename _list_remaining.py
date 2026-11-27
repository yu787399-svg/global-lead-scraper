"""Germany + India 展会公司剩余名单 — WebSearch 补联系方式"""
import json, re, os

# 加载已完成
with open('_show_contacts_found.json', 'r', encoding='utf-8') as f:
    done = json.load(f)
done_names = {d['company'].lower() for d in done}

# 加载待搜索
with open('_phone_search_targets.json', 'r', encoding='utf-8') as f:
    targets = json.load(f)

# 过滤 Germany + India 剩余
need = [t for t in targets 
        if t['country'] in ('Germany', 'India') 
        and t['company'].lower() not in done_names]

by_country = {}
for t in need:
    by_country.setdefault(t['country'], []).append(t)

print(f"Germany + India 剩余待补: {len(need)} 家")
for cc, lst in by_country.items():
    print(f"\n=== {cc} ({len(lst)} 家) ===")
    for i, t in enumerate(lst, 1):
        cat = t.get('category', '')
        print(f"  [{i:2d}] {t['company'][:55]:55s} | {cat[:20]}")
