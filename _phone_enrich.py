"""
展会数据电话号码补充器
读取展会来源但缺电话的记录，批量搜索补充电话号码
支持从JSON文件导入搜索结果并即时更新CSV
"""
import csv, os, re, json, glob
from datetime import datetime

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

# 需要优先补充电话的国家（Top30）
PRIORITY_COUNTRIES = [
    'United_States', 'India', 'Germany', 'Russia', 'Spain',
    'United_Kingdom', 'Japan', 'France', 'Italy', 'Canada',
    'South_Korea', 'Ukraine', 'Thailand', 'Brazil', 'Poland',
]

def get_csv_path(country_en):
    safe = re.sub(r'[^\w]', '_', country_en)
    return os.path.join(OUTPUT_DIR, safe, f"{safe}_ebike_energy.csv")

def find_show_records_no_phone(countries=None, limit=None):
    """找到展会来源但缺电话的记录"""
    if countries is None:
        countries = PRIORITY_COUNTRIES
    
    records = []
    for country in countries:
        path = get_csv_path(country)
        if not os.path.exists(path):
            continue
        with open(path, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader):
                source = row.get('source', '')
                phone = row.get('phone', '').strip()
                if source.startswith('show:') and not phone:
                    records.append({
                        'row_index': i,
                        'country': country,
                        'company': row.get('company', ''),
                        'city': row.get('city', ''),
                        'category': row.get('category', ''),
                        'website': row.get('website', ''),
                        'address': row.get('address', ''),
                    })
    if limit:
        records = records[:limit]
    return records

def save_search_list(records, filename='_phone_search_list.json'):
    """保存需要搜索电话的公司列表"""
    path = os.path.join(OUTPUT_DIR, filename)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
    print(f"Saved {len(records)} records to search list: {filename}")
    return path

def update_phones_from_json(json_path):
    """
    从JSON文件更新电话号码
    JSON格式: [{"country": "United_States", "company": "ABC Inc", "phone": "+1 234 567 8900", "email": "info@abc.com", "website": "www.abc.com"}, ...]
    每条即时更新CSV
    """
    with open(json_path, 'r', encoding='utf-8') as f:
        updates = json.load(f)
    
    if not isinstance(updates, list):
        updates = [updates]
    
    updated = 0
    not_found = 0
    
    # 按国家分组
    by_country = {}
    for u in updates:
        c = u.get('country', '').strip()
        if c:
            by_country.setdefault(c, []).append(u)
    
    for country, items in by_country.items():
        path = get_csv_path(country)
        if not os.path.exists(path):
            print(f"  WARN: CSV not found for {country}")
            continue
        
        # 读取所有行
        with open(path, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            rows = list(reader)
        
        # 查找并更新
        for item in items:
            company_search = item.get('company', '').strip().lower()
            phone = item.get('phone', '').strip()
            email = item.get('email', '').strip()
            website = item.get('website', '').strip()
            
            if not company_search:
                continue
            
            found = False
            for row in rows:
                row_company = row.get('company', '').strip().lower()
                # 模糊匹配：公司名互相包含
                if (company_search in row_company or row_company in company_search) and row_company:
                    old_phone = row.get('phone', '').strip()
                    # 只更新展会来源且缺电话的记录，或所有缺电话的记录
                    if not old_phone and phone:
                        row['phone'] = phone
                        updated += 1
                        found = True
                        print(f"  UPDATED {country}: {item.get('company','')} -> {phone}")
                    elif email and not row.get('email', '').strip():
                        row['email'] = email
                    elif website and not row.get('website', '').strip():
                        row['website'] = website
                    break
            
            if not found:
                not_found += 1
        
        # 写回CSV
        with open(path, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
    
    print(f"\nPhone Enrich Summary:")
    print(f"  Updated: {updated}")
    print(f"  Not found: {not_found}")
    return {'updated': updated, 'not_found': not_found}


def generate_browser_search_tasks(records, batch_size=20):
    """生成browser_use搜索任务（每批20个公司）"""
    tasks = []
    for i in range(0, len(records), batch_size):
        batch = records[i:i+batch_size]
        company_list = "\n".join([f"- {r['company']} ({r['country']})" for r in batch])
        task = {
            'batch_id': i // batch_size + 1,
            'companies': batch,
            'instruction': (
                f"请在Google上搜索以下公司的电话号码和邮箱，每个公司搜索一次。\n"
                f"公司列表：\n{company_list}\n\n"
                f"对每个公司提取：company（公司名保持原样）、country、phone（电话号码，含国家代码）、email、website。\n"
                f"以JSON数组格式输出，每个对象包含字段：company, country, phone, email, website。\n"
                f"只输出JSON数据，不要解释。找不到的字段留空。"
            )
        }
        tasks.append(task)
    
    print(f"Generated {len(tasks)} search tasks for {len(records)} companies")
    return tasks


if __name__ == '__main__':
    os.chdir(OUTPUT_DIR)
    
    if len(os.sys.argv) > 1 and os.sys.argv[1] == 'update':
        # 从JSON文件更新电话
        json_file = os.sys.argv[2] if len(os.sys.argv) > 2 else '_phone_results.json'
        if os.path.exists(json_file):
            update_phones_from_json(json_file)
        else:
            print(f"File not found: {json_file}")
    else:
        # 生成搜索列表
        records = find_show_records_no_phone(limit=60)
        save_search_list(records)
        tasks = generate_browser_search_tasks(records, batch_size=20)
        # 保存任务
        with open('_phone_tasks.json', 'w', encoding='utf-8') as f:
            json.dump(tasks, f, ensure_ascii=False, indent=2)
        print(f"\nTop priority companies to enrich (first 20):")
        for r in records[:20]:
            print(f"  {r['country']}: {r['company']}")
