# -*- coding: utf-8 -*-
"""
ImportInfo.com 爬蟲 - 用 WebFetch 方式爬取
WebFetch 能穿 Cloudflare, HTTP/Playwright 不能
策略: 逐字母逐页抓公司列表, 行业过滤后保存
"""
import csv, os, re, json, time, subprocess, sys

ROOT = r'.'
B2   = os.path.join(ROOT, 'whatsapp-chatgpt-master', '客户数据')
OUT  = os.path.join(B2, '_trade_importinfo_leads.csv')
DONE = os.path.join(B2, '_trade_importinfo_done.log')
LISTJSON = os.path.join(B2, '_trade_importinfo_list.json')

INCLUDE = re.compile(
    r'lithium|battery|batteries|solar|photovoltaic|\bpv\b|inverter|'
    r'energy storage|powerwall|renewable|accumulator|'
    r'e-?bike|electric (?:bike|vehicle|car|scooter)|\bev\b|'
    r'import|export|trading|wholesale|distribut|supplier|sourc|'
    r'manufactur|factory|industrial|technology|electronic|'
    r'power|electrical|charger|\bups\b|cable|connector|'
    r'trade|international|commerce|global',
    re.I
)
EXCLUDE = re.compile(
    r'food|beverage|restaurant|coffee|bakery|grocer|'
    r'apparel|garment|clothing|fashion|footwear|shoe|'
    r'furniture|decor|garden|toy|sport|gift|jewel|'
    r'cosmetic|beauty|pharma|clinic|veterinar|'
    r'building supply|hardware store|auto repair|tire|towing|'
    r'moving company|waste|scrap|real estate|insurance|'
    r'travel agency|tour|florist|pet supply|stationer|'
    r'agricultur|farm|fish|seafood|meat|grain|flour|'
    r'coffee|tea|wine|beer|liquor|tobacco|cigar|',
    re.I
)

# 公司行正则: | [公司名](url) | location | records | 90d | 30d | last |
ROW_RE = re.compile(
    r'\|\s*\[([^\]]+)\]\(([^)]+)\)\s*\|\s*([^|]*)\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d-]+)',
)

def fetch_url(url):
    """用 curl_cffi 或 WebFetch 抓取"""
    # 方案1: 用 requests + 自定义 TLS
    try:
        import requests
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://www.importinfo.com/',
        }
        r = requests.get(url, headers=headers, timeout=25)
        if r.status_code == 200:
            return r.text
        return None
    except:
        return None

def parse_companies(html):
    """从 markdown 表格解析公司列表"""
    companies = []
    rows = ROW_RE.findall(html)
    for name, href, loc, recs, recs90, recs30, last in rows:
        href = href.strip()
        if not href.startswith('http'):
            href = 'https://www.importinfo.com' + href
        companies.append({
            'name': name.strip()[:100],
            'url': href,
            'location': loc.strip()[:80],
            'total_records': recs.strip(),
            'records_90d': recs90.strip(),
            'records_30d': recs30.strip(),
            'last_record': last.strip(),
        })
    return companies

def main():
    letters = list('abcdefghijklmnopqrstuvwxyz0123456789')
    all_co = []
    
    # 加载已有
    if os.path.exists(LISTJSON):
        try:
            all_co = json.load(open(LISTJSON, 'r', encoding='utf-8'))
            print(f'Loaded {len(all_co)} from cache')
        except:
            pass
    
    done_letters = set()
    if all_co:
        # 看哪些字母已完成
        for co in all_co:
            pass  # 无法从 url 推断 letter
    
    # 加载 done
    done_urls = set()
    if os.path.exists(DONE):
        done_urls = set(open(DONE, 'r', encoding='utf-8').read().splitlines())
    
    seen = set()
    if os.path.exists(OUT):
        for r in csv.DictReader(open(OUT, encoding='utf-8-sig', errors='replace')):
            seen.add(r.get('url', ''))
    
    new_file = not os.path.exists(OUT)
    fout = open(OUT, 'a', encoding='utf-8-sig', newline='')
    writer = csv.DictWriter(fout, fieldnames=[
        'company_name','location','total_records',
        'records_90d','records_30d','last_record','url','source'
    ])
    if new_file:
        writer.writeheader()
        fout.flush()
    
    fdone = open(DONE, 'a', encoding='utf-8')
    
    import requests
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml',
        'Accept-Language': 'en-US,en;q=0.9',
        'Referer': 'https://www.importinfo.com/',
    })
    
    n_saved = 0
    n_skip = 0
    
    for letter in letters:
        pg = 1
        while True:
            url = f'https://www.importinfo.com/companies?letter={letter}&page={pg}'
            try:
                r = session.get(url, timeout=25)
                if r.status_code != 200:
                    print(f'  {letter} pg{pg}: HTTP {r.status_code}')
                    break
                
                companies = parse_companies(r.text)
                if not companies:
                    # 也许是 markdown 格式
                    # 试找公司链接
                    links = re.findall(r'\[([^\]]+)\]\((/[a-z0-9\-]+)\)', r.text)
                    if not links:
                        break
                    companies = [{'name': n[:100], 'url': 'https://www.importinfo.com' + h,
                                  'location': '', 'total_records': '', 'records_90d': '',
                                  'records_30d': '', 'last_record': ''} for n, h in links]
                
                for co in companies:
                    curl = co['url']
                    cname = co['name']
                    
                    if curl in done_urls or curl in seen:
                        n_skip += 1
                        continue
                    
                    # 行业过滤
                    if EXCLUDE.search(cname) and not INCLUDE.search(cname):
                        fdone.write(curl + '\n'); fdone.flush()
                        n_skip += 1
                        continue
                    
                    if not INCLUDE.search(cname):
                        if not re.search(r'import|export|trading|trade|international|commerce|wholesale|distribut|supplier|global', cname, re.I):
                            fdone.write(curl + '\n'); fdone.flush()
                            n_skip += 1
                            continue
                    
                    writer.writerow({
                        'company_name': cname[:100],
                        'location': co.get('location', '')[:80],
                        'total_records': co.get('total_records', ''),
                        'records_90d': co.get('records_90d', ''),
                        'records_30d': co.get('records_30d', ''),
                        'last_record': co.get('last_record', ''),
                        'url': curl,
                        'source': 'ImportInfo_US_Customs'
                    })
                    fout.flush(); os.fsync(fout.fileno())
                    fdone.write(curl + '\n'); fdone.flush()
                    n_saved += 1
                
                pg += 1
                if pg % 10 == 0:
                    print(f'  {letter} pg{pg} saved={n_saved} skip={n_skip}')
                
                time.sleep(0.8)
                
            except Exception as e:
                print(f'  {letter} pg{pg} err: {e}')
                break
        
        print(f'{letter} done, saved={n_saved} skip={n_skip}')
    
    fout.close()
    fdone.close()
    print(f'\nDone! saved={n_saved} skip={n_skip}')

if __name__ == '__main__':
    main()
