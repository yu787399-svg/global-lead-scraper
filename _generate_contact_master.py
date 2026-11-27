"""
生成统一的联系总表 — 方便销售直接联系
字段: 优先级 | 地区 | 国家 | 公司名 | 电话 | 邮箱 | 官网 | 地址 | 类别 | 来源
只保留有电话或邮箱的企业（没联系方式的没用）
按俄罗斯邻国 → 中东 → 欧洲 → 其他 排序
"""
import os, csv, json, re
from datetime import datetime

BASE = r"."
OUTPUT = os.path.join(BASE, "_联系总表_高优先级.csv")

# 定义优先级顺序
PRIORITY = {
    # 🔴 最高 — 俄罗斯邻国
    'Russia': 1, 'Belarus': 1, 'Ukraine': 1, 'Kazakhstan': 1, 
    'Poland': 1, 'Lithuania': 1, 'Latvia': 1, 'Estonia': 1,
    'Finland': 1,
    # 🟠 高 — 中东
    'UAE': 2, 'Saudi_Arabia': 2, 'Israel': 2, 'Turkey': 2,
    'Egypt': 2, 'Romania': 2, 'Czech': 2,
    # 🟡 中 — 欧洲储能强国
    'Germany': 3, 'Netherlands': 3, 'Sweden': 3, 'Norway': 3,
    'Denmark': 3, 'Austria': 3, 'Switzerland': 3, 'UK': 3,
    'France': 3, 'Spain': 3, 'Italy': 3, 'Belgium': 3,
    'Slovenia': 3, 'Croatia': 3, 'Bulgaria': 3,
    # 🟢 其他
    'United_States': 4, 'India': 4, 'China': 4, 'Japan': 4,
    'South_Korea': 4, 'Australia': 4, 'Brazil': 4, 'Mexico': 4,
    'Canada': 4, 'Singapore': 4, 'Ireland': 4,
}

# 地区分组
REGION = {
    'Russia': '俄罗斯邻国', 'Belarus': '俄罗斯邻国', 'Ukraine': '俄罗斯邻国',
    'Kazakhstan': '俄罗斯邻国', 'Poland': '俄罗斯邻国', 'Lithuania': '俄罗斯邻国',
    'Latvia': '俄罗斯邻国', 'Estonia': '俄罗斯邻国', 'Finland': '俄罗斯邻国',
    'UAE': '中东', 'Saudi_Arabia': '中东', 'Israel': '中东', 'Turkey': '中东',
    'Egypt': '中东', 'Romania': '中东', 'Czech': '中东',
    'Germany': '欧洲', 'Netherlands': '欧洲', 'Sweden': '欧洲', 'Norway': '欧洲',
    'Denmark': '欧洲', 'Austria': '欧洲', 'Switzerland': '欧洲', 'UK': '欧洲',
    'France': '欧洲', 'Spain': '欧洲', 'Italy': '欧洲', 'Belgium': '欧洲',
    'Slovenia': '欧洲', 'Croatia': '欧洲', 'Bulgaria': '欧洲',
    'United_States': '美洲', 'Canada': '美洲', 'Brazil': '美洲', 'Mexico': '美洲',
    'India': '亚太', 'China': '亚太', 'Japan': '亚太', 'South_Korea': '亚太',
    'Australia': '亚太', 'Singapore': '亚太', 'Ireland': '欧洲',
}


def normalize_country(name):
    return re.sub(r'[^\w]', '_', (name or '').replace(' ', '_'))


# ============ 收集所有数据 ============
all_records = {}  # key: (country, company)

# 1. 从所有国家文件夹的 _directory.csv 和 _ebike_energy.csv 收集
for dirname in os.listdir(BASE):
    dirpath = os.path.join(BASE, dirname)
    if not os.path.isdir(dirpath):
        continue
    
    country = normalize_country(dirname)
    
    for fname in os.listdir(dirpath):
        if not fname.endswith('.csv'):
            continue
        
        fpath = os.path.join(dirpath, fname)
        try:
            with open(fpath, 'r', encoding='utf-8-sig') as f:
                for row in csv.DictReader(f):
                    company = (row.get('company') or row.get('Company') or '').strip()
                    phone = (row.get('phone') or row.get('Phone') or '').strip()
                    email = (row.get('email') or row.get('Email') or '').strip()
                    website = (row.get('website') or row.get('Website') or '').strip()
                    address = (row.get('address') or row.get('Address') or '').strip()
                    category = (row.get('category') or row.get('Category') or '').strip()
                    source = (row.get('source') or row.get('Source') or fname).strip()
                    
                    if not company:
                        continue
                    
                    key = (country, company.lower())
                    if key not in all_records:
                        all_records[key] = {
                            'country': country,
                            'company': company,
                            'phone': phone, 'email': email, 'website': website,
                            'address': address, 'category': category, 'source': source,
                        }
                    else:
                        # 合并，取最完整的
                        existing = all_records[key]
                        if not existing['phone'] and phone: existing['phone'] = phone
                        if not existing['email'] and email: existing['email'] = email
                        if not existing['website'] and website: existing['website'] = website
                        if not existing['address'] and address: existing['address'] = address
        except:
            pass

# 2. 从展会联系 CSV 收集
show_files = [
    ('_show_contacts_found.csv', ''),
]
for fname, country in show_files:
    fpath = os.path.join(BASE, fname)
    if not os.path.exists(fpath):
        continue
    try:
        with open(fpath, 'r', encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                company = (row.get('company') or '').strip()
                if not company:
                    continue
                cc = normalize_country(row.get('country', country))
                if not cc:
                    continue
                
                key = (cc, company.lower())
                if key not in all_records:
                    all_records[key] = {
                        'country': cc, 'company': company,
                        'phone': row.get('phone', '').strip(),
                        'email': row.get('email', '').strip(),
                        'website': row.get('website', '').strip(),
                        'address': row.get('address', '').strip(),
                        'category': row.get('category', '展会参展商'),
                        'source': '展会参展商',
                    }
    except:
        pass

# ============ 过滤 + 排序 ============
# 只保留有电话或邮箱的
has_contact = [r for r in all_records.values() if r['phone'] or r['email']]

# 补充 priority + region
for r in has_contact:
    r['priority'] = PRIORITY.get(r['country'], 9)
    r['region'] = REGION.get(r['country'], '其他')
    r['has_phone'] = bool(r['phone'])
    r['has_email'] = bool(r['email'])
    r['has_website'] = bool(r['website'])

# 排序: priority → region → country → company
has_contact.sort(key=lambda x: (
    x['priority'], 
    {'俄罗斯邻国': 0, '中东': 1, '欧洲': 2, '美洲': 3, '亚太': 4, '其他': 5}.get(x['region'], 6),
    x['country'],
    x['company']
))

# ============ 生成最终表 ============
FIELDS_OUTPUT = [
    '优先级', '地区', '国家', '公司名', 
    '电话', '邮箱', '官网', '地址', 
    '类别', '来源'
]

with open(OUTPUT, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(FIELDS_OUTPUT)
    
    for r in has_contact:
        priority_label = {1: '🔴最高', 2: '🟠高', 3: '🟡中', 4: '🟢其他', 9: '⚪'}.get(r['priority'], '⚪')
        
        w.writerow([
            priority_label,
            r['region'],
            r['country'].replace('_', ' '),
            r['company'],
            r['phone'],
            r['email'],
            r['website'],
            r['address'],
            r['category'],
            r['source'],
        ])

# ============ 打印统计 ============
print("=" * 70)
print("📋 联系总表 — 高优先级客户（有电话或邮箱）")
print("=" * 70)
print(f"📄 输出文件: {OUTPUT}")
print(f"   共 {len(has_contact)} 家企业（有电话或邮箱）")

# 按优先级统计
for p in [1, 2, 3, 4]:
    subset = [r for r in has_contact if r['priority'] == p]
    phone_count = sum(1 for r in subset if r['has_phone'])
    email_count = sum(1 for r in subset if r['has_email'])
    label = {1: '🔴俄罗斯邻国', 2: '🟠中东', 3: '🟡欧洲', 4: '🟢其他'}.get(p)
    print(f"\n{label}: {len(subset)} 家 | ☎{phone_count} ✉{email_count}")
    
    # 按国家显示 TOP 8
    country_counts = {}
    for r in subset:
        cc = r['country'].replace('_', ' ')
        country_counts[cc] = country_counts.get(cc, 0) + 1
    
    top_countries = sorted(country_counts.items(), key=lambda x: -x[1])[:8]
    for cc, cnt in top_countries:
        print(f"   {cc:20s}: {cnt}")

# 完整四件套
four_piece = [r for r in has_contact if r['phone'] and r['email'] and r['website'] and r['address']]
print(f"\n{'='*70}")
print(f"⭐ 完整四件套（电话+邮箱+官网+地址）: {len(four_piece)} 家")
print(f"{'='*70}")

print(f"\n✅ Excel/WPS 直接打开: {OUTPUT}")
print("   🔴红色=俄罗斯邻国(最高优先) 🟠橙色=中东 🟡黄色=欧洲")
