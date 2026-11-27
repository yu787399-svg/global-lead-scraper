# -*- coding: utf-8 -*-
"""
B2B 贸易线索爬虫 (单浏览器低并发, 防风控)
A) ImportYeti: 美国海关提单进口商 (公司名/地址/发货统计/中国供应商关系)
B) Go4WorldBusiness: 全球实时买家询盘 (联系人/国家/产品/数量)
每条 flush 落盘, slug 去重, 关键词慢速轮换。
"""
import os, re, csv, time, json, random, asyncio, sys
from urllib.parse import quote
from datetime import datetime

BASE2 = r'.\whatsapp-chatgpt-master\客户数据'
IY_CSV = os.path.join(BASE2, '_trade_importyeti.csv')
G4_CSV = os.path.join(BASE2, '_trade_go4wb_leads.csv')
IY_DONE = os.path.join(BASE2, '_trade_iy_done.log')
IY_AGG = os.path.join(BASE2, '_trade_iy_agg.log')   # 确认的聚合关键词页, 不再重试
IY_PAUSE = os.path.join(BASE2, '_trade_iy_pause.flag')
IY_DONE_FLAG = os.path.join(BASE2, '_trade_iy_alldone.flag')
G4_DONE_FLAG = os.path.join(BASE2, '_trade_g4_alldone.flag')

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright'))

KEYWORDS = [
    'lithium battery', 'lifepo4 battery', 'li ion battery', 'lithium ion',
    'solar battery', 'battery storage', 'energy storage system',
    'solar panel', 'solar inverter', 'power inverter', 'hybrid inverter',
    'electric scooter', 'e-bike', 'electric bike', 'golf cart battery',
    'electric vehicle', 'ev battery', 'battery pack', 'rechargeable battery',
    'solar energy system', 'home battery', 'powerwall', 'storage battery',
    'lfp battery', 'solar power system', 'electric motorcycle',
    'battery management system', 'off grid solar',
]

UAS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
]
LAUNCH = ['--no-sandbox','--disable-dev-shm-usage','--disable-gpu',
          '--disable-blink-features=AutomationControlled','--blink-settings=imagesEnabled=false']

def log_done(slug):
    with open(IY_DONE, 'a', encoding='utf-8') as f:
        f.write(slug + '\n'); f.flush()

def load_done():
    out = set()
    for p in (IY_DONE, IY_AGG):
        if os.path.exists(p):
            with open(p, 'r', encoding='utf-8', errors='replace') as f:
                out.update(l.strip() for l in f if l.strip())
    return out

def append_log(path, slug):
    with open(path, 'a', encoding='utf-8') as f:
        f.write(slug + '\n'); f.flush()

def open_writer(path, fields):
    new = not os.path.exists(path)
    f = open(path, 'a', encoding='utf-8-sig', newline='')
    w = csv.DictWriter(f, fieldnames=fields)
    if new:
        w.writeheader(); f.flush()
    return f, w

IY_FIELDS = ['company','country','address','city_state','shipments','last_shipment',
             'est_spend','suppliers','keyword','source_url']
G4_FIELDS = ['date','contact','country','product','buyer_desc','qty','payment',
             'destination','keyword','source_url']

# ============ ImportYeti (每家公司独立 context, 绕 Cloudflare 会话限流) ============
async def iy_new_context(browser):
    ctx = await browser.new_context(
        viewport={'width':1280,'height':950}, locale='en-US',
        user_agent=random.choice(UAS))
    await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
    return ctx

async def iy_search(browser, kw, max_slugs=6):
    url = f'https://www.importyeti.com/search?q={quote(kw)}'
    out = []
    for attempt in range(3):  # 0 候选多为限流, 换 context 重试
        ctx = await iy_new_context(browser)
        try:
            page = await ctx.new_page()
            await page.goto(url, timeout=30000, wait_until='domcontentloaded')
            await asyncio.sleep(6)
            slugs = await page.evaluate("""() => [...new Set(
                [...document.querySelectorAll('a[href*="/company/"]')].map(a=>a.href))]""")
            for u in slugs[:max_slugs]:
                slug = u.rstrip('/').split('/')[-1]
                out.append((slug, u))
            if out:
                return out
            print(f'[iy] search 0候选(限流?) {kw} 重试{attempt+1}/3', flush=True)
            await asyncio.sleep(10)
        except Exception as e:
            print(f'[iy] search err {kw}: {e}', flush=True)
            await asyncio.sleep(10)
        finally:
            await ctx.close()
    return out

async def iy_company(browser, slug, url, kw):
    ctx = await iy_new_context(browser)
    page = await ctx.new_page()
    try:
        r = await page.goto(url, timeout=30000, wait_until='domcontentloaded')
        # 403/429: 指数退避后用同一context重试一次
        if r.status and r.status != 200:
            print(f'[iy] HTTP {r.status} {slug}, 退避重试', flush=True)
            if r.status in (403, 429, 503):
                await asyncio.sleep(75)
                try:
                    r = await page.goto(url, timeout=30000, wait_until='domcontentloaded')
                except Exception:
                    return None
                if r.status and r.status != 200:
                    return None
            else:
                return None
        # 显式等待关键区块 (最多12s)
        try:
            await page.wait_for_function(
                "() => document.body.innerText.includes('Addresses and Contact Info') "
                "|| document.body.innerText.includes('Just a moment')",
                timeout=12000)
        except Exception:
            pass
        await asyncio.sleep(1.5)
        html = await page.content()
        text = await page.evaluate("() => document.body.innerText")
        # Cloudflare 挑战页
        if 'Just a moment' in text or len(text) < 400:
            print('[iy] 挑战页, 暂停60s', flush=True)
            await asyncio.sleep(60)
            return None
        # 聚合关键词页 (非真实公司)
        if 'Addresses and Contact Info' not in text or 'Total Sea Shipments' not in text:
            return 'AGG'
        # 公司名: "Addresses and Contact Info\n<名称>\nCompany"
        company = ''
        mm = re.search(r'Addresses and Contact Info\s*\n+([^\n]+?)\s*\n+\s*Company', text)
        if mm:
            company = mm.group(1).strip()
        if not company:
            m = re.search(r'<title>([^<]+)</title>', html, re.I)
            company = (m.group(1).split('|')[0].replace(' - ImportYeti','').strip()
                       if m else slug.replace('-',' ').title())
        # 地址: "Name\nAddress\n<地址>"
        addr = ''
        mm = re.search(r'Company\s*\n+Name\s*\n+Address\s*\n+([^\n]+)', text)
        if mm:
            addr = mm.group(1).strip()
        def after(label, t, pat=r'[0-9A-Za-z$.,/ \-]{1,30}'):
            mm = re.search(re.escape(label) + r'[ \t]*\n+\s*(' + pat + r')', t)
            return mm.group(1).strip() if mm else ''
        shipments = after('Total Sea Shipments', text, r'[0-9,]+')
        last = after('Last Shipment Spotted', text, r'[0-9/]+')
        spend = after('Est. Shipping Spend', text, r'[$0-9.,A-Za-z]+')
        # 国家: 地址末尾 (Us/Canada/China/Korea...)
        cmap = {'Us':'United States','Usa':'United States','United States':'United States',
                'Canada':'Canada','China':'China','South Korea':'South Korea',
                'Korea':'South Korea','Vietnam':'Vietnam','Taiwan':'Taiwan',
                'Hong Kong':'Hong Kong','Mexico':'Mexico','Germany':'Germany',
                'United Kingdom':'United Kingdom','India':'India','Thailand':'Thailand',
                'Malaysia':'Malaysia','Turkey':'Turkey','Japan':'Japan','Italy':'Italy'}
        country = ''
        for suf, name in cmap.items():
            if re.search(r'[ ,]' + re.escape(suf) + r'$', addr, re.I):
                country = name
                break
        # 供应商 (中国等): 找 "城市, China" 行, 上一行即供应商名
        suppliers = []
        lines = [l.strip() for l in text.split('\n') if l.strip()]
        SKIP = {'Suppliers','Country','CSV','Sort Countries','Shipment Activity',
                'Total Shipments','Product Descriptions','See all',
                "Lithium Battery Store's Suppliers"}
        for i, ln in enumerate(lines):
            if re.match(r"^.+,\s*(China|Vietnam|India|Thailand|Malaysia|Indonesia|South Korea|Taiwan|Hong Kong|Cambodia|Turkey)$", ln):
                for j in range(i-1, max(i-3, -1), -1):
                    if lines[j] not in SKIP and len(lines[j]) > 2 and not lines[j].startswith('HS Codes'):
                        suppliers.append(f'{lines[j]} @ {ln}')
                        break
            if len(suppliers) >= 6:
                break
        return {
            'company': company,
            'country': country or 'United States',
            'address': addr,
            'city_state': '',
            'shipments': re.sub(r'[^\d]','', shipments),
            'last_shipment': last,
            'est_spend': spend,
            'suppliers': ' | '.join(dict.fromkeys(suppliers)),
            'keyword': kw,
            'source_url': url,
        }
    except Exception as e:
        print(f'[iy] company err {slug}: {e}', flush=True)
        return None
    finally:
        await ctx.close()

# ============ Go4WorldBusiness ============
async def g4_page(page, kw, page_no):
    url = (f'https://www.go4worldbusiness.com/find?searchText={quote(kw)}'
           f'&pg_buyers={page_no}&pg_suppliers=1&_format=html&BuyersOrSuppliers=buyers')
    try:
        await page.goto(url, timeout=30000, wait_until='domcontentloaded')
        await asyncio.sleep(4)
        cards = await page.evaluate(r"""() => {
          // 锚点: 文本以 Buyer From 开头的叶子元素
          const leafs=[...document.querySelectorAll('span,div,p,a,li')].filter(e=>{
            const t=(e.innerText||'').trim();
            return /^Buyer From\s+[A-Z]/.test(t) &&
                   ![...e.children].some(c=>(c.innerText||'').includes('Buyer From'));
          });
          const out=[];
          for(const leaf of leafs){
            let node=leaf, card=null;
            for(let up=0; up<7 && node; up++){
              const t=node.innerText||'';
              if(t.length>120 && t.length<1400 &&
                 /(Wanted|Required|Quantity|looking for suppliers)/i.test(t) &&
                 /(Contact\s*:|Buyer Of|Posted)/i.test(t)){
                card=node; break;
              }
              node=node.parentElement;
            }
            if(card){
              const t=card.innerText.replace(/[ \t]+\n/g,'\n').replace(/\n{3,}/g,'\n').trim();
              if(!out.includes(t)) out.push(t);
            }
          }
          return out.slice(0,40);
        }""")
        leads = []
        for t in cards:
            def g(pat):
                mm = re.search(pat, t, re.S)
                return mm.group(1).strip() if mm else ''
            country = g(r'Buyer From\s+([^\n]+)')
            contact = g(r'Contact\s*:\s*([^\n]+)')
            product = g(r'Wanted\s*:?\s*([^\n]+)')
            qty = g(r'Quantity Required\s*:?\s*([^\n]+)')
            pay = g(r'Payment Terms\s*:?\s*([^\n]+)')
            dest = g(r'Destination\s*:?\s*([^\n]+)')
            date = g(r'\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*-\d{1,2}-\d{2})\b')
            bdesc = g(r'Buyer Of\s+([^\n]+)')
            if country and (product or bdesc):
                # 过滤废料/二手/回收类询盘
                blob = (product + ' ' + bdesc + ' ' + t).lower()
                if re.search(r'scrap|used batter|waste|recycl|\bore\b|disposed', blob):
                    continue
                leads.append({
                    'date': date, 'contact': contact, 'country': country,
                    'product': product, 'buyer_desc': bdesc, 'qty': qty,
                    'payment': pay, 'destination': dest, 'keyword': kw,
                    'source_url': page.url,
                })
        return leads
    except Exception as e:
        print(f'[g4] err {kw} p{page_no}: {e}', flush=True)
        return []

async def main():
    src = sys.argv[1] if len(sys.argv) > 1 else 'all'
    only_kw = sys.argv[2] if len(sys.argv) > 2 else ''
    keywords = [only_kw] if only_kw else KEYWORDS
    done = load_done()
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=LAUNCH)

        if src in ('iy','all'):
            f, w = open_writer(IY_CSV, IY_FIELDS)
            n_new = n_old = 0
            for kw in keywords:
                if os.path.exists(IY_PAUSE):
                    print('[iy] pause flag, 停止', flush=True); break
                slugs = await iy_search(browser, kw)
                print(f'[iy] "{kw}": {len(slugs)} 候选 (已抓累计 {len(done)})', flush=True)
                for slug, u in slugs:
                    if slug in done:
                        n_old += 1; continue
                    rec = await iy_company(browser, slug, u, kw)
                    if rec == 'AGG':
                        append_log(IY_AGG, slug)
                        print(f'[iy] - 聚合页跳过: {slug}', flush=True)
                    elif rec:
                        w.writerow(rec); f.flush()
                        try: os.fsync(f.fileno())
                        except Exception: pass
                        append_log(IY_DONE, slug)
                        n_new += 1
                        print(f'[iy] + {rec["company"][:45]} | ship={rec["shipments"]} | {rec["address"][:40]}', flush=True)
                    # rec is None: 挑战/错误, 不记录, 下次重试
                    if rec is None:
                        print(f'[iy] ? 未取到(挑战/超时): {slug} {u[:90]}', flush=True)
                    await asyncio.sleep(random.uniform(7, 13))
                await asyncio.sleep(random.uniform(6, 10))
            f.close()
            print(f'[iy] 本轮新增 {n_new}, 跳过历史 {n_old}', flush=True)
            if not os.path.exists(IY_PAUSE):
                open(IY_DONE_FLAG, 'w').write('done %s' % datetime.now())

        if src in ('g4','all'):
            f2, w2 = open_writer(G4_CSV, G4_FIELDS)
            ctx2 = await browser.new_context(
                viewport={'width':1280,'height':950}, locale='en-US',
                user_agent=random.choice(UAS))
            page2 = await ctx2.new_page()
            total = 0; seen = set()
            if os.path.exists(G4_CSV):
                import csv as _csv
                with open(G4_CSV, 'r', encoding='utf-8-sig', errors='replace') as _f:
                    for _r in _csv.DictReader(_f):
                        seen.add(_r.get('contact','') + '|' + _r.get('country','') + '|' +
                                 (_r.get('product','') or _r.get('buyer_desc','')))
                print(f'[g4] 已有线索 {len(seen)} 条, 增量抓取', flush=True)
            for kw in keywords:
                got_kw = 0
                for pno in range(1, 11):  # 每词最多10页
                    leads = await g4_page(page2, kw, pno)
                    fresh = 0
                    for L in leads:
                        key = L['contact'] + '|' + L['country'] + '|' + (L['product'] or L['buyer_desc'])
                        if key in seen:
                            continue
                        seen.add(key)
                        w2.writerow(L); f2.flush()
                        fresh += 1; total += 1
                    print(f'[g4] "{kw}" p{pno}: +{fresh} (累计 {total})', flush=True)
                    if fresh == 0 and pno >= 2:
                        break
                    await asyncio.sleep(random.uniform(2, 4))
                await asyncio.sleep(2)
            f2.close()
            print(f'[g4] 完成: {total} 条买家询盘 -> {G4_CSV}', flush=True)
            open(G4_DONE_FLAG, 'w').write('done %s' % datetime.now())
            await ctx2.close()

        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
