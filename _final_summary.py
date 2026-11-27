import json
with open('_show_contacts_found.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

by_country = {}
for c in data:
    cc = c['country'] or 'Unknown'
    by_country.setdefault(cc, []).append(c)

total = len(data)
phone_n = sum(1 for c in data if c['phone'])
email_n = sum(1 for c in data if c['email'])
web_n = sum(1 for c in data if c['website'])

print("=" * 60)
print("展会客户联系方式 - 最终汇总")
print("=" * 60)
print(f"总计: {total} 家 | 有电话: {phone_n} | 有邮箱: {email_n} | 有官网: {web_n}")
print()
print(f"{'国家':20s} {'总数':>4s} {'有电话':>6s} {'有邮箱':>6s} {'有官网':>6s}")
print("-" * 50)
for cc, lst in sorted(by_country.items(), key=lambda x: -len(x[1])):
    p = sum(1 for c in lst if c['phone'])
    e = sum(1 for c in lst if c['email'])
    w = sum(1 for c in lst if c['website'])
    print(f"{cc:20s} {len(lst):>4d} {p:>6d} {e:>6d} {w:>6d}")

# 展示完整四件套的公司
print("\n" + "=" * 60)
print("完整四件套 (电话+邮箱+官网+地址)")
print("=" * 60)
full = [c for c in data if c['phone'] and c['email'] and c['website']]
for c in full:
    print(f"  {c['company'][:50]:50s} | {c['country']}")
    print(f"    ☎ {c['phone'][:60]}")
    print(f"    ✉ {c['email'][:60]}")
    print(f"    🌐 {c['website']}")
