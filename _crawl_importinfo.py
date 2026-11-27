# -*- coding: utf-8 -*-
"""
ImportInfo.com 美国海关进口商爬虫 (Playwright版)
- 224,199 家公司, 按字母+page分页, 每页100条
- Cloudflare 检查 TLS 指纹, 必须用浏览器
- 抓一条 flush 一条
- 行业过滤: 保留电池/太阳能/储能/进出口贸易相关
"""
import asyncio, csv, os, re, sys, json, time

ROOT = r'.'
B2   = os.path.join(ROOT, 'whatsapp-chatgpt-master', '客户数据')
DONE = os.path.join(B2, '_trade_importinfo_done.log')
OUT  = os.path.join(B2, '_trade_importinfo_leads.csv')
ERR  = os.path.join(ROOT, '_importinfo_err.log')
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

async def main():
    from playwright.async_api import async_playwright
    
    PWPATH = os.environ.get('PLAYWRIGHT_BROWSERS_PATH', '')
    launch_args = {
        'headless': True,
        'args': ['--no-sandbox','--disable-blink-features=AutomationControlled']
    }
    if PWPATH:
        exe = os.path.join(PWPATH, 'chromium-1155', 'chrome-win', 'chrome.exe')
        if os.path.exists(exe):
            launch_args['executable_path'] = exe
    
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(**launch_args)
        
        # Phase 1: 收集公司列表
        all_co = []
        if os.path.exists(LISTJSON):
            try:
                all_co = json.load(open(LISTJSON, 'r', encoding='utf-8'))
                print(f'Loaded {len(all_co)} companies from cache')
            except:
                pass
        
        if not all_co:
            print('Phase 1: collecting company list...')
            ctx = await browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'
            )
            page = await ctx.new_page()
            
            letters = list('abcdefghijklmnopqrstuvwxyz0123456789')
            for letter in letters:
                pg = 1
                while True:
                    url = f'https://www.importinfo.com/companies?letter={letter}&page={pg}'
                    try:
                        resp = await page.goto(url, timeout=45000, wait_until='domcontentloaded')
                        if not resp or resp.status != 200:
                            print(f'  {letter} pg{pg}: status={resp.status if resp else "None"}')
                            break
                        
                        await asyncio.sleep(2)
                        
                        # 解析表格
                        rows = await page.query_selector_all('table tbody tr, table tr')
                        if not rows or len(rows) <= 1:
                            # 可能不是 table, 试试 div
                            links = await page.query_selector_all('a[href^="/"]')
                            found = 0
                            for link in links:
                                href = await link.get_attribute('href')
                                txt = (await link.inner_text()).strip()
                                if href and len(txt) > 3 and not href.startswith('/companies') and not href.startswith('/search') and href.count('-') >= 1:
                                    all_co.append({
                                        'name': txt[:100],
                                        'url': 'https://www.importinfo.com' + href,
                                        'location': '',
                                        'total_records': '',
                                        'records_90d': '',
                                        'last_record': '',
                                    })
                                    found += 1
                            if found == 0:
                                break
                            pg += 1
                            continue
                        
                        found = 0
                        for row in rows[1:]:
                            try:
                                link = await row.query_selector('a[href^="/"]')
                                if not link:
                                    continue
                                href = await link.get_attribute('href')
                                name = (await link.inner_text()).strip()
                                if href and not href.startswith('http'):
                                    href = 'https://www.importinfo.com' + href
                                
                                cells = await row.query_selector_all('td')
                                loc = ''
                                recs = ''
                                recs90 = ''
                                last_rec = ''
                                if len(cells) >= 5:
                                    # cell[0] = name+location, cell[1-4] = records...
                                    loc = (await cells[0].inner_text()).strip()
                                    # 去掉公司名部分
                                    loc = loc.replace(name, '').strip()
                                    recs = (await cells[1].inner_text()).strip() if len(cells) > 1 else ''
                                    recs90 = (await cells[2].inner_text()).strip() if len(cells) > 2 else ''
                                    last_rec = (await cells[-1].inner_text()).strip() if cells else ''
                                
                                all_co.append({
                                    'name': name[:100],
                                    'url': href,
                                    'location': loc[:80],
                                    'total_records': recs,
                                    'records_90d': recs90,
                                    'last_record': last_rec,
                                })
                                found += 1
                            except:
                                pass
                        
                        if found == 0:
                            break
                        
                        pg += 1
                        if pg % 10 == 0:
                            print(f'  {letter} pg{pg} total={len(all_co)}')
                            json.dump(all_co, open(LISTJSON, 'w', encoding='utf-8'), ensure_ascii=False)
                        
                        await asyncio.sleep(1.5)
                        
                    except Exception as e:
                        print(f'  {letter} pg{pg} err: {e}')
                        break
                
                print(f'{letter} done, total={len(all_co)}')
                json.dump(all_co, open(LISTJSON, 'w', encoding='utf-8'), ensure_ascii=False)
            
            await ctx.close()
        
        print(f'\nPhase 1 done: {len(all_co)} companies')
        
        # Phase 2: 行业过滤 + 输出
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
            'records_90d','last_record','url','source'
        ])
        if new_file:
            writer.writeheader()
            fout.flush(); os.fsync(fout.fileno())
        
        fdone = open(DONE, 'a', encoding='utf-8')
        
        n_saved = 0
        n_skip = 0
        
        for i, co in enumerate(all_co):
            url = co['url']
            name = co['name']
            
            if url in done_urls or url in seen:
                n_skip += 1
                continue
            
            # 行业过滤
            if EXCLUDE.search(name) and not INCLUDE.search(name):
                fdone.write(url + '\n'); fdone.flush(); os.fsync(fdone.fileno())
                n_skip += 1
                continue
            
            if not INCLUDE.search(name):
                if not re.search(r'import|export|trading|trade|international|commerce|wholesale|distribut|supplier|global', name, re.I):
                    fdone.write(url + '\n'); fdone.flush(); os.fsync(fdone.fileno())
                    n_skip += 1
                    continue
            
            # 写入 (列表页已有基本信息)
            writer.writerow({
                'company_name': name[:100],
                'location': co.get('location', '')[:80],
                'total_records': co.get('total_records', ''),
                'records_90d': co.get('records_90d', ''),
                'last_record': co.get('last_record', ''),
                'url': url,
                'source': 'ImportInfo_US_Customs'
            })
            fout.flush(); os.fsync(fout.fileno())
            fdone.write(url + '\n'); fdone.flush(); os.fsync(fdone.fileno())
            n_saved += 1
            
            if n_saved % 50 == 0:
                print(f'  saved={n_saved} skip={n_skip} total={i+1}/{len(all_co)}: {name[:40]}')
        
        fout.close()
        fdone.close()
        await browser.close()
        print(f'\nDone! saved={n_saved} skip={n_skip} total={len(all_co)}')

if __name__ == '__main__':
    asyncio.run(main())
