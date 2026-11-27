import csv
import json

# 读取CSV数据并转换为JSON
companies = {}

with open('ev_trade_data.csv', 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for row in reader:
        # 进口商
        importer = row.get('进口商', '').strip()
        if importer:
            if importer not in companies:
                companies[importer] = {
                    'company_name': importer,
                    'country': row.get('进口商所在国', ''),
                    'role': 'importer',
                    'products': set(),
                    'trade_count': 0,
                    'total_value_usd': 0,
                    'first_seen': row.get('日期', ''),
                    'last_seen': row.get('日期', ''),
                    'phone': '',
                    'email': '',
                    'address': ''
                }
            companies[importer]['products'].add(row.get('产品描述', ''))
            companies[importer]['trade_count'] += 1
            try:
                companies[importer]['total_value_usd'] += float(row.get('金额美元', '0').replace(',', ''))
            except:
                pass

# 转换set为list
for name, data in companies.items():
    data['products'] = list(data['products'])

# 保存为JSON
output = {
    'total_companies': len(companies),
    'companies': list(companies.values())
}

with open('ev_buyers.json', 'w', encoding='utf-8') as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"已保存 {len(companies)} 家采购商到 ev_buyers.json")
for name, data in list(companies.items())[:5]:
    print(f"  - {name}: {data['country']}, {data['trade_count']}笔交易, ${data['total_value_usd']:,.0f}")
