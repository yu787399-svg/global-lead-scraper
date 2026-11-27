import csv
from collections import Counter

with open(r'./global_ev_contacts_expanded.csv', 'r', encoding='utf-8-sig') as f:
    data = list(csv.DictReader(f))

filtered = [r for r in data if r['phone'].strip() or r['email'].strip()]
countries = Counter(r['country'] for r in filtered)

# 写CSV
out_path = r'./最新企业联系方式.csv'
with open(out_path, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(filtered[0].keys()))
    w.writeheader()
    w.writerows(filtered)

# 写Markdown
md_lines = []
md_lines.append('# 全球电动车企业最新联系方式\n')
md_lines.append('')
md_lines.append(f'**共 {len(filtered)} 家企业 | {len(countries)} 个国家/地区**')
md_lines.append('')
md_lines.append('**生成时间**: 2026年8月31日')
md_lines.append('')
md_lines.append('---')
md_lines.append('')
md_lines.append('| # | 国家 | 公司 | 邮箱 | 电话 | 来源 |')
md_lines.append('|---|------|------|------|------|------|')

for i, r in enumerate(filtered, 1):
    phone = r['phone'].replace('|', ' ') if r['phone'] else '-'
    company = r['company'][:40]
    email = r['email'][:45] if r['email'] else '-'
    source = r['source'][:20]
    md_lines.append(f'| {i} | {r["country"]} | {company} | {email} | {phone} | {source} |')

md_lines.append('')
md_lines.append('---')
md_lines.append('')
md_lines.append('**数据来源**: Merida/Kona/Cannondale/Serfas全球经销商 + Eurobike Istanbul 2026 + Shimano东南亚 + Coswheel + Heinzmann + 各品牌官网')
md_lines.append('')
md_lines.append(f'**有邮箱**: {sum(1 for r in filtered if r["email"])} | **有电话**: {sum(1 for r in filtered if r["phone"])}')

md_path = r'./最新企业联系方式.md'
with open(md_path, 'w', encoding='utf-8') as f:
    f.write('\n'.join(md_lines))

print(f'Done! {len(filtered)} companies, {len(countries)} countries')
print(f'MD: {md_path}')
print(f'CSV: {out_path}')
print()
print('Top countries:')
for c, n in countries.most_common(15):
    print(f'  {c}: {n}')
