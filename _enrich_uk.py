# -*- coding: utf-8 -*-
"""
英国海关贸易商联系方式补全
Maps 搜索 "公司名 + 邮编" -> 取首条 place -> 名称相似度校验
-> 提取官网/电话 -> probe 官网抓邮箱/社媒/官网电话
输出: 客户数据/_trade_uk_enriched_p*.csv (断点续跑)
用法: python _enrich_uk.py <process_id> <total_processes> [limit]
"""
import sys, os, gc, re, csv, time, ctypes, asyncio, random
from difflib import SequenceMatcher
from urllib.parse import quote

sys.path.insert(0, r'.')
from _enrich_details import (DETAIL_JS, probe_website, free_ram_gb, mem_guard)

BASE2 = r'.\whatsapp-chatgpt-master\客户数据'
IN_CSV = os.path.join(BASE2, '_trade_uk_traders_含联系方式.csv')
PID = int(sys.argv[1]) if len(sys.argv) > 1 else 0
NPROC = int(sys.argv[2]) if len(sys.argv) > 2 else 1
LIMIT = int(sys.argv[3]) if len(sys.argv) > 3 else 0
OUT_CSV = os.path.join(BASE2, f'_trade_uk_enriched_p{PID}.csv')
DONE_LOG = os.path.join(BASE2, '_trade_uk_enrich_done.log')
CONC = 8

FIELDS = ['company','postcode','match_name','match_ok','phone','website',
          'email','social_media','web_phone','address','place_url']

LAUNCH = ['--no-sandbox','--disable-gpu','--disable-dev-shm-usage',
          '--disable-extensions','--blink-settings=imagesEnabled=false']
UAS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
]

def norm_name(n):
    s = re.sub(r'[^A-Z0-9]+', '', (n or '').upper()).replace('&', 'AND')
    for suf in ('PUBLICLIMITEDCOMPANY','PUBLICLTDCO','LIMITEDLIABILITYCOMPANY',
                'LIMITED','LTD','INCORPORATED','INC','LLC','LLP','PLC','COMPANY','CO','UK','GROUP'):
        if s.endswith(suf) and len(s) - len(suf) >= 4:
            s = s[:-len(suf)]
    return s

# 通用词: 命中它们不足以确认是同一家公司
GENERIC = set('''BATTERY BATTERIES ENERGY POWER ELECTRIC ELECTRICAL ELECTRONIC SOLAR INTERNATIONAL
HOLDINGS HOLDING PRODUCTS PRODUCT SYSTEM SYSTEMS SOLUTION SOLUTIONS SERVICES SERVICE TRADING
TRADER TRADE DISTRIBUTOR DISTRIBUTION DISTRIBUTORS SUPPLIES SUPPLY SUPPLIER TECHNOLOGY TECHNOLOGIES
MOTORS MOTOR GROUP COMPANIES COMPANY UNITED KINGDOM EUROPE EUROPEAN GLOBAL WORLD INDUSTRIAL
INDUSTRIES MEDICAL HEALTHCARE AUTOMOTIVE VEHICLE VEHICLES RENEWABLE COMPONENTS COMPONENT SOLAR
EQUIPMENT ENGINEERING ENTERPRISE ENTERPRISES ASSOCIATED BROTHERS BROTHER CENTRE CENTER
LOGISTICS LOGISTIC FREIGHT SHIPPING SHIP LINE LINES STORES STORE HOUSE'''.split())

def strong_tokens(name):
    toks = re.findall(r'[A-Z]{5,}', (name or '').upper())
    return {t for t in toks if t not in GENERIC}

def name_ok(target, found):
    a, b = norm_name(target), norm_name(found)
    if not a or not b:
        return False
    if len(a) >= 5 and (a in b or b in a):
        return True
    # 专名词 (非通用, >=5字母) 命中即可: FARNELL/SEGEN/JAGUAR/ROLLS/ROYCE/SIEMENS
    st_t, st_f = strong_tokens(target), strong_tokens(found)
    if st_t & st_f:
        return True
    return SequenceMatcher(None, a, b).ratio() >= 0.75

SEARCH_JS = r"""
() => {
  let h1 = document.querySelector('h1');
  const places = [];
  document.querySelectorAll('a[href*="/place/"]').forEach(a => {
    if (places.length >= 8) return;
    let label = a.getAttribute('aria-label') || '';
    if (!label) {
      const t = a.querySelector('div.fontHeadlineSmall');
      label = t ? t.innerText : '';
    }
    places.push({href: a.href, label: (label||'').trim()});
  });
  return {
    h1: h1 ? (h1.innerText||'').trim() : '',
    title: document.title || '',
    places: places,
    url: location.href
  };
}
"""

def load_done():
    done = set()
    if os.path.exists(DONE_LOG):
        with open(DONE_LOG, 'r', encoding='utf-8', errors='replace') as f:
            for line in f:
                s = line.strip()
                if s:
                    done.add(s.split('|')[0])
    return done

def load_targets():
    done = load_done()
    items = []
    with open(IN_CSV, 'r', encoding='utf-8-sig', errors='replace') as f:
        for r in csv.DictReader(f):
            comp = (r.get('company') or '').strip()
            pc = (r.get('postcode') or '').strip()
            key = norm_name(comp) + '|' + pc.replace(' ', '').upper()
            if not comp or key in done:
                continue
            items.append({'key': key, 'company': comp, 'postcode': pc})
    items = [t for i, t in enumerate(items) if i % NPROC == PID]
    if LIMIT:
        items = items[:LIMIT]
    return items

def mark_done(key):
    with open(DONE_LOG, 'a', encoding='utf-8') as f:
        f.write(key + '\n')

async def run():
    targets = load_targets()
    total = len(targets)
    print(f'[uk pid{PID}/{NPROC}] 待补: {total:,} 并发{CONC}', flush=True)
    if total == 0:
        return
    new_file = not os.path.exists(OUT_CSV)
    fout = open(OUT_CSV, 'a', encoding='utf-8-sig', newline='')
    w = csv.DictWriter(fout, fieldnames=FIELDS)
    if new_file:
        w.writeheader(); fout.flush()

    from playwright.async_api import async_playwright
    n_done = n_hit = n_phone = n_web = n_social = 0
    t0 = time.time()
    BROWSER_RESTART = 100

    async with async_playwright() as p:
        browser = None
        for bi in range(0, total, BROWSER_RESTART):
            if browser:
                try: await browser.close()
                except: pass
                browser = None; gc.collect(); mem_guard(2.0)
            browser = await p.chromium.launch(headless=True, args=LAUNCH)
            ctx = await browser.new_context(
                viewport={'width':1100,'height':850}, locale='en-GB',
                user_agent=random.choice(UAS))
            await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
            await ctx.add_cookies([
                {'name':'SOCS','value':'CAISHAgCEhJnd3NfMjAyMjA5MjgtMF9SQzEaAmVuIAEaBgiA_LyaBg',
                 'domain':'.google.com','path':'/','secure':True,'sameSite':'None'}])
            await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3,ico,css}',
                            lambda r: r.abort())
            sem = asyncio.Semaphore(CONC)
            chunk = targets[bi:bi+BROWSER_RESTART]

            async def one(t):
                nonlocal n_done, n_hit, n_phone, n_web, n_social
                async with sem:
                    res = {k: '' for k in FIELDS}
                    res['company'] = t['company']; res['postcode'] = t['postcode']
                    page = None
                    try:
                        page = await ctx.new_page()
                        q = quote(f"{t['company']} {t['postcode']}")
                        await page.goto(f'https://www.google.com/maps?q={q}&hl=en&gl=GB',
                                        wait_until='domcontentloaded', timeout=20000)
                        try:
                            await page.wait_for_function(
                                "() => document.querySelector('h1') || document.querySelector('a[href*=\"/place/\"]')",
                                timeout=10000)
                        except Exception:
                            pass
                        await page.wait_for_timeout(600)
                        s = await page.evaluate(SEARCH_JS)
                        found_name = s['h1'] if name_ok(t['company'], s['h1']) else ''
                        place_url = s['url'] if found_name else ''
                        # 列表页: 从多个候选里选名称最匹配的
                        if not found_name and s['places']:
                            best = None
                            for cand in s['places']:
                                if name_ok(t['company'], cand['label']):
                                    best = cand; break
                            if best:
                                try:
                                    await page.goto(best['href'], wait_until='domcontentloaded', timeout=15000)
                                    await page.wait_for_selector('h1', timeout=7000)
                                    await page.wait_for_timeout(400)
                                    h1 = await page.query_selector('h1')
                                    found_name = (await h1.inner_text()).strip() if h1 else best['label']
                                    place_url = page.url
                                except Exception:
                                    found_name, place_url = best['label'], best['href']
                        ok = bool(found_name)
                        res['match_name'] = (found_name or s['h1'])[:120]
                        res['match_ok'] = '1' if ok else ''
                        res['place_url'] = place_url[:250]
                        if ok:
                            n_hit += 1
                            d = await page.evaluate(DETAIL_JS)
                            res['phone'] = (d.get('phone') or '').strip()
                            site = (d.get('website') or '').strip()
                            if res['phone']: n_phone += 1
                            extra_social = []
                            if site and 'wa.me/' in site.lower():
                                extra_social.append(site)
                                res['website'] = ''
                            elif site:
                                res['website'] = site[:200]
                                n_web += 1
                            if site:
                                email, social, web_phone = await probe_website(ctx, site)
                                res['email'] = email
                                all_social = extra_social + ([social] if social else [])
                                res['social_media'] = '|'.join(all_social)[:400]
                                res['web_phone'] = web_phone
                                if social: n_social += 1
                                if not res['phone'] and web_phone:
                                    res['phone'] = web_phone
                    except Exception:
                        pass
                    finally:
                        if page:
                            try: await asyncio.wait_for(asyncio.shield(page.close()), timeout=5)
                            except:
                                try: await page.close()
                                except: pass
                    w.writerow(res); fout.flush()
                    try: os.fsync(fout.fileno())
                    except: pass
                    mark_done(t['key'])
                    n_done += 1
                    if n_done % 50 == 0:
                        el = time.time()-t0; rate = n_done/el if el else 0
                        eta = (total-n_done)/rate/3600 if rate else 0
                        print(f'  pid{PID} {n_done:,}/{total:,} 命中{n_hit:,} 电话{n_phone:,} '
                              f'官网{n_web:,} 社媒{n_social:,} | {rate:.1f}/s ETA {eta:.1f}h '
                              f'| RAM {free_ram_gb():.1f}G', flush=True)

            for ci in range(0, len(chunk), CONC*2):
                batch = chunk[ci:ci+CONC*2]
                await asyncio.gather(*[asyncio.wait_for(one(t), timeout=45) for t in batch],
                                     return_exceptions=True)
    fout.close()
    print(f'[uk pid{PID}] 完成 {n_done:,} 命中{n_hit:,} 电话{n_phone:,} 官网{n_web:,}', flush=True)

if __name__ == '__main__':
    asyncio.run(run())
