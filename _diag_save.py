"""诊断 save_one 去重问题"""
import os, csv, json, re
from datetime import datetime

BASE = r"."

# 模拟爬虫处理 Germany 数据
_seen = {}

def save_one(country, city, query, businesses, debug=False):
    if not businesses:
        if debug: print(f"  ❌ EXTRACT 返回空")
        return 0
    safe = re.sub(r'[\\W]', '_', country)
    d = os.path.join(BASE, safe)
    os.makedirs(d, exist_ok=True)
    csv_path = os.path.join(d, safe + '_energy.csv')
    
    if country not in _seen:
        s = set()
        csv_exists = os.path.exists(csv_path)
        if csv_exists:
            with open(csv_path, 'r', encoding='utf-8-sig', errors='replace') as f:
                for r in csv.DictReader(f):
                    s.add((r.get('company','').lower(), (r.get('address','') or '')[:30].lower()))
        _seen[country] = s
        if debug: print(f"  初始化 _seen[{country}]: CSV存在={csv_exists}, 已有 {len(s)} 条")
    
    # 去重统计
    new = 0
    duped = 0
    empty_addr = 0
    for biz in businesses:
        key = (biz['name'].lower(), biz.get('address','')[:30].lower())
        if not biz['name']:
            duped += 1
            continue
        if not biz.get('address',''):
            empty_addr += 1
        if key in _seen[country]:
            duped += 1
            if debug: print(f"  ❌ DUP: {biz['name'][:50]}")
        else:
            new += 1
    
    if debug:
        print(f"  输入: {len(businesses)} | 新: {new} | 重复: {duped} | 空地址: {empty_addr}")
    
    # 实际保存
    rows = []
    for biz in businesses:
        key = (biz['name'].lower(), biz.get('address','')[:30].lower())
        if key not in _seen[country] and biz['name']:
            _seen[country].add(key)
            rows.append({'country':country,'city':city,'company':biz['name'],'phone':'','category':'','address':biz.get('address',''),'query':query,'source':'test','first_seen':datetime.now().strftime('%Y-%m-%d %H:%M:%S')})
    
    if rows:
        with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=['country','city','company','phone','category','address','query','source','first_seen'])
            if os.path.getsize(csv_path) == 0:
                w.writeheader()
            w.writerows(rows)
    
    return len(rows)

# 测试 Germany Berlin 的 5 家公司
test_data = [
    {'name': 'BAE Batterien', 'address': 'BAE Batterien | BAE Batterien | BAE Batterien | 4.1 | 製造商'},
    {'name': 'Chem4Batteries GmbH', 'address': 'Chem4Batteries GmbH | Chem4Batteries GmbH | Chem4Batteries GmbH'},
    {'name': 'Needit Deutschland GmbH', 'address': 'Needit Deutschland GmbH | Needit Deutschland GmbH | Needit Deutschland GmbH'},
    {'name': 'Theion GmbH', 'address': 'Theion GmbH | Theion GmbH | Theion GmbH | 5.0 | 製造商'},
    {'name': 'Colibri Energy GmbH - Berlin', 'address': 'Colibri Energy GmbH - Berlin | Colibri Energy GmbH - Berlin'},
]

print("=== 测试 Germany Berlin ===")
result = save_one('Germany', 'Berlin', 'battery manufacturer Berlin', test_data, debug=True)
print(f"保存结果: {result}")
print(f"CSV 文件存在: {os.path.exists(os.path.join(BASE, 'Germany', 'Germany_energy.csv'))}")
print(f"_seen[Germany] 大小: {len(_seen.get('Germany', set()))}")

# 测试第二次保存（模拟重复 URL）
print("\n=== 第二次保存（同一个 URL） ===")
result2 = save_one('Germany', 'Berlin', 'battery manufacturer Berlin', test_data, debug=True)
print(f"保存结果: {result2}")

# 查看 CSV 内容
csv_path = os.path.join(BASE, 'Germany', 'Germany_energy.csv')
print(f"\n=== CSV 内容 ({csv_path}) ===")
if os.path.exists(csv_path):
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        for line in f:
            print(f"  {line.strip()[:100]}")
