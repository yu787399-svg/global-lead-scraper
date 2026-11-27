"""
增强版 300 并发爬虫 v2 — 汇总所有来源 URL 抓联系方式
来源: Google Maps (browser_use) + 目录站 CSV + WebSearch 企业 + 展会参展商
"""
import os, re, csv, json, time, asyncio, aiohttp
from datetime import datetime

BASE = r"."

PHONE_RE = re.compile(
    r'(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{1,4}\)[\s.-]?)?\d{2,5}[\s.-]?\d{3,4}[\s.-]?\d{3,4}'
)
EMAIL_RE = re.compile(r'[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}')

CONTACT_PATHS = ['/contact', '/contact-us', '/about', '/impressum', '/imprint', 
                 '/kontakt', '/sobre', '/chi-siamo', '/company', '/locations']


def extract_contacts(html):
    phones, emails = set(), set()
    for m in PHONE_RE.finditer(html):
        p = m.group()
        digits = re.sub(r'[^\d+]', '', p)
        if 7 <= len(digits) <= 15:
            if not any(x in p.lower() for x in ['©', 'copyright', '2020', '2021', '2022', '2023', '2024', '2025', '2026', 'privacy', 'terms']):
                phones.add(p.strip())
    for e in EMAIL_RE.findall(html):
        el = e.lower()
        if not any(k in el for k in ['example', 'test@', 'placeholder', '@domain']):
            emails.add(el)
    return list(phones)[:5], list(emails)[:5]


async def fetch_one(session, base_url, sem):
    results = {'website': base_url, 'phone': '', 'email': ''}
    if not base_url.startswith('http'):
        return results
    
    all_phones, all_emails = set(), set()
    
    async with sem:
        for path in CONTACT_PATHS[:5]:
            url = base_url.rstrip('/') + path
            try:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=5), allow_redirects=True) as resp:
                    if resp.status == 200:
                        text = await resp.text(errors='ignore')
                        if len(text) > 200:
                            phones, emails = extract_contacts(text)
                            all_phones.update(phones)
                            all_emails.update(emails)
                            if all_phones and all_emails:
                                break
            except:
                continue
    
    if all_phones:
        results['phone'] = ' / '.join(sorted(all_phones, key=len, reverse=True)[:3])
    if all_emails:
        results['email'] = ' / '.join(list(all_emails)[:3])
    
    return results


async def run(url_list, concurrency=300):
    sem = asyncio.Semaphore(concurrency)
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        'Accept-Language': 'en-US,en;q=0.9',
    }
    connector = aiohttp.TCPConnector(limit=concurrency, limit_per_host=3)
    
    print(f"\n🚀 300 并发异步抓取! 待抓: {len(url_list)} 家官网")
    start = time.time()
    results = []
    
    async with aiohttp.ClientSession(headers=headers, connector=connector) as session:
        tasks = [fetch_one(session, url, sem) for url in url_list]
        done_count = 0
        found_count = 0
        
        for coro in asyncio.as_completed(tasks):
            r = await coro
            done_count += 1
            if r['phone'] or r['email']:
                results.append(r)
                found_count += 1
            
            if done_count % 50 == 0 or done_count == len(url_list):
                bar = '█' * (done_count * 40 // len(url_list))
                elapsed = time.time() - start
                rate = done_count / elapsed if elapsed > 0 else 0
                print(f"\r  [{bar}] {done_count}/{len(url_list)} | ✅{found_count} | {rate:.1f}/s", end='', flush=True)
    
    elapsed = time.time() - start
    print(f"\n  ⏱ {elapsed:.1f}s | 📊 命中率 {len(results)}/{len(url_list)} = {len(results)/max(len(url_list),1)*100:.1f}%")
    return results


# ============ 汇总所有 URL ============
def collect_all_urls():
    all_urls = {}  # url -> (company, country, existing_data)
    
    # 1. 从所有国家 CSV 提取
    for fname in os.listdir(BASE):
        if not fname.endswith('.csv'):
            continue
        fpath = os.path.join(BASE, fname)
        
        # 检查是否在国家文件夹
        if os.path.isdir(fpath) or '_show' in fname or '_result_' in fname or '_directory_crawl' in fname or '_global' in fname:
            continue
        
        try:
            with open(fpath, 'r', encoding='utf-8-sig') as f:
                for row in csv.DictReader(f):
                    website = (row.get('website') or '').strip()
                    company = row.get('company', '')
                    country = row.get('country', '')
                    phone = row.get('phone', '')
                    email = row.get('email', '')
                    
                    if not website or not website.startswith('http'):
                        continue
                    
                    url = website.rstrip('/')
                    if url not in all_urls:
                        all_urls[url] = {
                            'company': company, 'country': country,
                            'phone': phone, 'email': email, 'website': url,
                            'address': row.get('address', ''), 'category': row.get('category', ''),
                            'csv_file': fname
                        }
                    else:
                        # 合并
                        existing = all_urls[url]
                        if not existing['phone'] and phone: existing['phone'] = phone
                        if not existing['email'] and email: existing['email'] = email
        except:
            pass
    
    # 2. 从 WebSearch 保存的文件
    for fname in ['_company_urls_master.json', '_urls_to_crawl.json']:
        fpath = os.path.join(BASE, fname)
        if not os.path.exists(fpath):
            continue
        try:
            with open(fpath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, str):
                        url = item.rstrip('/')
                        if url.startswith('http') and url not in all_urls:
                            all_urls[url] = {'company': '', 'country': '', 'phone': '', 'email': '', 'website': url}
                    elif isinstance(item, dict):
                        url = (item.get('website') or '').rstrip('/')
                        if url and url.startswith('http'):
                            if url not in all_urls:
                                all_urls[url] = {
                                    'company': item.get('company', ''),
                                    'country': item.get('country', ''),
                                    'phone': item.get('phone', ''),
                                    'email': item.get('email', ''),
                                    'website': url,
                                    'address': item.get('address', ''),
                                    'category': item.get('category', '')
                                }
        except:
            pass
    
    return all_urls


def save_results(all_urls, crawl_results):
    """把爬取结果合并回 CSV"""
    url_to_crawl = {r['website']: r for r in crawl_results}
    
    # 合并数据
    merged = []
    for url, data in all_urls.items():
        crawl = url_to_crawl.get(url, {})
        if crawl:
            if crawl.get('phone') and not data.get('phone'):
                data['phone'] = crawl['phone']
            if crawl.get('email') and not data.get('email'):
                data['email'] = crawl['email']
        merged.append(data)
    
    # 保存到对应国家 CSV
    by_country = {}
    for r in merged:
        cc = (r.get('country') or 'Unknown').replace(' ', '_')
        by_country.setdefault(cc, []).append(r)
    
    FIELDS = ['country','city','company','phone','email','website','category','image_url','address','rating','reviews','source','first_seen']
    
    print(f"\n📁 保存到 {len(by_country)} 个国家文件夹...")
    
    total_added = 0
    for cc, records in sorted(by_country.items(), key=lambda x: -len(x[1])):
        safe_cc = re.sub(r'[^\w]', '_', cc)
        country_dir = os.path.join(BASE, safe_cc)
        os.makedirs(country_dir, exist_ok=True)
        
        # 写 directory.csv 和 _ebike_energy.csv
        for suffix in ['_directory.csv', '_ebike_energy.csv']:
            csv_path = os.path.join(country_dir, f'{safe_cc}{suffix}')
            
            existing = []
            if os.path.exists(csv_path):
                with open(csv_path, 'r', encoding='utf-8-sig') as f:
                    existing = list(csv.DictReader(f))
            
            existing_keys = {(r['company'].lower(), (r.get('phone') or '').lower()) for r in existing}
            
            added = 0
            for rec in records:
                key = (rec.get('company', '').lower(), rec.get('phone', '').lower())
                if rec.get('company') and key not in existing_keys:
                    existing_keys.add(key)
                    row = {
                        'country': cc, 'city': rec.get('city', ''),
                        'company': rec.get('company', ''),
                        'phone': rec.get('phone', ''), 'email': rec.get('email', ''),
                        'website': rec.get('website', ''),
                        'category': rec.get('category', '综合'),
                        'image_url': '', 'address': rec.get('address', ''),
                        'rating': '', 'reviews': '',
                        'source': rec.get('source', 'directory_crawl'),
                        'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    }
                    existing.append(row)
                    added += 1
            
            with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
                w = csv.DictWriter(f, fieldnames=FIELDS)
                w.writeheader()
                w.writerows(existing)
            
            if suffix == '_directory.csv':
                print(f"  ✅ {cc:20s}: +{added:3d}新 ({len(existing):4d}总)")
                total_added += added
    
    # 保存全局 JSON
    global_json = os.path.join(BASE, '_all_companies_merged.json')
    with open(global_json, 'w', encoding='utf-8') as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    
    # 统计
    total = len(merged)
    with_phone = sum(1 for r in merged if r.get('phone'))
    with_email = sum(1 for r in merged if r.get('email'))
    
    print(f"\n{'='*60}")
    print(f"🎯 全局汇总! {total} 家企业")
    print(f"   ☎ 有电话: {with_phone} ({with_phone/max(total,1)*100:.1f}%)")
    print(f"   ✉ 有邮箱: {with_email} ({with_email/max(total,1)*100:.1f}%)")
    print(f"{'='*60}")
    
    return total


# ============ 主流程 ============
if __name__ == '__main__':
    print("=" * 60)
    print("🌐 增强版 300 并发目录站爬虫 v2")
    print("=" * 60)
    
    # 1. 汇总所有 URL
    print("\n📚 第1步: 汇总所有来源 URL...")
    all_urls = collect_all_urls()
    urls_to_crawl = [u for u, d in all_urls.items() if d['website'] and d['website'].startswith('http')]
    print(f"   共收集 {len(urls_to_crawl)} 个企业官网 URL")
    
    # 2. 跑 300 并发
    if urls_to_crawl:
        crawl_results = asyncio.run(run(urls_to_crawl, concurrency=300))
        
        # 3. 合并保存
        print(f"\n📦 第2步: 合并爬取结果到国家文件夹...")
        total = save_results(all_urls, crawl_results)
    else:
        print("❌ 没有 URL 可抓!")
