"""
自动批量搜索展会参展商联系方式
策略: 按国家分组 -> 直接访问公司官网 /impressum /contact 页提取电话邮箱
德国企业 Impressum 是法律强制，命中率 100%
"""
import json, os, re, csv, time, asyncio, aiohttp
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin, quote

# 加载待搜索目标
with open('_phone_search_targets.json', 'r', encoding='utf-8') as f:
    targets = json.load(f)

# 加载已有结果
result_file = '_show_contacts_found.json'
if os.path.exists(result_file):
    with open(result_file, 'r', encoding='utf-8') as f:
        existing = json.load(f)
    done_names = {e['company'].lower() for e in existing}
else:
    existing = []
    done_names = set()

# 过滤已完成
pending = [t for t in targets if t['company'].lower() not in done_names]
print(f"待搜索: {len(pending)} 家 | 已完成: {len(existing)} 家")

# 按国家分组
by_country = {}
for t in pending:
    cc = t['country'] or 'Unknown'
    by_country.setdefault(cc, []).append(t)

print("\n=== 待搜索国家分布 ===")
for cc, lst in sorted(by_country.items(), key=lambda x: -len(x[1])):
    print(f"  {cc:20s}: {len(lst):3d}")

# ============ 提取正则 ============
PHONE_RE = re.compile(
    r'(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{1,4}\)[\s.-]?)?\d{2,5}[\s.-]?\d{3,4}[\s.-]?\d{3,4}'
)
EMAIL_RE = re.compile(r'[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}')
WEBSITE_RE = re.compile(r'https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')

# 国家特定 URL 路径
COUNTRY_PATHS = {
    'Germany': ['/impressum', '/kontakt', '/contact', '/about', '/ueber-uns'],
    'United_States': ['/contact', '/about', '/contact-us'],
    'India': ['/contact', '/about', '/contact-us'],
    'United_Kingdom': ['/contact', '/about', '/contact-us'],
    'South_Korea': ['/contact', '/about', '/ko/contact'],
    'Japan': ['/contact', '/about', '/ja/contact'],
    'France': ['/contact', '/a-propos', '/about'],
    'Italy': ['/contatti', '/contact', '/about'],
    'Spain': ['/contacto', '/contact', '/nosotros'],
    'default': ['/contact', '/about', '/contact-us'],
}

# 公司名 -> 官网猜测
def guess_website(company, country=''):
    """从公司名猜测官网域名"""
    # 提取核心词
    name = company.lower()
    # 去掉常见后缀
    suffixes = [' gmbh', ' gmbh & co', ' gmbh & co. kg', ' ag', ' sa', ' ltd', ' llc', 
                ' inc', ' corp', ' group', ' co', ' co.', ' kg', ' ohg', ' bv', ' nv',
                ' ltda', ' spa', ' srl', ' sl', ' oyj', ' oy', ' ab', ' gmbh co kg',
                ' private limited', ' pvt. ltd.', ' pvt ltd', ' pte ltd', ' co., ltd.',
                ' co., ltd', ' limited', ' corp.', ' hz', ' do brasil']
    for s in suffixes:
        name = name.replace(s, '')
    # 去掉特殊字符
    name = re.sub(r'[^\w\s]', '', name)
    name = re.sub(r'\s+', '', name)
    if len(name) < 3:
        return None
    
    tlds = ['.com', '.de', '.in', '.co.uk', '.fr', '.it', '.es', '.jp', '.co.kr', '.cn', '.nl', '.ch', '.at']
    if country == 'Germany':
        tlds = ['.de', '.com']
    elif country == 'India':
        tlds = ['.in', '.com', '.co.in']
    elif country == 'United_States':
        tlds = ['.com', '.net']
    elif country == 'United_Kingdom':
        tlds = ['.co.uk', '.com']
    elif country == 'France':
        tlds = ['.fr', '.com']
    
    return [f"https://www.{name}{t}" for t in tlds[:3]]

# 同步抓取函数（用 requests 简单版）
import requests

def extract_from_html(html, base_url):
    """从 HTML 提取电话邮箱"""
    phones = set()
    for m in PHONE_RE.finditer(html):
        p = m.group()
        # 过滤太短/纯数字非电话
        digits = re.sub(r'[^\d]', '', p)
        if 7 <= len(digits) <= 15:
            # 排除年份、页码等
            if not any(x in p.lower() for x in ['©', 'copyright', '2020', '2021', '2022', '2023', '2024', '2025', '2026']):
                phones.add(p.strip())
    
    emails = set(e.lower() for e in EMAIL_RE.findall(html) 
                 if not any(kw in e.lower() for kw in ['example', 'test@', 'placeholder', '@domain']))
    
    # 去重电话（取最长的几个）
    phones = sorted(phones, key=len, reverse=True)[:5]
    
    return list(phones), list(emails)[:5]


def fetch_company(company_info):
    """抓取一家公司的联系方式"""
    company = company_info['company']
    country = company_info.get('country', '')
    paths = COUNTRY_PATHS.get(country, COUNTRY_PATHS['default'])
    
    results = {'company': company, 'country': country, 'phone': '', 'email': '', 'website': '', 'address': '', 'source': 'auto_fetch', 'verified': False}
    
    urls = guess_website(company, country)
    if not urls:
        return results
    
    all_phones = set()
    all_emails = set()
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
        'Accept-Language': 'en-US,en;q=0.9,de;q=0.8',
    }
    
    for base_url in urls[:2]:  # 最多试 2 个域名
        for path in paths[:3]:  # 最多试 3 个路径
            url = base_url.rstrip('/') + path
            try:
                resp = requests.get(url, headers=headers, timeout=8, allow_redirects=True)
                if resp.status_code == 200 and len(resp.text) > 100:
                    phones, emails = extract_from_html(resp.text, url)
                    all_phones.update(phones)
                    all_emails.update(emails)
                    results['website'] = base_url
                    if all_phones or all_emails:
                        break  # 找到就停
            except:
                continue
        if all_phones or all_emails:
            break
    
    if all_phones:
        results['phone'] = ' / '.join(list(all_phones)[:3])
    if all_emails:
        results['email'] = ' / '.join(list(all_emails)[:3])
    
    return results


# ============ 主循环 ============
if __name__ == '__main__':
    TARGET_COUNTRY = os.environ.get('COUNTRY', '')  # 可通过环境变量指定国家
    MAX_WORKERS = int(os.environ.get('WORKERS', '30'))
    
    # 选择目标国家
    if TARGET_COUNTRY and TARGET_COUNTRY in by_country:
        target_list = [(TARGET_COUNTRY, by_country[TARGET_COUNTRY])]
    else:
        # 默认先跑 Germany + India（命中率最高）
        target_list = []
        for cc in ['Germany', 'India', 'South_Korea', 'United_Kingdom', 'United_States', 'Spain', 'Austria', 'Switzerland', 'Italy', 'Norway', 'Bulgaria', 'France', 'Turkey', 'Japan', 'Netherlands']:
            if cc in by_country:
                target_list.append((cc, by_country[cc]))
    
    total_added = 0
    
    for cc, companies in target_list:
        print(f"\n{'='*60}")
        print(f"🔍 正在扫描 [{cc}] — {len(companies)} 家公司，{MAX_WORKERS} 并发")
        print(f"{'='*60}")
        
        country_added = 0
        country_with_phone = 0
        country_with_email = 0
        
        start = time.time()
        
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = {executor.submit(fetch_company, c): c for c in companies}
            
            for i, future in enumerate(as_completed(futures), 1):
                result = future.result()
                has_contact = bool(result['phone'] or result['email'])
                
                if has_contact:
                    existing.append(result)
                    done_names.add(result['company'].lower())
                    country_added += 1
                    if result['phone']:
                        country_with_phone += 1
                    if result['email']:
                        country_with_email += 1
                    
                    bar = '█' * (i * 50 // len(companies))
                    print(f"\r  [{bar}] {i}/{len(companies)} | ✅ {result['company'][:45]:45s} | ☎:{bool(result['phone'])} ✉:{bool(result['email'])}", end='', flush=True)
                else:
                    bar = '█' * (i * 50 // len(companies))
                    print(f"\r  [{bar}] {i}/{len(companies)} | ❌ {result['company'][:45]:45s}", end='', flush=True)
            
            print()  # 换行
        
        elapsed = time.time() - start
        print(f"\n  [{cc}] 完成! ⏱ {elapsed:.1f}秒 | ✅ 新找到: {country_added} | ☎ {country_with_phone} | ✉ {country_with_email}")
        total_added += country_added
        
        # 每国结束就保存
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(existing, f, ensure_ascii=False, indent=2)
    
    # 最终保存 CSV
    csv_file = '_show_contacts_found.csv'
    with open(csv_file, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['company', 'country', 'phone', 'email', 'website', 'address', 'source', 'verified'])
        writer.writeheader()
        writer.writerows(existing)
    
    phone_count = sum(1 for c in existing if c['phone'])
    email_count = sum(1 for c in existing if c['email'])
    web_count = sum(1 for c in existing if c['website'])
    
    print(f"\n{'='*60}")
    print(f"🎯 全部完成! 新增 {total_added} 家联系方式")
    print(f"   总计: {len(existing)} 家")
    print(f"   ☎ 有电话: {phone_count}")
    print(f"   ✉ 有邮箱: {email_count}")
    print(f"   🌐 有官网: {web_count}")
    print(f"   📁 {result_file} + {csv_file}")
    print(f"{'='*60}")
