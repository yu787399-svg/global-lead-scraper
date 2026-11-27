"""
300 并发异步自动抓取展会参展商联系方式
用 aiohttp + asyncio 真正实现高并发
"""
import json, os, re, csv, time, asyncio, aiohttp, random

# ============ 加载数据 ============
with open('_phone_search_targets.json', 'r', encoding='utf-8') as f:
    targets = json.load(f)

result_file = '_show_contacts_found.json'
if os.path.exists(result_file):
    with open(result_file, 'r', encoding='utf-8') as f:
        existing = json.load(f)
    done_names = {e['company'].lower() for e in existing}
else:
    existing, done_names = [], set()

pending = [t for t in targets if t['company'].lower() not in done_names]
print(f"待搜索: {len(pending)} 家 | 已完成: {len(existing)} 家")

# ============ 正则 ============
PHONE_RE = re.compile(r'(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{1,4}\)[\s.-]?)?\d{2,5}[\s.-]?\d{3,4}[\s.-]?\d{3,4}')
EMAIL_RE = re.compile(r'[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}')

# 国家 TLD 优先级
COUNTRY_TLDS = {
    'Germany': ['.de', '.com'],
    'India': ['.in', '.com', '.co.in'],
    'United_States': ['.com', '.net'],
    'United_Kingdom': ['.co.uk', '.com'],
    'South_Korea': ['.co.kr', '.com'],
    'Japan': ['.jp', '.com'],
    'France': ['.fr', '.com'],
    'Italy': ['.it', '.com'],
    'Spain': ['.es', '.com'],
    'Austria': ['.at', '.com'],
    'Switzerland': ['.ch', '.com'],
    'Netherlands': ['.nl', '.com'],
    'Belgium': ['.be', '.com'],
    'Norway': ['.no', '.com'],
    'Sweden': ['.se', '.com'],
    'Denmark': ['.dk', '.com'],
    'default': ['.com', '.de', '.in'],
}

CONTACT_PATHS = ['/contact', '/contact-us', '/about', '/impressum', '/kontakt', '/standort', '/locations']

# ============ 官网猜测 ============
def guess_domains(company, country=''):
    name = company.lower()
    # 去后缀
    suffixes = [' gmbh & co. kg', ' gmbh & co kg', ' gmbh & co', ' private limited', ' pvt. ltd.', 
                ' pvt ltd', ' pte ltd', ' co., ltd.', ' co.,ltd', ' limited', ' ltda',
                ' gmbh', ' ag', ' sa', ' ltd', ' llc', ' inc', ' corp.', ' corp',
                ' group', ' co.', ' co', ' kg', ' ohg', ' bv', ' nv', ' spa', ' srl',
                ' sl', ' oyj', ' oy', ' ab', ' gmbhco', ' s.a.', ' do brasil', ' hz']
    for s in suffixes:
        name = name.replace(s, ' ')
    name = re.sub(r'[^\w\s]', '', name)
    name = re.sub(r'\s+', '', name)
    if len(name) < 3 or len(name) > 30:
        return []
    name = name.strip()
    
    tlds = COUNTRY_TLDS.get(country, COUNTRY_TLDS['default'])
    domains = [f"https://www.{name}{t}" for t in tlds]
    return domains[:3]


async def fetch_one(session, company_info, sem):
    """异步抓取一家公司"""
    company = company_info['company']
    country = company_info.get('country', '')
    domains = guess_domains(company, country)
    
    result = {
        'company': company,
        'country': country,
        'phone': '', 'email': '', 'website': '', 'address': '',
        'source': 'auto_fetch_async', 'verified': False
    }
    
    if not domains:
        return result, False
    
    all_phones, all_emails = set(), set()
    
    async with sem:  # 并发控制
        for domain in domains:
            for path in CONTACT_PATHS[:4]:
                url = domain.rstrip('/') + path
                try:
                    async with session.get(url, timeout=aiohttp.ClientTimeout(total=6), allow_redirects=True) as resp:
                        if resp.status == 200:
                            text = await resp.text(errors='ignore')
                            if len(text) > 200:
                                # 提取电话
                                for m in PHONE_RE.finditer(text):
                                    p = m.group()
                                    digits = re.sub(r'[^\d]', '', p)
                                    if 7 <= len(digits) <= 15:
                                        all_phones.add(p.strip())
                                # 提取邮箱
                                for e in EMAIL_RE.findall(text):
                                    el = e.lower()
                                    if not any(k in el for k in ['example', 'test@', 'placeholder', '@domain']):
                                        all_emails.add(el)
                                if all_phones or all_emails:
                                    result['website'] = domain
                                    break  # 找到就停
                except Exception:
                    continue
            if all_phones or all_emails:
                break
    
    if all_phones:
        result['phone'] = ' / '.join(sorted(all_phones, key=len, reverse=True)[:3])
    if all_emails:
        result['email'] = ' / '.join(list(all_emails)[:3])
    
    has = bool(result['phone'] or result['email'])
    return result, has


async def main():
    CONCURRENCY = 300
    sem = asyncio.Semaphore(CONCURRENCY)
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        'Accept-Language': 'en-US,en;q=0.9,de;q=0.8',
    }
    
    connector = aiohttp.TCPConnector(limit=CONCURRENCY, limit_per_host=3)
    
    print(f"\n🚀 启动! 并发: {CONCURRENCY} | 待抓取: {len(pending)} 家")
    print(f"   按国家分组: ", end='')
    from collections import Counter
    cnt = Counter(t['country'] or '?' for t in pending)
    for c, n in cnt.most_common(5):
        print(f"{c}:{n} ", end='')
    print(f"...\n")
    
    start = time.time()
    found = 0
    phone_cnt = 0
    email_cnt = 0
    
    async with aiohttp.ClientSession(headers=headers, connector=connector) as session:
        tasks = [fetch_one(session, c, sem) for c in pending]
        done_count = 0
        
        for coro in asyncio.as_completed(tasks):
            result, has_contact = await coro
            done_count += 1
            
            if has_contact:
                existing.append(result)
                done_names.add(result['company'].lower())
                found += 1
                if result['phone']: phone_cnt += 1
                if result['email']: email_cnt += 1
            
            if done_count % 50 == 0 or done_count == len(pending):
                bar = '█' * (done_count * 40 // len(pending))
                elapsed = time.time() - start
                rate = done_count / elapsed if elapsed > 0 else 0
                print(f"\r  [{bar}] {done_count}/{len(pending)} | ✅{found} ☎{phone_cnt} ✉{email_cnt} | {rate:.1f}/s", end='', flush=True)
    
    elapsed = time.time() - start
    print(f"\n\n  ⏱ 耗时 {elapsed:.1f}秒 | 📊 命中率 {found}/{len(pending)} = {found/len(pending)*100:.1f}%")
    
    # 保存
    with open(result_file, 'w', encoding='utf-8') as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)
    
    csv_file = '_show_contacts_found.csv'
    with open(csv_file, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['company', 'country', 'phone', 'email', 'website', 'address', 'source', 'verified'])
        writer.writeheader()
        writer.writerows(existing)
    
    p = sum(1 for c in existing if c['phone'])
    e = sum(1 for c in existing if c['email'])
    w = sum(1 for c in existing if c['website'])
    
    print(f"\n{'='*50}")
    print(f"✅ 全部完成!")
    print(f"   总计: {len(existing)} 家 (新增 {found})")
    print(f"   ☎ 有电话: {p}")
    print(f"   ✉ 有邮箱: {e}")
    print(f"   🌐 有官网: {w}")
    print(f"   📁 JSON: {result_file}")
    print(f"   📁 CSV:  {csv_file}")
    print(f"{'='*50}")


if __name__ == '__main__':
    asyncio.run(main())
