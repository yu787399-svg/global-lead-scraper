"""
全球 200 万爬虫 — 用户版
========================
✅ 基于 V3/V4 稳定架构
✅ URL 状态持久化 (已爬的不重复爬)
✅ 排除中国
✅ multiprocessing 多进程并行
✅ 每个国家单独 CSV
✅ 即抓即存
"""
import os, sys, csv, json, re, time, asyncio, random, argparse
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

# ============ 城市级跳过 ============
def load_cities_done():
    """从 CSV 提取已爬过的城市 — 这些城市直接跳过"""
    cities = set()
    for d in os.listdir(BASE):
        dpath = os.path.join(BASE, d)
        if not os.path.isdir(dpath): continue
        csvp = os.path.join(dpath, d + '_energy.csv')
        if not os.path.exists(csvp): continue
        try:
            with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
                for row in csv.DictReader(f):
                    city = row.get('city','').strip()
                    country = row.get('country','').strip()
                    if city and country:
                        cities.add((country, city))
        except: pass
    return cities

# ============ URL 状态管理 ============
def load_queue(skip_cities=True):
    with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
        queue = json.load(f)
    
    # 加载已爬 URL
    done_urls = set()
    if os.path.exists(DONE_FILE):
        try:
            with open(DONE_FILE, 'r', encoding='utf-8') as f:
                done_urls = set(json.load(f))
        except: pass
    
    # 加载已爬城市
    cities_done = load_cities_done() if skip_cities else set()
    
    # 过滤: 排除中国 + 排除已爬 URL + 排除已爬城市
    pending = []
    skip_city_count = 0
    for q in queue:
        if q.get('country','') in EXCLUDE_COUNTRIES: continue
        url = q.get('url','')
        if url in done_urls: continue
        if skip_cities and (q.get('country',''), q.get('city','')) in cities_done:
            skip_city_count += 1
            continue
        pending.append(q)
    
    print(f"📦 队列总数: {len(queue):,}")
    print(f"   排除中国:   {sum(1 for q in queue if q.get('country','') in EXCLUDE_COUNTRIES):,}")
    print(f"   已爬 URL:   {len(done_urls):,}")
    if skip_cities:
        print(f"   已爬城市:   {len(cities_done)} ({skip_city_count:,} URL 跳过)")
    print(f"   ✅ 待处理:  {len(pending):,}")
    return pending

_done_set = set()
_done_file_handle = None

def mark_done(urls):
    """标记 URL 为已爬 — 每 500 个刷一次盘"""
    global _done_set, _done_file_handle
    _done_set.update(urls)
    if len(_done_set) % 500 == 0:
        _flush_done()

def _flush_done():
    global _done_set
    try:
        with open(DONE_FILE, 'w', encoding='utf-8') as f:
            json.dump(list(_done_set), f)
    except: pass

# ============ 提取 JS — 列表页直接抓名称+电话+业务 ============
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
        
        // 正则提取电话
        var phone = '';
        var pm = text.match(phoneRe);
        if (pm) phone = pm[0].replace(/\\s+/g,' ').trim().substring(0,30);
        
        // 提取业务类型 (· 或 | 分隔的标签)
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

# ============ 即抓即存 — 保存一切，零去重 ============
def save_one(country, city, query, businesses):
    if not businesses: return 0
    safe = re.sub(r'[\\W]', '_', country)
    d = os.path.join(BASE, safe)
    os.makedirs(d, exist_ok=True)
    csv_path = os.path.join(d, safe + '_energy.csv')
    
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
        FIELDS = ['country','city','company','phone','email','category','website','address','query','source','first_seen','place_url']
        # 检查表头兼容
        need_header = not os.path.exists(csv_path) or os.path.getsize(csv_path) == 0
        if not need_header:
            try:
                with open(csv_path, 'r', encoding='utf-8-sig') as f:
                    first = f.readline().strip()
                    if 'phone' not in first or 'email' not in first or 'website' not in first or 'place_url' not in first:
                        need_header = True
            except: pass
        if need_header and os.path.exists(csv_path) and os.path.getsize(csv_path) > 0:
            with open(csv_path, 'r', encoding='utf-8-sig', errors='replace') as f:
                old = list(csv.DictReader(f))
            with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
                w = csv.DictWriter(f, fieldnames=FIELDS)
                w.writeheader()
                for r in old:
                    for ff in FIELDS:
                        if ff not in r: r[ff] = ''
                    r.pop(None, None)
                    w.writerow(r)
        with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if os.path.getsize(csv_path) == 0: w.writeheader()
            w.writerows(rows)
    return len(rows)

# ============ Worker (每个进程跑这个) ============
async def run_slice(slice_urls, slice_id, total_slices, concurrency):
    sem = asyncio.Semaphore(concurrency)
    total_added = 0
    total_err = 0
    total_done = 0
    start = time.time()
    BATCH = 50
    
    LAUNCH = [
        '--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage',
        '--disable-gpu','--no-first-run','--disable-background-networking',
        '--disable-blink-features=AutomationControlled',
        '--media-cache-size=209715200','--disk-cache-dir=' + os.path.join(BASE, '_chrome_cache'),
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
            nonlocal total_added, total_err, total_done
            async with sem:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=18000)
                    await page.wait_for_timeout(500 + random.randint(0, 300))
                    biz = await page.evaluate(EXTRACT)
                    added = save_one(item['country'], item['city'], item['query'], biz)
                    total_added += added
                    total_done += 1
                    await asyncio.sleep(random.uniform(0.1, 0.4))
                except Exception as e:
                    try:
                        if page: await page.close()
                        page = await ctx.new_page()
                        await page.goto(item['url'], wait_until='domcontentloaded', timeout=18000)
                        await page.wait_for_timeout(800)
                        biz = await page.evaluate(EXTRACT)
                        added = save_one(item['country'], item['city'], item['query'], biz)
                        total_added += added
                    except:
                        total_err += 1
                    total_done += 1
                    await asyncio.sleep(random.uniform(0.3, 0.8))
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        # 分批处理, 每批 50 URL
        for bi in range(0, len(slice_urls), BATCH):
            batch = slice_urls[bi:bi+BATCH]
            urls_done = []
            tasks = []
            
            for item in batch:
                urls_done.append(item['url'])
                tasks.append(fetch(item))
            
            await asyncio.gather(*tasks)
            
            # 标记已爬
            mark_done(urls_done)
            
            # 进度
            elapsed = time.time() - start
            rate = total_done / max(elapsed, 1)
            bar = '█' * (total_done * 30 // len(slice_urls))
            eta = (len(slice_urls) - total_done) / max(rate, 0.1) / 60
            print(f"\r  [slice{slice_id}] [{bar}] {total_done}/{len(slice_urls):,} | +{total_added:,} | {rate:.1f}/s | err={total_err} | eta={eta:.0f}m", end='', flush=True)
        
        # 最终刷盘
        _flush_done()
        
        await ctx.close()
        await browser.close()
    
    elapsed = time.time() - start
    print(f"\n  ✅ slice{slice_id} 完成! +{total_added:,} | err={total_err} | {elapsed:.0f}s | {len(slice_urls)/max(elapsed,1):.1f} URL/s")
    
    # 写状态文件
    state = {'slice': slice_id, 'total_slices': total_slices, 'added': total_added, 'done': total_done, 'err': total_err, 'time': elapsed}
    with open(os.path.join(BASE, f'_result_slice{slice_id}.json'), 'w') as f:
        json.dump(state, f)

def worker(slice_id, total_slices, concurrency):
    """多进程入口"""
    # 重新加载队列 (子进程独立)
    with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
        queue = json.load(f)
    
    # 每个进程独立加载已爬 URL + 已爬城市
    done_urls = set()
    if os.path.exists(DONE_FILE):
        try:
            with open(DONE_FILE, 'r', encoding='utf-8') as f:
                done_urls = set(json.load(f))
        except: pass
    
    cities_done = set()  # 不跳城市了!
    
    pending = [q for q in queue 
               if q.get('country','') not in EXCLUDE_COUNTRIES 
               and q.get('url','') not in done_urls]
    
    slice_size = len(pending) // total_slices + 1
    start = slice_id * slice_size
    end = min(start + slice_size, len(pending))
    my_slice = pending[start:end]
    
    print(f"slice{slice_id}: {len(my_slice):,} URL | 并发 {concurrency}")
    asyncio.run(run_slice(my_slice, slice_id, total_slices, concurrency))

# ============ 主入口 ============
if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--processes', type=int, default=1)
    parser.add_argument('--concurrency', type=int, default=30)
    args = parser.parse_args()
    
    print("=" * 70)
    print(f"🌍 全球 200 万爬虫 | 排除中国 | URL 去重")
    print(f"   {args.processes} 进程 × {args.concurrency} 并发 = {args.processes * args.concurrency} 总并发")
    print(f"   即抓即存 | 不重复爬已爬 URL")
    print("=" * 70)
    
    # 加载 — 不跳城市 (只跳 URL + 排除中国)
    pending = load_queue(skip_cities=False)
    
    if args.processes == 1:
        # 单进程模式 — 直接跑全量 (不分片)
        print(f"\n🚀 单进程全速跑 {len(pending):,} URL...")
        _done_set = set()
        # 预加载已爬 URL 到内存
        if os.path.exists(DONE_FILE):
            try:
                with open(DONE_FILE, 'r', encoding='utf-8') as f:
                    _done_set = set(json.load(f))
            except: pass
        asyncio.run(run_slice(pending, 0, 1, args.concurrency))
    else:
        # 多进程模式 — multiprocessing
        print(f"\n🚀 启动 {args.processes} 个进程并行...")
        procs = []
        for i in range(args.processes):
            p = Process(target=worker, args=(i, args.processes, args.concurrency))
            p.start()
            procs.append(p)
            print(f"  ✅ 进程 {i} 启动")
            time.sleep(2)  # 错开启动
        
        try:
            for p in procs:
                p.join()
        except KeyboardInterrupt:
            print(f"\n⚠️  停止所有进程...")
            for p in procs:
                p.terminate()
            time.sleep(3)
            for p in procs:
                if p.is_alive():
                    p.kill()
    
    # 汇总结果
    print(f"\n{'='*70}")
    print(f"📊 汇总:")
    total_added = 0
    for f in os.listdir(BASE):
        if f.startswith('_result_slice') and f.endswith('.json'):
            with open(os.path.join(BASE, f), 'r') as fh:
                s = json.load(fh)
                total_added += s['added']
                print(f"  slice{s['slice']}: +{s['added']:,} | err={s['err']} | {s['time']:.0f}s")
    
    # CSV 统计
    total_csv = 0
    for dname in os.listdir(BASE):
        dpath = os.path.join(BASE, dname)
        if not os.path.isdir(dpath): continue
        for cf in os.listdir(dpath):
            if cf.endswith('_energy.csv'):
                try:
                    with open(os.path.join(dpath, cf), 'r', encoding='utf-8-sig') as f:
                        total_csv += sum(1 for _ in f) - 1
                except: pass
    
    print(f"\n📊 CSV 企业总数: {total_csv:,}")
    print(f"   本轮新增:     +{total_added:,}")
    print(f"   目标:         2,000,000")
    if total_csv >= 2_000_000:
        print(f"   🎉 达标!")
    else:
        print(f"   📈 还差:      {2_000_000 - total_csv:,}")
