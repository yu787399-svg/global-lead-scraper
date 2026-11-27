"""
全球 200 万爬虫 — 详情页版
========================
✅ 列表页拿公司 → 点详情页抓电话/邮箱/业务类型/网站
✅ 35 并发列表 + 10 并发详情 (内存安全)
✅ 即抓即存 (一条一条存)
✅ 零去重 (保存所有)
✅ 排除中国
"""
import os, sys, csv, json, re, time, asyncio, random, argparse, urllib.parse
from datetime import datetime
from multiprocessing import Process

try:
    from playwright.async_api import async_playwright
except ImportError:
    print("❌ pip install playwright && playwright install chromium")
    sys.exit(1)

BASE = r"."
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')
DONE_FILE = os.path.join(BASE, '_scraped_urls.json')
EXCLUDE_COUNTRIES = {'China', 'China_Import'}

# ============ 列表页提取 (滚 3 次) ============
LIST_JS = """(async () => {
    var feed = document.querySelector('[role="feed"]');
    if (!feed) return [];
    for (var i = 0; i < 3; i++) {
        feed.scrollTop = feed.scrollHeight;
        await new Promise(r => setTimeout(r, 300));
    }
    var seen = new Set();
    var results = [];
    var items = feed.querySelectorAll('a[href*="/place/"]');
    var exclude = ['restaurant','cafe','hotel','bar','hospital','clinic','doctor','school','university','bank','real estate','lawyer','gym','church','government','charging station','charger','ev charging','pet','beauty','spa','salon'];
    for (var i = 0; i < items.length && results.length < 120; i++) {
        var a = items[i];
        var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
        var href = a.getAttribute('href') || '';
        var placeUrl = href.startsWith('http') ? href : ('https://www.google.com' + href);
        if (!name || !href || seen.has(name.substring(0,30).toLowerCase())) continue;
        var card = a.closest('article') || a.parentElement || a;
        var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim();
        var lower = (name + ' ' + text).toLowerCase();
        var ex = false;
        for (var x of exclude) if (lower.indexOf(x)>=0) { ex=true; break; }
        if (ex) continue;
        seen.add(name.substring(0,30).toLowerCase());
        results.push({
            name: name.replace(/\\s*[\\(（].*$/,'').trim().substring(0,150),
            placeUrl: placeUrl
        });
    }
    return results;
})()"""

# ============ 详情页提取 ============
DETAIL_JS = """() => {
    var result = { phone: '', email: '', category: '', website: '', address: '' };
    
    // 电话
    var phoneEls = document.querySelectorAll('[data-item-id="phone"], [aria-label*="Phone"], [aria-label*="电话"]');
    phoneEls.forEach(el => {
        var t = (el.innerText || el.getAttribute('aria-label') || '').trim();
        if (t && !result.phone && t.length < 50) result.phone = t.replace(/\\s+/g,' ');
    });
    if (!result.phone) {
        var tel = document.querySelector('a[href^="tel:"]');
        if (tel) result.phone = tel.getAttribute('href','').replace('tel:','').trim().substring(0,50);
    }
    
    // 邮箱 (Google Maps 很少显示，可能在 description 里)
    var emailRe = /[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}/g;
    var body = document.body ? document.body.innerText : '';
    var em = body.match(emailRe);
    if (em && em.length) result.email = em[0];
    
    // 网站 (authority 通常是域名)
    var siteEl = document.querySelector('[data-item-id="authority"]');
    if (siteEl) {
        var domain = (siteEl.innerText || '').trim();
        if (domain && domain.length < 100) result.website = domain;
    }
    // 也找 website 按钮
    if (!result.website) {
        var siteBtn = document.querySelector('[aria-label*="website"], [aria-label*="网站"]');
        if (siteBtn) {
            var href = siteBtn.getAttribute('href') || '';
            if (href.startsWith('http')) result.website = href.substring(0,200);
        }
    }
    
    // 业务类型 (description 里的标签)
    var descEl = document.querySelector('[data-item-id="description"]');
    if (descEl) result.category = descEl.innerText.trim().substring(0,200);
    if (!result.category) {
        var cats = document.querySelectorAll('.hGeKfe, .S2Ppzd');
        var catList = [];
        cats.forEach(el => { var t = el.innerText.trim(); if(t && t.length < 50) catList.push(t); });
        if (catList.length) result.category = catList.slice(0,4).join(', ');
    }
    
    // 地址
    var addrEl = document.querySelector('[data-item-id="address"], [data-address], [aria-label*="Address"], [aria-label*="地址"]');
    if (addrEl) result.address = (addrEl.innerText || '').trim().substring(0,200);
    
    return result;
}"""

# ============ 即抓即存 ============
FIELDS = ['country','city','company','phone','email','category','website','address','query','source','first_seen','place_url']

def save_one(country, city, query, businesses):
    if not businesses: return 0
    safe = re.sub(r'[\\W]', '_', country)
    d = os.path.join(BASE, safe)
    os.makedirs(d, exist_ok=True)
    csv_path = os.path.join(d, safe + '_energy.csv')
    
    rows = []
    for b in businesses:
        if not b.get('name'): continue
        rows.append({
            'country': country,
            'city': city,
            'company': b.get('name', ''),
            'phone': b.get('phone', ''),
            'email': b.get('email', ''),
            'category': b.get('category', ''),
            'website': b.get('website', ''),
            'address': b.get('address', ''),
            'query': query,
            'source': 'global_scraper',
            'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'place_url': b.get('placeUrl', '')
        })
    
    if rows:
        # 检查是否需要重写表头
        need_new_header = False
        if not os.path.exists(csv_path) or os.path.getsize(csv_path) == 0:
            need_new_header = True
        else:
            try:
                with open(csv_path, 'r', encoding='utf-8-sig') as f:
                    first = f.readline().strip()
                    existing_fields = first.split(',')
                    # 如果缺少新字段，需要重写
                    missing = [f for f in ['phone','email','website','place_url'] if f not in existing_fields]
                    if missing:
                        need_new_header = True
            except: pass
        
        if need_new_header and os.path.exists(csv_path) and os.path.getsize(csv_path) > 0:
            # 读旧数据，重写带新表头
            with open(csv_path, 'r', encoding='utf-8-sig', errors='replace') as f:
                old_rows = list(csv.DictReader(f))
            with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
                w = csv.DictWriter(f, fieldnames=FIELDS)
                w.writeheader()
                for r in old_rows:
                    # 补全缺失字段
                    for ff in FIELDS:
                        if ff not in r: r[ff] = ''
                    w.writerow(r)
        
        # 追加写入
        with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if os.path.getsize(csv_path) == 0:
                w.writeheader()
            w.writerows(rows)
    return len(rows)

# ============ Worker ============
async def run_slice(slice_urls, slice_id, total_slices, list_conc, detail_conc):
    sem_list = asyncio.Semaphore(list_conc)
    sem_detail = asyncio.Semaphore(detail_conc)
    total_saved = 0
    total_err = 0
    total_done = 0
    start = time.time()
    BATCH = 50
    
    LAUNCH = [
        '--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage',
        '--disable-gpu','--no-first-run','--disable-background-networking',
        '--disable-blink-features=AutomationControlled',
        '--media-cache-size=209715200',
    ]
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=LAUNCH)
        ctx = await browser.new_context(
            viewport={'width':1024,'height':768},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        )
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3}', lambda r: r.abort())
        
        # 抓详情页
        async def fetch_detail(place_url):
            async with sem_detail:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(place_url, wait_until='domcontentloaded', timeout=15000)
                    await page.wait_for_timeout(600 + random.randint(0, 400))
                    info = await page.evaluate(DETAIL_JS)
                    return info
                except:
                    return {}
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        # 抓列表页
        async def fetch_list(item):
            nonlocal total_saved, total_err, total_done
            async with sem_list:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=20000)
                    await page.wait_for_timeout(700 + random.randint(0, 500))
                    
                    # 列表提取
                    list_data = await page.evaluate(LIST_JS)
                    
                    if list_data:
                        # 批量抓详情
                        detail_tasks = [fetch_detail(d['placeUrl']) for d in list_data]
                        details = await asyncio.gather(*detail_tasks)
                        
                        # 合并
                        merged = []
                        for i, base in enumerate(list_data):
                            info = details[i] if i < len(details) else {}
                            merged.append({
                                'name': base['name'],
                                'placeUrl': base['placeUrl'],
                                'phone': info.get('phone',''),
                                'email': info.get('email',''),
                                'category': info.get('category',''),
                                'website': info.get('website',''),
                                'address': info.get('address',''),
                            })
                        
                        # 即抓即存
                        saved = save_one(item['country'], item['city'], item['query'], merged)
                        total_saved += saved
                    
                    total_done += 1
                    await asyncio.sleep(random.uniform(0.2, 0.8))
                except Exception as e:
                    # 重试 1 次
                    try:
                        if page: await page.close()
                        page = await ctx.new_page()
                        await page.goto(item['url'], wait_until='domcontentloaded', timeout=20000)
                        await page.wait_for_timeout(800)
                        list_data = await page.evaluate(LIST_JS)
                        if list_data:
                            detail_tasks = [fetch_detail(d['placeUrl']) for d in list_data]
                            details = await asyncio.gather(*detail_tasks)
                            merged = []
                            for i, base in enumerate(list_data):
                                info = details[i] if i < len(details) else {}
                                merged.append({
                                    'name': base['name'],
                                    'placeUrl': base['placeUrl'],
                                    'phone': info.get('phone',''),
                                    'email': info.get('email',''),
                                    'category': info.get('category',''),
                                    'website': info.get('website',''),
                                    'address': info.get('address',''),
                                })
                            saved = save_one(item['country'], item['city'], item['query'], merged)
                            total_saved += saved
                    except:
                        total_err += 1
                    total_done += 1
                    await asyncio.sleep(random.uniform(0.3, 1.0))
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        # 分批
        for bi in range(0, len(slice_urls), BATCH):
            batch = slice_urls[bi:bi+BATCH]
            urls_done = []
            tasks = []
            for item in batch:
                urls_done.append(item['url'])
                tasks.append(fetch_list(item))
            await asyncio.gather(*tasks)
            
            # 标记已爬
            global _done_set
            _done_set.update(urls_done)
            if len(_done_set) % 500 == 0:
                _flush_done()
            
            # 进度
            elapsed = time.time() - start
            rate = total_done / max(elapsed, 1)
            bar = '█' * (total_done * 30 // len(slice_urls))
            eta = (len(slice_urls) - total_done) / max(rate, 0.1) / 60
            print(f"\r  [slice{slice_id}] [{bar}] {total_done}/{len(slice_urls):,} | +{total_saved:,} | {rate:.1f}/s | err={total_err} | eta={eta:.0f}m", end='', flush=True)
        
        _flush_done()
        await ctx.close()
        await browser.close()
    
    elapsed = time.time() - start
    print(f"\n  ✅ slice{slice_id}: +{total_saved:,} | err={total_err} | {elapsed:.0f}s | {len(slice_urls)/max(elapsed,1):.1f} URL/s")
    
    state = {'slice': slice_id, 'saved': total_saved, 'done': total_done, 'err': total_err, 'time': elapsed}
    with open(os.path.join(BASE, f'_result_slice{slice_id}.json'), 'w') as f:
        json.dump(state, f)

# ============ 全局变量 ============
_done_set = set()
def _flush_done():
    try:
        with open(DONE_FILE, 'w', encoding='utf-8') as f:
            json.dump(list(_done_set), f)
    except: pass

# ============ 主入口 ============
if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--list-conc', type=int, default=35)
    parser.add_argument('--detail-conc', type=int, default=10)
    args = parser.parse_args()
    
    print("=" * 70)
    print(f"🌍 全球 200 万爬虫 | 详情页版")
    print(f"   列表并发: {args.list_conc} | 详情并发: {args.detail_conc}")
    print(f"   抓取: 名称 + 电话 + 邮箱 + 业务类型 + 网站 + 地址")
    print(f"   排除中国 | 即抓即存 | 零去重")
    print("=" * 70)
    
    with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
        queue = json.load(f)
    
    done_urls = set()
    if os.path.exists(DONE_FILE):
        try:
            with open(DONE_FILE, 'r', encoding='utf-8') as f:
                done_urls = set(json.load(f))
        except: pass
    
    pending = [q for q in queue 
               if q.get('country','') not in EXCLUDE_COUNTRIES 
               and q.get('url','') not in done_urls]
    
    print(f"\n📦 队列: {len(queue):,} | 排除中国: {sum(1 for q in queue if q.get('country','') in EXCLUDE_COUNTRIES):,}")
    print(f"   已爬 URL: {len(done_urls):,}")
    print(f"   ✅ 待处理: {len(pending):,}")
    
    _done_set = done_urls
    
    asyncio.run(run_slice(pending, 0, 1, args.list_conc, args.detail_conc))
    
    # 汇总
    print(f"\n{'='*70}")
    total_saved = 0
    for f in os.listdir(BASE):
        if f.startswith('_result_slice') and f.endswith('.json'):
            with open(os.path.join(BASE, f)) as fh:
                s = json.load(fh)
                total_saved += s['saved']
                print(f"  slice{s['slice']}: +{s['saved']:,} | err={s['err']}")
    
    total_csv = 0
    for dname in os.listdir(BASE):
        dpath = os.path.join(BASE, dname)
        if not os.path.isdir(dpath): continue
        cf = os.path.join(dpath, dname + '_energy.csv')
        if not os.path.exists(cf): continue
        try:
            with open(cf, 'r', encoding='utf-8-sig') as f:
                total_csv += sum(1 for _ in f) - 1
        except: pass
    
    print(f"\n📊 CSV 总计: {total_csv:,}")
    print(f"   本轮新增: +{total_saved:,}")
    print(f"   目标: 2,000,000")
    if total_csv >= 2_000_000:
        print(f"   🎉 达标!")
    else:
        print(f"   📈 还差: {2_000_000 - total_csv:,}")
