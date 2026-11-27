"""
全球 200 万爬虫 v2 — 多进程按国家分组
======================================
✅ save_one 纯 append (零检查, I/O 快速)
✅ 多进程: 每个进程负责不同国家 (不冲突写 CSV)
✅ 列表页正则提取: 名称 + 电话 + 业务类型 + 地址
✅ 排除中国, URL 断点续传
✅ 即抓即存
"""
import os, sys, csv, json, re, time, asyncio, random, argparse
from datetime import datetime
from multiprocessing import Process

try:
    from playwright.async_api import async_playwright
except ImportError:
    print("pip install playwright && playwright install chromium")
    sys.exit(1)

BASE = r"."
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')
DONE_FILE = os.path.join(BASE, '_scraped_urls.json')
EXCLUDE_COUNTRIES = {'China', 'China_Import'}
FIELDS = ['country','city','company','phone','email','category','website','address','query','source','first_seen','place_url']

# ============ 提取 JS (列表页直接抓) ============
EXTRACT = """(async () => {
    var feed = document.querySelector('[role="feed"]');
    if (!feed) return [];
    for (var i = 0; i < 1; i++) {
        feed.scrollTop = feed.scrollHeight;
        await new Promise(r => setTimeout(r, 300));
    }
    var seen = new Set();
    var results = [];
    var items = feed.querySelectorAll('a[href*="/place/"]');
    var exclude = ['restaurant','cafe','hotel','bar','hospital','clinic','doctor','school','university','bank','real estate','lawyer','gym','church','government','charging station','charger','ev charging','pet','beauty','spa','salon'];
    var phoneRe = /\\+?[\\d\\s\\-()]{7,20}/;
    for (var i = 0; i < items.length && results.length < 80; i++) {
        var a = items[i];
        var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
        if (!name || seen.has(name.substring(0,30).toLowerCase())) continue;
        var card = a.closest('article') || a.parentElement || a;
        var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim();
        var lower = (name + ' ' + text).toLowerCase();
        var ex = false;
        for (var x of exclude) if (lower.indexOf(x)>=0) { ex=true; break; }
        if (ex) continue;
        seen.add(name.substring(0,30).toLowerCase());
        var phone = '';
        var pm = text.match(phoneRe);
        if (pm) phone = pm[0].replace(/\\s+/g,' ').trim().substring(0,30);
        var category = '';
        var parts = text.split(' | ');
        for (var p of parts) {
            var t = p.trim();
            if (t && t.length < 40 && !phoneRe.test(t) && !/^\\d/.test(t) && t !== name) {
                category = t.substring(0,60);
                break;
            }
        }
        results.push({
            name: name.replace(/\\s*[\\(（].*$/,'').trim().substring(0,150),
            address: text.substring(0,200),
            phone: phone,
            category: category
        });
    }
    return results;
})()"""

# ============ save_one — 纯 append, 零检查 ============
def save_one(country, city, query, businesses):
    if not businesses: return 0
    safe = re.sub(r'[\\W]', '_', country)
    csv_path = os.path.join(BASE, safe, safe + '_energy.csv')
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    
    rows = []
    for biz in businesses:
        if not biz.get('name'): continue
        rows.append({
            'country': country, 'city': city,
            'company': biz['name'],
            'phone': biz.get('phone', ''),
            'email': '',
            'category': biz.get('category', ''),
            'website': '',
            'address': biz.get('address', ''),
            'query': query, 'source': 'global_scraper',
            'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'place_url': ''
        })
    
    if rows:
        with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if os.path.getsize(csv_path) == 0: w.writeheader()
            w.writerows(rows)
    return len(rows)

# ============ 多进程共享 ============
_done_set = set()
def _flush_done():
    try:
        with open(DONE_FILE, 'w', encoding='utf-8') as f:
            json.dump(list(_done_set), f)
    except: pass

# ============ Worker: 负责指定国家集合 ============
async def run_worker(countries_this_proc, proc_id, total_procs, concurrency):
    global _done_set
    sem = asyncio.Semaphore(concurrency)
    total_saved = 0
    total_err = 0
    total_done = 0
    start = time.time()
    BATCH = 50
    
    # 加载队列
    with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
        queue = json.load(f)
    done_urls = set()
    if os.path.exists(DONE_FILE):
        try:
            with open(DONE_FILE, 'r', encoding='utf-8') as f:
                done_urls = set(json.load(f))
        except: pass
    _done_set = done_urls
    
    # 只取本进程负责的国家
    pending = [q for q in queue 
               if q.get('country','') in countries_this_proc 
               and q['url'] not in done_urls]
    
    print(f"\n🔧 proc{proc_id}: {len(countries_this_proc)} 国 | {len(pending):,} URL | 并发 {concurrency}")
    
    if not pending:
        print(f"  空! 跳过")
        return
    
    LAUNCH = [
        '--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage',
        '--disable-gpu','--no-first-run','--disable-background-networking',
        '--disable-blink-features=AutomationControlled','--media-cache-size=104857600',
    ]
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=LAUNCH)
        ctx = await browser.new_context(
            viewport={'width':1024,'height':768},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        )
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3}', lambda r: r.abort())
        
        async def fetch(item):
            nonlocal total_saved, total_err, total_done
            async with sem:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=18000)
                    await page.wait_for_timeout(500 + random.randint(0, 300))
                    biz = await page.evaluate(EXTRACT)
                    total_saved += save_one(item['country'], item['city'], item['query'], biz)
                    total_done += 1
                    await asyncio.sleep(random.uniform(0.1, 0.4))
                except Exception as e:
                    try:
                        if page: await page.close()
                        page = await ctx.new_page()
                        await page.goto(item['url'], wait_until='domcontentloaded', timeout=18000)
                        await page.wait_for_timeout(800)
                        biz = await page.evaluate(EXTRACT)
                        total_saved += save_one(item['country'], item['city'], item['query'], biz)
                    except:
                        total_err += 1
                    total_done += 1
                    await asyncio.sleep(random.uniform(0.3, 0.8))
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        for bi in range(0, len(pending), BATCH):
            batch = pending[bi:bi+BATCH]
            urls_done = []
            tasks = [fetch(item) for item in batch]
            await asyncio.gather(*tasks)
            
            for item in batch:
                _done_set.add(item['url'])
            if bi % 1000 == 0:
                _flush_done()
            
            elapsed = time.time() - start
            rate = total_done / max(elapsed, 1)
            bar = '█' * (total_done * 30 // max(len(pending),1))
            eta = (len(pending) - total_done) / max(rate, 0.1) / 60
            print(f"\r  proc{proc_id} [{bar}] {total_done}/{len(pending):,} | +{total_saved:,} | {rate:.1f}/s | err={total_err} | eta={eta:.0f}m", end='', flush=True)
        
        _flush_done()
        await ctx.close()
        await browser.close()
    
    elapsed = time.time() - start
    print(f"\n  ✅ proc{proc_id}: +{total_saved:,} | err={total_err} | {elapsed:.0f}s | {len(pending)/max(elapsed,1):.1f} URL/s")
    
    with open(os.path.join(BASE, f'_p{proc_id}.json'), 'w') as f:
        json.dump({'proc':proc_id,'saved':total_saved,'done':total_done,'err':total_err,'time':elapsed}, f)

# ============ 多进程入口 ============
def start_worker(proc_id, total_procs, concurrency):
    # 加载国家列表
    with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
        queue = json.load(f)
    
    # 取所有国家 (排除中国)
    all_countries = sorted(set(
        q['country'] for q in queue 
        if q.get('country','') not in EXCLUDE_COUNTRIES
    ))
    
    # 按国家数均匀分给进程
    chunk_size = (len(all_countries) + total_procs - 1) // total_procs
    start_idx = proc_id * chunk_size
    end_idx = min(start_idx + chunk_size, len(all_countries))
    my_countries = all_countries[start_idx:end_idx]
    
    print(f"proc{proc_id}: {len(my_countries)} 国 ({start_idx}-{end_idx-1})")
    
    # 用 asyncio.run 启动
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(run_worker(my_countries, proc_id, total_procs, concurrency))

# ============ 主入口 ============
if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--processes', type=int, default=1)
    parser.add_argument('--concurrency', type=int, default=20)
    args = parser.parse_args()
    
    print("=" * 70)
    print(f"🌍 全球 200 万爬虫 v2 | 多进程按国家分组")
    print(f"   {args.processes} 进程 × {args.concurrency} 并发")
    print(f"   抓: 名称+电话+业务+地址 | 排除中国")
    print(f"   纯 append | 即抓即存 | 断点续传")
    print("=" * 70)
    
    with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
        queue = json.load(f)
    all_countries = sorted(set(
        q['country'] for q in queue 
        if q.get('country','') not in EXCLUDE_COUNTRIES
    ))
    print(f"\n📦 总队列: {len(queue):,} | {len(all_countries)} 国")
    
    if args.processes == 1:
        print(f"🚀 单进程跑全部 {len(all_countries)} 国...")
        start_worker(0, 1, args.concurrency)
    else:
        print(f"🚀 {args.processes} 进程并行 (每个进程 ~{len(all_countries)//args.processes} 国)...")
        procs = []
        for i in range(args.processes):
            p = Process(target=start_worker, args=(i, args.processes, args.concurrency))
            p.start()
            procs.append(p)
            print(f"  ✅ 进程 {i} 启动")
            time.sleep(3)
        
        try:
            for p in procs:
                p.join()
        except KeyboardInterrupt:
            print("\n⚠️  停止所有进程...")
            for p in procs:
                p.terminate()
            time.sleep(3)
            for p in procs:
                if p.is_alive(): p.kill()
    
    # 汇总
    print(f"\n{'='*70}")
    total_saved = 0
    for f in os.listdir(BASE):
        if f.startswith('_p') and f.endswith('.json'):
            with open(os.path.join(BASE, f)) as fh:
                s = json.load(fh)
                total_saved += s['saved']
                print(f"  proc{s['proc']}: +{s['saved']:,} | err={s['err']}")
    
    total_csv = 0
    with_phone = 0
    for d in os.listdir(BASE):
        dpath = os.path.join(BASE, d)
        if not os.path.isdir(dpath) or d.startswith('_'): continue
        cf = os.path.join(dpath, d + '_energy.csv')
        if not os.path.exists(cf): continue
        try:
            with open(cf, 'r', encoding='utf-8-sig', errors='replace') as f:
                r = csv.DictReader(f)
                for row in r:
                    total_csv += 1
                    if row.get('phone','').strip(): with_phone += 1
        except: pass
    
    print(f"\n📊 CSV 总计: {total_csv:,}")
    print(f"   有电话: {with_phone:,} ({with_phone*100//max(total_csv,1)}%)")
    print(f"   目标: 2,000,000 | 还差: {2_000_000 - total_csv:,}")
