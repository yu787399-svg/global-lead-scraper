"""展会爬虫 — 独立进程 3/3
功能:
  1. 把已有 _show_*.json 的 270 家公司写入对应国家 CSV
  2. 对缺失信息的 146 家公司, 去 Google Maps 搜索深度补全 (邮箱/官网/社媒)
  3. 每条 URL 实时 append 到 _done_shows.log, 随时可停可续
"""
import os, sys, json, csv, re, asyncio, random, time
from datetime import datetime
from playwright.async_api import async_playwright

BASE = r"."
SHOW_FILES = sorted([f for f in os.listdir(BASE) if f.startswith('_show_') and f.endswith('.json')])
DONE_LOG = os.path.join(BASE, '_done_shows.log')  # ✅ 独立的展会 done 日志
FIELDS = ['country','city','company','phone','email','website','address','category','social_media','query','source','first_seen','place_url','whatsapp_link']

# ====== Step 1: 合并已有展会数据到 CSV (带 flag 文件去重, 快速) ======
IMPORT_FLAG = os.path.join(BASE, '_shows_imported.flag')
SHOWS_INDEX = os.path.join(BASE, '_shows_index.json')  # 已写入的公司 key 集合

def load_shows_index():
    if os.path.exists(SHOWS_INDEX):
        try:
            with open(SHOWS_INDEX, 'r', encoding='utf-8') as f:
                return set(json.load(f))
        except: pass
    return set()

def save_shows_index(s):
    try:
        with open(SHOWS_INDEX, 'w', encoding='utf-8') as f:
            json.dump(list(s), f)
    except: pass

def merge_shows_to_csv(force=False):
    flag_exists = os.path.exists(IMPORT_FLAG)
    if flag_exists and not force:
        print("[Shows] Step 1: 已完成 (_shows_imported.flag), 跳过合并")
        return 0
    
    print("[Shows] Step 1: 合并展会公司...")
    all_companies = []
    for fn in SHOW_FILES:
        fp = os.path.join(BASE, fn)
        try:
            with open(fp, 'r', encoding='utf-8', errors='replace') as f:
                data = json.load(f)
            for item in data:
                item['_source_file'] = fn
                all_companies.append(item)
        except Exception as e:
            print(f"  skip {fn}: {e}")

    existing_index = load_shows_index()
    new_written = 0
    
    for item in all_companies:
        country = str(item.get('country','Unknown')).strip() or 'Unknown'
        company = str(item.get('company','')).strip()
        if not company: continue
        
        phone = str(item.get('phone','')).strip()
        key = company.lower() + '|' + phone[:10]
        if key in existing_index: continue
        existing_index.add(key)
        
        safe = re.sub(r'[\W]', '_', country)
        csv_path = os.path.join(BASE, safe, safe + '_energy.csv')
        os.makedirs(os.path.dirname(csv_path), exist_ok=True)
        
        source = str(item.get('source','show')).strip() or item['_source_file'].replace('_show_','').replace('.json','')
        if source in ('auto_fetch', 'auto_fetch_async', 'other_shows', 'show') and item.get('_source_file'):
            source = item['_source_file'].replace('_show_','').replace('.json','')
        
        clean = re.sub(r'[^0-9+]', '', phone)
        wa = f"https://wa.me/{clean.replace('+','')}" if len(clean) >= 6 else ''
        
        row = {
            'country': country,
            'city': str(item.get('city','')).strip(),
            'company': company,
            'phone': phone,
            'email': str(item.get('email','')).strip(),
            'website': str(item.get('website','')).strip(),
            'address': str(item.get('address','')).strip(),
            'category': 'Show/Exhibition',
            'social_media': '',
            'query': f'show:{source}',
            'source': source,
            'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'place_url': '',
            'whatsapp_link': wa
        }
        with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if os.path.getsize(csv_path) == 0: w.writeheader()
            w.writerow(row)
        new_written += 1
    
    save_shows_index(existing_index)
    
    # 写 flag
    with open(IMPORT_FLAG, 'w') as f:
        f.write(str(datetime.now()))
    
    print(f"  ✅ 完成! 新增 {new_written} 家 | 累计索引 {len(existing_index)}")
    return new_written

# ====== Step 2: 生成补全 URL 队列 ======
def build_enrich_queue():
    all_companies = []
    for fn in SHOW_FILES:
        fp = os.path.join(BASE, fn)
        try:
            with open(fp, 'r', encoding='utf-8', errors='replace') as f:
                all_companies.extend(json.load(f))
        except: pass
    
    need = [c for c in all_companies if c.get('company') and (not c.get('email') or not c.get('website'))]
    urls = []
    for c in need:
        co = c.get('company','').strip()
        country = c.get('country','Unknown').strip()
        if not co: continue
        clean = re.sub(r'\b(LIMITED|LTD|PVT|PRIVATE|GmbH|INC|CORP|LLC|SA|AG|PTY|Co|Company)\b', '', co, flags=re.IGNORECASE)
        clean = re.sub(r'[^\w\s&]', ' ', clean)
        clean = re.sub(r'\s+', ' ', clean).strip()
        if len(clean) <= 3: continue
        
        search_q = clean + ' ' + country
        url = 'https://www.google.com/maps/search/' + search_q.replace(' ', '+')
        urls.append({
            'url': url,
            'country': country,
            'city': c.get('city',''),
            'query': f'company:{co}',
            '_orig_company': co,
            '_source': c.get('source','show'),
            '_orig_email': c.get('email',''),
            '_orig_website': c.get('website',''),
            '_orig_phone': c.get('phone',''),
            '_orig_address': c.get('address',''),
        })
    
    print(f"  需要补全的公司: {len(urls)} 家 (缺邮箱或官网)")
    return urls

# ====== Step 3: 爬取补全队列 ======
def load_done_show_urls():
    done = set()
    if os.path.exists(DONE_LOG):
        try:
            with open(DONE_LOG, 'r', encoding='utf-8', errors='replace') as f:
                for line in f:
                    line = line.strip()
                    if line: done.add(line)
        except: pass
    return done

def append_done_show(url):
    try:
        with open(DONE_LOG, 'a', encoding='utf-8') as f:
            f.write(url + '\n')
    except: pass

# 双模式提取 JS (复用 maps 爬虫的, 加一个: 匹配原始公司名)
EXTRACT_MAIN = """(async () => {
    var results = [];
    var allText = document.body ? document.body.innerText || '' : '';
    
    var aTags = document.querySelectorAll('a[href*="/place/"]');
    if (aTags.length > 0) {
        var seen = new Set();
        var phoneRe = /(?:\\+?\\d{1,3}[\\s\\-]?)?\\(?\\d{2,4}\\)?[\\s\\-]?\\d{3,4}[\\s\\-]?\\d{3,4}/;
        for (var i = 0; i < aTags.length && results.length < 10; i++) {
            var a = aTags[i];
            var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
            if (!name || seen.has(name.substring(0,30).toLowerCase())) continue;
            seen.add(name.substring(0,30).toLowerCase());
            var card = a.closest('article') || a.closest('[data-review-id]') || a.parentElement;
            var cardHtml = card.outerHTML;
            var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim();
            var phone = '';
            var telMatch = cardHtml.match(/href="tel:([^"]+)"/);
            if (telMatch) phone = telMatch[1].replace(/[^\\d+]/g,'').substring(0,30);
            if (!phone) { var pm = text.match(phoneRe); if (pm) phone = pm[0].replace(/[^\\d+\\s\\-()]/g,'').trim().substring(0,30); }
            var category = '';
            var parts = text.split(' | ');
            for (var p = 0; p < parts.length; p++) {
                var t = parts[p].trim();
                if (t && t.length > 3 && t.length < 80 && !phoneRe.test(t) && !/^\\+?\\d/.test(t) && t !== name) { category = t.substring(0,80); break; }
            }
            var placeUrl = a.getAttribute('href') || '';
            if (placeUrl && !placeUrl.startsWith('http')) placeUrl = 'https://www.google.com' + placeUrl;
            results.push({ name: name.replace(/\\s*[\\(（].*$/,'').trim().substring(0,150), phone: phone, category: category, address: text.substring(0,200), place_url: placeUrl, email: '', website: '', social_media: '' });
        }
        if (results.length > 0) return { mode: 'list', items: results };
    }
    var nameEl = document.querySelector('h1');
    var detailName = nameEl ? (nameEl.innerText || '').trim() : '';
    var curUrl = window.location.href;
    if (!detailName) return { mode: 'empty', items: [] };
    var detailPhone = '';
    var dtel = document.querySelector('a[href^="tel:"]');
    if (dtel) detailPhone = (dtel.getAttribute('href')||'').replace('tel:','').replace(/[^\\d+]/g,'').substring(0,30);
    var website = '';
    var siteMatch = allText.match(/(https?:\\/\\/(?!.*google)[\\w.-]+\\.(?!google)[a-z]{2,}[\\w\\-._~:/?#\\[\\]@!$&'()*+,;=%]*)/i);
    if (siteMatch) website = siteMatch[1].substring(0,200);
    var email = '';
    var emMatch = allText.match(/[\\w.+-]+@[\\w-]+\\.[\\w.-]+/);
    if (emMatch) email = emMatch[0];
    var socials = [];
    var sm = allText.match(/(facebook|instagram|linkedin|twitter|x)\\.com\\/[\\w\\-/@]+/gi);
    if (sm) socials = sm.slice(0, 4);
    results.push({ name: detailName.substring(0,150), phone: detailPhone, email: email, website: website, social_media: socials.join('|'), category: '', address: '', place_url: curUrl });
    return { mode: 'detail', items: results };
})()"""

def save_enriched(item, results):
    """展会补全: 合并 Google 数据到 CSV"""
    if not results or not results.get('items'): return
    
    orig_company = item.get('_orig_company', '').lower()
    country = item['country']
    orig_email = item.get('_orig_email','')
    orig_website = item.get('_orig_website','')
    orig_phone = item.get('_orig_phone','')
    orig_address = item.get('_orig_address','')
    
    # 在 Google 返回的结果里找最匹配的公司
    best = None
    best_score = 0
    for biz in results['items']:
        if not biz.get('name'): continue
        bn = biz['name'].lower()
        score = 0
        if orig_company and (orig_company in bn or bn in orig_company): score += 10
        if orig_company:
            for word in orig_company.split():
                if len(word) > 3 and word in bn: score += 1
        if score > best_score:
            best_score = score
            best = biz
    
    # 如果找不到好匹配, 用第一个
    if not best and results['items']:
        best = results['items'][0]
    
    if not best: return
    
    # 合并 (Google 信息优先填空)
    final_email = orig_email or best.get('email','') or ''
    final_website = orig_website or best.get('website','') or ''
    final_phone = orig_phone or best.get('phone','') or ''
    final_address = orig_address or best.get('address','') or ''
    final_social = best.get('social_media','') or ''
    final_category = best.get('category','') or 'Show/Exhibition'
    
    safe = re.sub(r'[\W]', '_', country)
    csv_path = os.path.join(BASE, safe, safe + '_energy.csv')
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    
    # 已存在检查
    existing = set()
    if os.path.exists(csv_path):
        try:
            with open(csv_path, 'r', encoding='utf-8-sig', errors='replace') as f:
                for row in csv.DictReader(f):
                    cn = str(row.get('company','')).strip().lower()
                    ph = str(row.get('phone','')).strip()[:10]
                    if cn: existing.add(cn + '|' + ph)
        except: pass
    
    key = item['_orig_company'].lower() + '|' + final_phone[:10]
    if key in existing: return
    
    clean = re.sub(r'[^0-9+]', '', final_phone)
    wa = f"https://wa.me/{clean.replace('+','')}" if len(clean) >= 6 else ''
    
    row = {
        'country': country,
        'city': item.get('city',''),
        'company': item['_orig_company'],
        'phone': final_phone,
        'email': final_email,
        'website': final_website,
        'address': final_address,
        'category': final_category,
        'social_media': final_social,
        'query': item['query'],
        'source': item.get('_source','show_enrich'),
        'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'place_url': best.get('place_url',''),
        'whatsapp_link': wa
    }
    with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if os.path.getsize(csv_path) == 0: w.writeheader()
        w.writerow(row)

async def run_show_crawler(enrich_urls, concurrency=8):
    done_set = load_done_show_urls()
    pending = [u for u in enrich_urls if u['url'] not in done_set]
    
    if not pending:
        print("[Shows] 补全队列全部完成")
        return
    
    print(f"[Shows] 补全队列: {len(enrich_urls)} total, {len(done_set)} done, {len(pending)} pending")
    
    LAUNCH = ['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled']
    UAS = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
    ]
    
    total_done = 0; total_err = 0; t0 = time.time()
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=LAUNCH)
        ctx = await browser.new_context(viewport={'width':1280,'height':900}, user_agent=random.choice(UAS), locale='en-US')
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3,ico}', lambda r: r.abort())
        
        sem = asyncio.Semaphore(concurrency)
        
        async def fetch(item):
            async with sem:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=15000)
                    await page.wait_for_timeout(200)
                    result = await page.evaluate(EXTRACT_MAIN)
                    save_enriched(item, result)
                    return True
                except Exception:
                    return False
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        for ci in range(0, len(pending), min(concurrency*2, 20)):
            batch = pending[ci:ci+min(concurrency*2, 20)]
            tasks = [asyncio.wait_for(fetch(u), timeout=25) for u in batch]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, r in enumerate(results):
                total_done += 1
                url = batch[i]['url']
                done_set.add(url)
                append_done_show(url)
                if isinstance(r, Exception) or not r:
                    total_err += 1
            
            elapsed = time.time() - t0
            rate = total_done / max(elapsed, 1)
            err_rate = total_err * 100 // max(total_done, 1)
            eta = (len(pending) - total_done) / max(rate, 0.1)
            print(f"[Shows] {total_done}/{len(pending)} | {rate:.1f}/s | err={total_err}({err_rate}%) | ETA {eta:.0f}s")
        
        await browser.close()
    
    print(f"[Shows] ALL DONE! {total_done} URLs processed in {time.time()-t0:.0f}s")

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--skip-import', action='store_true', help='跳过 Step 1 合并')
    parser.add_argument('--concurrency', type=int, default=8)
    args = parser.parse_args()
    
    print("=" * 60)
    print("  SHOWS Crawler (独立进程 3/3)")
    print("=" * 60)
    
    # Step 1: 合并已有展会数据
    if not args.skip_import:
        merge_shows_to_csv()
    
    # Step 2: 构建补全队列
    urls = build_enrich_queue()
    
    if not urls:
        print("[Shows] 没有需要补全的公司")
        return
    
    # Step 3: 爬取补全
    try:
        asyncio.run(run_show_crawler(urls, args.concurrency))
    except KeyboardInterrupt:
        print("\n[Shows] interrupted — done URLs already saved")

if __name__ == '__main__':
    main()
