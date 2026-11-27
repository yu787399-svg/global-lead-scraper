import json
import re
import os

# 读取日志文件
log_file = r"c:\Users\Administrator\AppData\Local\Temp\trae\browser-logs\evaluate-2026-08-31T07-47-37-128Z.log"

with open(log_file, 'r', encoding='utf-8') as f:
    content = f.read().strip()

# 去除开头结尾的引号
if content.startswith('"'):
    content = content[1:]
if content.endswith('"'):
    content = content[:-1]

# 解析JSON字符串为数组
try:
    raw_data = json.loads(content)
    print(f"成功解析 {len(raw_data)} 条原始数据")
except Exception as e:
    print(f"JSON解析失败: {e}")
    exit(1)

# 解析每条记录
def parse_row(raw):
    # 替换特殊字符
    text = raw.replace('\t', '|').replace('\n', '|')
    # 用 | 分割，清理空值和特殊字符
    parts = [p.strip() for p in text.split('|')]
    # 过滤掉空值、&nbsp;、以及只有数字但看起来像空格的值
    clean = []
    for p in parts:
        if p and p != '\xa0' and p.strip():
            clean.append(p.strip())
    
    # 去掉开头和结尾的多余元素
    # 数据格式: 日期, HS编码, 产品描述, 进口商, 进口商国, 出口商, 出口商国, 运输方式, 数量, 金额, 重量, 来源, 序号
    
    result = {}
    idx = 0
    
    # 日期 (格式 YYYY-MM-DD)
    for i, p in enumerate(clean):
        if re.match(r'^\d{4}-\d{2}-\d{2}$', p):
            result['date'] = p
            idx = i + 1
            break
    
    # 找 HS编码 (871160 开头)
    for i in range(idx, min(idx + 10, len(clean))):
        if clean[i].startswith('871160'):
            result['hs_code'] = clean[i]
            idx = i + 1
            break
    
    # 找产品描述 (找一段长文本，通常是产品名称)
    # 跳过序号数字、空值等
    product_parts = []
    for i in range(idx, len(clean)):
        p = clean[i]
        # 如果是日期或者明显的公司名特征，停止
        if re.match(r'^\d{4}-\d{2}-\d{2}$', p):
            break
        # 如果已经有了且遇到了国家代码特征，停止
        product_parts.append(p)
    # 产品描述通常在公司名之前，但由于HTML结构混乱，我们需要从后往前找
    # 简化策略：找公司名通常有 LLC, INC, CO LTD 等关键词
    
    # 让我重新构建解析逻辑 - 用简单的分隔策略
    pass

# 让我用更简单的方法：直接按 innerText 的结构来解析
# innerText 格式是 tab 分隔的列，我们按这个来

def simple_parse(raw_str):
    # innerText 是 tab 分隔的
    cols = raw_str.split('\t')
    # 每个col可能有换行符，清理一下
    cols = [c.strip().replace('\n', ' ') for c in cols]
    # 过滤空值
    cols = [c for c in cols if c]
    
    # 结构大致是：
    # 0: 日期
    # 1: HS编码
    # 2: 产品描述
    # 3: 进口商
    # 4: 进口商国家
    # 5: 出口商
    # 6: 出口商国家
    # 7: 运输方式
    # 8: 数量
    # 9: 金额
    # 10: 重量
    # 11: 来源
    # 12: 序号
    
    result = {
        'date': cols[0] if len(cols) > 0 else '',
        'hs_code': '',
        'product': '',
        'importer': '',
        'importer_country': '',
        'exporter': '',
        'exporter_country': '',
        'transport': '',
        'quantity': '',
        'value_usd': '',
        'weight_mt': '',
        'source': '',
        'seq': ''
    }
    
    # 找 HS 编码 (871160 开头)
    for c in cols:
        if c.startswith('871160'):
            result['hs_code'] = c
            break
    
    # 序号通常是纯数字，在末尾
    for c in reversed(cols):
        if c.isdigit() and len(c) > 3:
            result['seq'] = c
            break
    
    # 来源通常包含 "Daily"、"Weekly"、"更新" 等关键词
    for c in cols:
        if 'Daily' in c or 'Weekly' in c or '更新' in c or 'Bills' in c or 'Transit' in c:
            result['source'] = c
            break
    
    # 运输方式通常是 NONE, VESSEL, Road 等
    for c in cols:
        if c in ['NONE', 'VESSEL. CONTAINERIZED.', 'Road', 'VESSEL, NON-CONTAINER, OR UNABLE TO DETERMINE IF CONTAINER.']:
            result['transport'] = c
            break
    
    # 国家通常有括号 (US), (CN), (RU) 等
    countries = []
    for c in cols:
        if re.search(r'\([A-Z]{2}\)', c) or re.search(r'\([A-Z]{2},\s*[A-Z]{2}\)', c):
            countries.append(c)
    
    if len(countries) >= 1:
        result['importer_country'] = countries[0]
    if len(countries) >= 2:
        result['exporter_country'] = countries[1]
    
    # 金额和数量：找看起来像数字的（带逗号或小数）
    numbers = []
    for c in cols:
        # 去掉逗号后尝试转数字
        cleaned = c.replace(',', '')
        try:
            float(cleaned)
            numbers.append(c)
        except:
            pass
    
    # 金额通常较大，数量是整数
    if len(numbers) >= 3:
        # 倒数第三个通常是金额
        result['value_usd'] = numbers[-2]
        result['weight_mt'] = numbers[-1]
        result['quantity'] = numbers[-3]
    elif len(numbers) >= 2:
        result['value_usd'] = numbers[-2]
        result['quantity'] = numbers[-1]
    
    # 公司名：排除已知字段后的剩余长文本
    known_values = set([
        result['date'], result['hs_code'], result['source'], result['transport'],
        result['importer_country'], result['exporter_country'],
        result['value_usd'], result['weight_mt'], result['quantity'], result['seq']
    ])
    
    # 找公司名和产品（通常是较长的文本）
    long_texts = []
    for c in cols:
        if c not in known_values and len(c) > 5:
            # 排除明显不是公司名的
            if not re.match(r'^\d', c):  # 不以数字开头
                long_texts.append(c)
    
    if len(long_texts) >= 3:
        result['product'] = long_texts[0]  # 第一个长文本通常是产品
        # 然后是进口商、进口商国（已提取）、出口商、出口商国（已提取）
        # 但由于HTML结构混乱，我们简化处理
        result['importer'] = long_texts[1] if len(long_texts) > 1 else ''
        result['exporter'] = long_texts[2] if len(long_texts) > 2 else ''
    elif len(long_texts) >= 2:
        result['product'] = long_texts[0]
        result['importer'] = long_texts[1]
    
    return result

# 解析所有数据
records = []
for raw in raw_data:
    parsed = simple_parse(raw)
    if parsed['importer']:  # 只要有进口商就保留
        records.append(parsed)

print(f"成功解析 {len(records)} 条记录")

# 保存完整JSON
output_dir = r"."
os.makedirs(output_dir, exist_ok=True)

with open(os.path.join(output_dir, "ev_trade_data_240.json"), "w", encoding="utf-8") as f:
    json.dump({"total_records": len(records), "records": records}, f, ensure_ascii=False, indent=2)

print(f"已保存到 ev_trade_data_240.json")

# 按采购商聚合
companies = {}
for r in records:
    name = r['importer'].strip()
    if name:
        if name not in companies:
            companies[name] = {
                "company_name": name,
                "country": r['importer_country'],
                "products": set(),
                "trade_count": 0,
                "total_value": 0,
                "first_date": r['date'],
                "last_date": r['date']
            }
        companies[name]["products"].add(r['product'][:100] if r['product'] else '')
        companies[name]["trade_count"] += 1
        try:
            v = float(r['value_usd'].replace(',', ''))
            companies[name]["total_value"] += v
        except:
            pass
        if r['date'] < companies[name]["first_date"]:
            companies[name]["first_date"] = r['date']
        if r['date'] > companies[name]["last_date"]:
            companies[name]["last_date"] = r['date']

# 转换 set 为 list 并排序
company_list = []
for name, data in companies.items():
    data["products"] = sorted(list(data["products"]))[:5]  # 最多5个产品
    company_list.append(data)

# 按交易金额排序
company_list.sort(key=lambda x: x['total_value'], reverse=True)

# 保存聚合数据
with open(os.path.join(output_dir, "ev_buyers_aggregated.json"), "w", encoding="utf-8") as f:
    json.dump({"total_companies": len(company_list), "companies": company_list}, f, ensure_ascii=False, indent=2)

print(f"已保存聚合数据到 ev_buyers_aggregated.json")

# 导出 CSV
import csv
csv_path = os.path.join(output_dir, "ev_trade_data_240.csv")
with open(csv_path, "w", encoding="utf-8-sig", newline='') as f:
    writer = csv.DictWriter(f, fieldnames=['date', 'hs_code', 'product', 'importer', 'importer_country', 'exporter', 'exporter_country', 'transport', 'quantity', 'value_usd', 'weight_mt', 'source', 'seq'])
    writer.writeheader()
    writer.writerows(records)

print(f"已保存CSV到 ev_trade_data_240.csv")

# 打印统计
print("\n===== 数据概览 =====")
print(f"总记录数: {len(records)}")
print(f"采购商数量: {len(company_list)}")

# 按国家统计
country_counts = {}
for r in records:
    c = r['importer_country']
    country_counts[c] = country_counts.get(c, 0) + 1
print(f"\n进口商国家分布:")
for c, n in sorted(country_counts.items(), key=lambda x: x[1], reverse=True):
    print(f"  {c}: {n}条")

# 按产品统计
product_counts = {}
for r in records:
    p = r['product'][:50] + '...' if len(r['product']) > 50 else r['product']
    product_counts[p] = product_counts.get(p, 0) + 1
print(f"\n主要产品:")
for p, n in sorted(product_counts.items(), key=lambda x: x[1], reverse=True)[:10]:
    print(f"  {p}: {n}条")

# TOP 10 采购商
print(f"\nTOP 10 采购商 (按交易金额):")
for i, c in enumerate(company_list[:10]):
    print(f"  {i+1}. {c['company_name']} ({c['country']}): {c['trade_count']}笔, ${c['total_value']:,.0f}")

print("\n===== 重要提示 =====")
print("当前抓到的是贸易数据（进出口记录），包含:")
print("✓ 企业名称（进口商/出口商）")
print("✓ 产品描述、HS编码")
print("✓ 交易金额、数量")
print("✓ 国家/地区")
print("")
print("✗ 没有电话号码和邮箱")
print("✗ 没有联系人信息")
print("")
print("电话/邮箱需要在'外贸精准获客'或'全球商业大数据'功能中查询，")
print("那是付费功能，需要单独进入对应模块抓取。")
