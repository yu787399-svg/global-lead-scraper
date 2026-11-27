"""
300 并发异步目录站 + 企业官网 爬虫
分两步:
  1. WebSearch 拿各国电动车/储能企业 URL 列表
  2. aiohttp 300 并发抓企业官网 /contact /impressum 页提取 phone/email
按国家保存到 btd_data/[Country]/[Country]_directory.csv

目录站映射:
  India → indiamart.com, tradeindia.com, zaubacorp.com
  Germany → firmenwissen.de, handelsregister.de
  UK → yell.com, thomsonlocal.com
  France → pagesjaunes.fr
  Spain → paginasamarillas.es
  Italy → paginebianche.it
  Japan → townpage.jp
  Brazil → guiamais.com.br
  Australia → truelocal.com.au
  South_Korea → kbiz.or.kr
  USA → yelp.com, manta.com
"""

import os, re, csv, json, time, asyncio, aiohttp
from datetime import datetime
from urllib.parse import urljoin, quote

BASE = r"."

# ============ 国家关键词映射 ============
COUNTRY_QUERIES = {
    "India": [
        "lithium battery manufacturer India site:indiamart.com",
        "energy storage warehouse India site:indiamart.com",
        "electric vehicle battery company India site:indiamart.com",
        "solar battery supplier India site:tradeindia.com",
        "battery recycling plant India site:indiamart.com",
        "EV charger manufacturer India site:indiamart.com",
    ],
    "Germany": [
        "Batterie Großhandel Deutschland site:firmenwissen.de",
        "Energiespeicher Firma Deutschland site:firmenwissen.de",
        "Elektrofahrzeug Batterie Hersteller Deutschland",
        "Batterie Recycling Anlage Deutschland site:handelsregister.de",
    ],
    "United_Kingdom": [
        "energy storage battery company UK site:yell.com",
        "battery warehouse distributor UK site:thomsonlocal.com",
        "electric vehicle battery manufacturer UK",
        "solar battery installer UK site:yell.com",
    ],
    "France": [
        "entreprise batterie stockage énergie France site:pagesjaunes.fr",
        "entrepôt batterie lithium France",
        "fabricant batterie véhicule électrique France",
    ],
    "Spain": [
        "empresa batería almacenamiento energía España site:paginasamarillas.es",
        "almacén batería litio España",
        "fabricante batería vehículo eléctrico España",
    ],
    "Italy": [
        "azienda batteria stoccaggio energia Italia site:paginebianche.it",
        "magazzino batteria litio Italia",
        "produttore batteria veicolo elettrico Italia",
    ],
    "Japan": [
        "リチウム電池メーカー 日本 site:townpage.jp",
        "蓄電システム会社 日本",
        "EVバッテリー製造業 日本",
    ],
    "Brazil": [
        "empresa bateria armazenamento energia Brasil site:guiamais.com.br",
        "bateria lítio distribuidor Brasil",
        "fabricante bateria veículo elétrico Brasil",
    ],
    "Australia": [
        "battery storage company Australia site:truelocal.com.au",
        "lithium battery warehouse Australia",
        "electric vehicle battery manufacturer Australia",
    ],
    "South_Korea": [
        "리튬 배터리 제조업체 한국",
        "에너지 저장 시스템 기업 한국",
        "전기차 배터리 회사 한국 site:kbiz.or.kr",
    ],
    "United_States": [
        "lithium battery distributor warehouse USA site:manta.com",
        "energy storage company USA site:yelp.com",
        "electric vehicle battery manufacturer USA",
        "solar battery installer warehouse USA",
    ],
    "Canada": [
        "battery storage company Canada",
        "lithium battery warehouse Canada",
        "EV battery manufacturer Canada",
    ],
    "Mexico": [
        "empresa batería almacenamiento energía México",
        "distribuidor batería litio México",
        "fabricante vehículo eléctrico México",
    ],
    "Russia": [
        "аккумулятор склад энергия Россия",
        "литиевая батарея производитель Россия",
        "электромобиль аккумулятор компания",
    ],
    "Netherlands": [
        "batterij energieopslag bedrijf Nederland",
        "lithium batterij groothandel Nederland",
        "elektrische auto batterij fabrikant Nederland",
    ],
    "Poland": [
        "akumulator magazyn energii Polska",
        "producent baterii litowych Polska",
        "firma baterii pojazdów elektrycznych",
    ],
    "Austria": [
        "Batterie Großhandel Österreich",
        "Energiespeicher Firma Österreich",
        "Lithium Batterie Hersteller Österreich",
    ],
    "Switzerland": [
        "Batterie Lager Schweiz",
        "Energiespeicher Unternehmen Schweiz",
        "Elektrofahrzeug Batterie Lieferant",
    ],
    "Sweden": [
        "batterilager företag Sverige",
        "energilagring batteri Sverige",
        "elektrisk bil batteri tillverkare",
    ],
    "Belgium": [
        "batterij groothandel België",
        "energieopslag batterij bedrijf België",
        "elektrische auto batterij leverancier",
    ],
}

# ============ 提取正则 ============
PHONE_RE = re.compile(
    r'(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{1,4}\)[\s.-]?)?\d{2,5}[\s.-]?\d{3,4}[\s.-]?\d{3,4}'
)
EMAIL_RE = re.compile(r'[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}')

# 企业官网要抓取的路径
CONTACT_PATHS = [
    '/contact', '/contact-us', '/about', '/about-us', 
    '/impressum', '/imprint', '/kontakt', '/sobre', '/chi-siamo',
    '/company', '/locations', '/suppliers', '/download',
    '/service', '/support', '/careers', '/news',
]


def extract_contacts(html, base_url):
    """从 HTML 提取电话和邮箱"""
    phones, emails = set(), set()
    
    # 提取电话
    for m in PHONE_RE.finditer(html):
        p = m.group()
        digits = re.sub(r'[^\d+]', '', p)
        if 7 <= len(digits) <= 15:
            # 排除年份、验证码
            if not any(x in p for x in ['©', 'copyright', '©', '2020', '2021', '2022', '2023', '2024', '2025', '2026', 'Privacy', 'Terms']):
                phones.add(p.strip())
    
    # 提取邮箱
    for e in EMAIL_RE.findall(html):
        el = e.lower()
        if not any(k in el for k in ['example', 'test@', 'placeholder', '@domain', '@gmail', '@yahoo', '@hotmail', '@outlook']):
            emails.add(el)
    
    return list(phones)[:5], list(emails)[:5]


async def fetch_company(session, base_url, sem):
    """异步抓取一家企业官网的联系页"""
    results = {'website': base_url, 'phone': '', 'email': '', 'pages_tried': 0, 'pages_found': 0}
    
    if not base_url.startswith('http'):
        return results
    
    all_phones, all_emails = set(), set()
    
    async with sem:
        for path in CONTACT_PATHS[:4]:  # 最多试4个路径
            url = base_url.rstrip('/') + path
            results['pages_tried'] += 1
            try:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=6), allow_redirects=True) as resp:
                    if resp.status == 200:
                        text = await resp.text(errors='ignore')
                        if len(text) > 100:
                            phones, emails = extract_contacts(text, url)
                            all_phones.update(phones)
                            all_emails.update(emails)
                            results['pages_found'] += 1
                            if all_phones and all_emails:
                                break  # 电话+邮箱都有就停
            except:
                continue
    
    if all_phones:
        results['phone'] = ' / '.join(sorted(all_phones, key=len, reverse=True)[:3])
    if all_emails:
        results['email'] = ' / '.join(list(all_emails)[:3])
    
    return results


async def run_crawler(url_list, concurrency=300):
    """300 并发抓取企业官网"""
    sem = asyncio.Semaphore(concurrency)
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        'Accept-Language': 'en-US,en;q=0.9,de;q=0.8',
    }
    
    connector = aiohttp.TCPConnector(limit=concurrency, limit_per_host=3)
    
    print(f"\n🚀 启动 {concurrency} 并发异步抓取!")
    print(f"   待抓企业官网: {len(url_list)} 家")
    
    start = time.time()
    results = []
    
    async with aiohttp.ClientSession(headers=headers, connector=connector) as session:
        tasks = [fetch_company(session, url, sem) for url in url_list]
        done_count = 0
        
        for coro in asyncio.as_completed(tasks):
            r = await coro
            done_count += 1
            
            if r['phone'] or r['email']:
                results.append(r)
            
            if done_count % 50 == 0 or done_count == len(url_list):
                bar = '█' * (done_count * 40 // len(url_list))
                elapsed = time.time() - start
                rate = done_count / elapsed if elapsed > 0 else 0
                found = sum(1 for x in results if x['phone'] or x['email'])
                print(f"\r  [{bar}] {done_count}/{len(url_list)} | ✅{found} | {rate:.1f}/s", end='', flush=True)
    
    elapsed = time.time() - start
    print(f"\n  ⏱ 耗时 {elapsed:.1f}秒 | 📊 命中率 {len(results)}/{len(url_list)} = {len(results)/max(len(url_list),1)*100:.1f}%")
    
    return results


def save_to_country_csv(country, records):
    """按国家保存到 btd_data/[Country]/[Country]_directory.csv"""
    safe_country = re.sub(r'[^\w]', '_', country)
    country_dir = os.path.join(BASE, safe_country)
    os.makedirs(country_dir, exist_ok=True)
    
    csv_path = os.path.join(country_dir, f'{safe_country}_directory.csv')
    
    FIELDS = ['country','city','company','phone','email','website','category','image_url','address','rating','reviews','source','first_seen']
    
    # 读取已有数据去重
    existing = []
    if os.path.exists(csv_path):
        with open(csv_path, 'r', encoding='utf-8-sig') as f:
            existing = list(csv.DictReader(f))
    
    existing_keys = {(r['company'].lower(), (r.get('phone') or '').lower()) for r in existing}
    
    added = 0
    for r in records:
        key = (r['company'].lower(), r.get('phone', '').lower())
        if key not in existing_keys:
            existing_keys.add(key)
            existing.append(r)
            added += 1
    
    with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(existing)
    
    print(f"  ✅ {country}: +{added}新 → {csv_path.split(os.sep)[-1]} ({len(existing)}总)")
    return added


def save_global_json(all_data):
    """保存全局 JSON 备份"""
    global_path = os.path.join(BASE, '_directory_crawl_results.json')
    with open(global_path, 'w', encoding='utf-8') as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)
    print(f"\n📦 全局备份: {global_path}")


# ============ 主流程 ============
if __name__ == '__main__':
    import sys
    
    # 目标国家（可通过环境变量指定）
    target_country = os.environ.get('COUNTRY', '')  # 空 = 跑全部
    CONCURRENCY = int(os.environ.get('CONCURRENCY', '300'))
    
    # 从之前的展会数据 + batch 数据 + 已有目录构建企业 URL 列表
    all_urls = set()
    all_records = []
    
    print("=" * 60)
    print("🌐 300 并发目录站爬虫 — 启动")
    print("=" * 60)
    
    # 方法1: 从已有 CSV 里提取公司名 → 用 WebSearch 拿官网 URL
    # 方法2: 直接爬目录站列表页提取企业名+URL
    # 这里先从已有 _batch_*.json 和 _phone_search_targets.json 拿公司名
    
    # 从展会数据拿公司
    show_files = [f for f in os.listdir(BASE) if f.startswith('_show_') and f.endswith('.json') and not f.startswith('_show_contacts')]
    for fname in show_files:
        try:
            with open(os.path.join(BASE, fname), 'r', encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, list):
                for item in data:
                    company = item.get('company', '') or item.get('name', '')
                    website = item.get('website', '') or item.get('url', '')
                    country = item.get('country', '').replace('_', ' ')
                    if company and website and website.startswith('http'):
                        all_urls.add(website.rstrip('/'))
                        all_records.append({
                            'country': country, 'city': '', 'company': company,
                            'phone': item.get('phone', ''), 'email': item.get('email', ''),
                            'website': website.rstrip('/'), 'category': item.get('category', '') or '综合',
                            'image_url': '', 'address': item.get('address', ''),
                            'rating': '', 'reviews': '', 'source': 'directory_crawl',
                            'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        })
        except:
            pass
    
    # 从 _phone_search_targets.json 拿公司
    targets_file = os.path.join(BASE, '_phone_search_targets.json')
    if os.path.exists(targets_file):
        with open(targets_file, 'r', encoding='utf-8') as f:
            targets = json.load(f)
        for t in targets:
            website = t.get('website', '')
            if website and website.startswith('http'):
                all_urls.add(website.rstrip('/'))
    
    # 从已补全的展会联系拿
    contacts_file = os.path.join(BASE, '_show_contacts_found.json')
    if os.path.exists(contacts_file):
        with open(contacts_file, 'r', encoding='utf-8') as f:
            contacts = json.load(f)
        for c in contacts:
            website = c.get('website', '')
            country = c.get('country', '')
            if website and not website.startswith('http'):
                website = 'https://' + website
            if website and website.startswith('http'):
                all_urls.add(website.rstrip('/'))
                all_records.append({
                    'country': country, 'city': '', 'company': c.get('company', ''),
                    'phone': c.get('phone', ''), 'email': c.get('email', ''),
                    'website': website.rstrip('/'), 'category': '展会参展商',
                    'image_url': '', 'address': c.get('address', ''),
                    'rating': '', 'reviews': '', 'source': 'show_exhibitor',
                    'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                })
    
    print(f"\n📚 待抓取企业官网 URL 数: {len(all_urls)}")
    
    if not all_urls:
        print("❌ 没有企业 URL! 请先运行 WebSearch 收集企业")
        sys.exit(1)
    
    # 去重 URL
    url_list = list(all_urls)
    print(f"   300 并发异步抓取官网联系页...")
    
    # 运行 300 并发抓取
    contact_results = asyncio.run(run_crawler(url_list, concurrency=CONCURRENCY))
    
    # 合并结果
    url_to_contact = {r['website']: r for r in contact_results}
    
    merged = []
    for rec in all_records:
        url = rec['website']
        if url in url_to_contact:
            c = url_to_contact[url]
            if c['phone'] and not rec.get('phone'):
                rec['phone'] = c['phone']
            if c['email'] and not rec.get('email'):
                rec['email'] = c['email']
        merged.append(rec)
    
    # 按国家保存
    print(f"\n📁 按国家保存到文件夹...")
    by_country = {}
    for r in merged:
        cc = r.get('country', '') or 'Unknown'
        cc = cc.replace(' ', '_')
        by_country.setdefault(cc, []).append(r)
    
    country_stats = {}
    for cc, recs in by_country.items():
        added = save_to_country_csv(cc, recs)
        country_stats[cc] = {'records': len(recs), 'added': added, 
                            'with_phone': sum(1 for r in recs if r['phone']),
                            'with_email': sum(1 for r in recs if r['email'])}
    
    # 保存全局 JSON
    save_global_json(merged)
    
    # 打印最终统计
    total = len(merged)
    with_phone = sum(1 for r in merged if r['phone'])
    with_email = sum(1 for r in merged if r['email'])
    print(f"\n{'='*60}")
    print(f"🎯 完成! 总计: {total} 家企业")
    print(f"   ☎ 有电话: {with_phone} ({with_phone/max(total,1)*100:.1f}%)")
    print(f"   ✉ 有邮箱: {with_email} ({with_email/max(total,1)*100:.1f}%)")
    print(f"{'='*60}")
    
    print(f"\n📊 国家分布 TOP 10:")
    for cc, stats in sorted(country_stats.items(), key=lambda x: -x[1]['records'])[:10]:
        print(f"   {cc:20s}: {stats['records']:4d} | ☎{stats['with_phone']:3d} ✉{stats['with_email']:3d}")
