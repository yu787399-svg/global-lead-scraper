"""检查展会数据概况"""
import os, json, re
from collections import Counter

BASE = r"."

show_files = sorted([f for f in os.listdir(BASE) if f.startswith('_show_') and f.endswith('.json')])
print(f"展会文件数: {len(show_files)}")

all_companies = []
for fn in show_files:
    fp = os.path.join(BASE, fn)
    try:
        with open(fp, 'r', encoding='utf-8', errors='replace') as f:
            data = json.load(f)
        for item in data:
            item['_source'] = fn
            all_companies.append(item)
    except Exception as e:
        print(f"  ERROR {fn}: {e}")

print(f"总公司数: {len(all_companies):,}")
print()

# 字段统计
has_phone = sum(1 for c in all_companies if c.get('phone',''))
has_email = sum(1 for c in all_companies if c.get('email',''))
has_website = sum(1 for c in all_companies if c.get('website',''))
print(f"有电话: {has_phone:,} ({has_phone*100//max(len(all_companies),1)}%)")
print(f"有邮箱: {has_email:,} ({has_email*100//max(len(all_companies),1)}%)")
print(f"有官网: {has_website:,} ({has_website*100//max(len(all_companies),1)}%)")
print()

# 国家分布
countries = Counter(str(c.get('country','Unknown')).strip() or 'Unknown' for c in all_companies)
print("Top 15 国家:")
for c, n in countries.most_common(15):
    print(f"  {c}: {n:,}")

# 来源分布
sources = Counter(str(c.get('source','')).strip() or c.get('_source','?') for c in all_companies)
print("\n展会来源 Top 10:")
for s, n in sources.most_common(10):
    print(f"  {s}: {n:,}")

# 有多少公司需要去 Google 补全 (缺电话/邮箱/官网)
need_enrich = [c for c in all_companies if not c.get('email') or not c.get('website')]
print(f"\n需要 Google 补全 (缺邮箱或官网): {len(need_enrich):,} ({len(need_enrich)*100//max(len(all_companies),1)}%)")
print("前3个样例:")
for c in all_companies[:3]:
    print(f"  {c.get('company','')[:60]} | {c.get('country','')} | phone={c.get('phone','')[:30]} | email={('Y' if c.get('email') else 'N')} | web={('Y' if c.get('website') else 'N')}")

# 生成 Google 搜索 URL 列表用于补全
enrich_urls = []
for c in need_enrich[:5000]:  # 限制前 5000 个
    co_name = c.get('company','').strip()
    country = c.get('country','').strip()
    if co_name and country:
        # 把公司名里的后缀去掉 (LTD, PVT, GmbH 等)
        clean_name = re.sub(r'\b(LIMITED|LTD|PVT|PRIVATE|GmbH|INC|CORP|LLC|SA|AG|PTY)\b', '', co_name, flags=re.IGNORECASE)
        clean_name = re.sub(r'[^\w\s&]', ' ', clean_name)
        clean_name = re.sub(r'\s+', ' ', clean_name).strip()
        if len(clean_name) > 5:
            search_q = clean_name + ' ' + country
            url = 'https://www.google.com/maps/search/' + search_q.replace(' ', '+')
            enrich_urls.append({'url': url, 'company': co_name, 'country': country, 'source': c.get('source','show'), '_orig': c})

print(f"\n→ 前 5000 个缺信息公司, 生成了 {len(enrich_urls):,} 个 Google 搜索 URL 用于深度补全")

# 保存 enrich queue
out_path = os.path.join(BASE, '_show_enrich_queue.json')
with open(out_path, 'w', encoding='utf-8') as f:
    json.dump(enrich_urls, f, ensure_ascii=False, indent=2)
print(f"  → 已保存到 _show_enrich_queue.json ({len(enrich_urls):,} URLs)")
