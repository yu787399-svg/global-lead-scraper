"""
全球 200 万爬虫 — 最终多进程版
================================
- 排除中国
- 4 进程并行 × 15 并发 = 60 总并发
- 用 asyncio.gather (不是 as_completed, 那个有 bug)
- 小批次 50 URL, 批次间休息 3s
- 即抓即存到国家 CSV
- 防 ban: UA 轮换 + 随机延迟 + webdriver 隐藏
"""
import os, sys, json, re, time, asyncio, csv, random, argparse, traceback
from datetime import datetime
from playwright.async_api import async_playwright

BASE = r"."
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')

# ============ 提取 JS ============
EXTRACT = """
() => {
    var feed = document.querySelector('[role="feed"]');
    if (!feed) return [];
    var seen = new Set();
    var results = [];
    var items = feed.querySelectorAll('a[href*="/place/"]');
    var exclude = ['restaurant','cafe','hotel','bar','hospital','clinic','doctor','school','university','bank','real estate','lawyer','gym','church','government','charging station','charger','ev charging','pet','beauty','spa','salon'];
    for (var i = 0; i < items.length && results.length < 40; i++) {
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
        results.push({name: name.replace(/\\s*[\\(（].*$/,'').trim().substring(0,150), address: text.substring(0,200)});
    }
    return results;
}
"""

# ============ 即抓即存 ============
_seen = {}

def save_one(country, city, query, businesses):
    if not businesses: return 0
    safe = re.sub(r'[\\W]', '_', country)
    d = os.path.join(BASE, safe)
    os.makedirs(d, exist_ok=True)
    csv_path = os.path.join(d, safe + '_energy.csv')
    if country not in _seen:
        s = set()
        if os.path.exists(csv_path):
            try:
                with open(csv_path, 'r', encoding='utf-8-sig', errors='replace') as f:
                    for r in csv.DictReader(f):
                        s.add((r.get('company','').lower(), (r.get('address','') or '')[:30].lower()))
            except: pass
        _seen[country] = s
    added = 0
    rows = []
    for biz in businesses:
        key = (biz['name'].lower(), biz.get('address','')[:30].lower())
        if key not in _seen[country] and biz['name']:
            _seen[country].add(key)
            rows.append({
                'country': country, 'city': city, 'company': biz['name'],
                'phone': '', 'category': '', 'address': biz.get('address',''),
                'query': query, 'source': 'global_scraper_v9',
                'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            })
            added += 1
    if rows:
        with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=['country','city','company','phone','category','address','query','source','first_seen'])
            if os.path.getsize(csv_path) == 0: w.writeheader()
            w.writerows(rows)
    return added

# ============ 运行 ============
async def run_slice(slice_urls, slice_id, total_slices):
    CONCURRENCY = 15
    BATCH_SIZE = 10
    sem = asyncio.Semaphore(CONCURRENCY)
    total_added = 0
    total_err = 0
    done_count = 0
    start = time.time()
    
    UA_POOL = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
    ]
    
    print(f"  slice{slice_id}: {len(slice_urls):,} URL | 并发 {CONCURRENCY}")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=[
                '--no-sandbox','--disable-gpu','--no-first-run',
                '--disable-blink-features=AutomationControlled',
                '--media-cache-size=209715200',
                '--disk-cache-dir=' + os.path.join(BASE, '_chrome_cache'),
            ]
        )
        ctx = await browser.new_context(
            viewport={'width': 1024, 'height': 768},
            user_agent=random.choice(UA_POOL),
        )
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        
        BLOCK = 'png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3'
        await ctx.route(f'**/*.{{{BLOCK}}}', lambda r: r.abort())
        
        async def fetch(item):
            nonlocal total_added, total_err
            async with sem:
                page = None
                try:
                    page = await ctx.new_page(user_agent=random.choice(UA_POOL))
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=15000)
                    await page.wait_for_timeout(1000 + random.randint(0, 1500))
                    biz = await page.evaluate(EXTRACT)
                    added = save_one(item['country'], item['city'], item['query'], biz)
                    total_added += added
                except Exception as e:
                    total_err += 1
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        # 分批处理
        for bi in range(0, len(slice_urls), BATCH_SIZE):
            batch = slice_urls[bi:bi+BATCH_SIZE]
            tasks = [fetch(item) for item in batch]
            await asyncio.gather(*tasks)
            
            done_count += len(batch)
            elapsed = time.time() - start
            rate = done_count / max(elapsed, 1)
            bar = '█' * (done_count * 30 // len(slice_urls))
            eta = (len(slice_urls) - done_count) / max(rate, 0.1) / 60
            print(f"\r  [slice{slice_id}] [{bar}] {done_count:,}/{len(slice_urls):,} | +{total_added:,} | {rate:.1f}/s | err={total_err} | eta={eta:.0f}m", end='', flush=True)
        
        await ctx.close()
        await browser.close()
    
    elapsed = time.time() - start
    print(f"\n  ✅ slice{slice_id} 完成! +{total_added:,} | err={total_err} | {elapsed:.0f}s | {rate:.1f} URL/s")
    
    # 写到状态文件供主进程汇总
    state_file = os.path.join(BASE, f'_slice{slice_id}_done.json')
    with open(state_file, 'w') as f:
        json.dump({'slice': slice_id, 'added': total_added, 'err': total_err, 'time': elapsed}, f)
    
    return total_added, total_err

# ============ CLI ============
if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--slice', type=int, default=0)
    parser.add_argument('--total', type=int, default=4)
    args = parser.parse_args()
    
    print("=" * 70)
    print(f"🌍 全球 200 万爬虫 v9 | 排除中国 | 多进程并行")
    print(f"   slice {args.slice}/{args.total-1}")
    print("=" * 70)
    
    with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
        queue = json.load(f)
    
    EXCLUDE = {'China', 'China_Import'}
    pending = [q for q in queue if q.get('status') != 'done' and q.get('country','') not in EXCLUDE]
    
    # 分片
    slice_size = len(pending) // args.total + 1
    start = args.slice * slice_size
    end = min(start + slice_size, len(pending))
    my_slice = pending[start:end]
    
    print(f"\n📦 队列总数: {len(pending):,} URL (排除中国)")
    print(f"   我的分片: [{start}:{end}] = {len(my_slice):,} URL")
    
    if not my_slice:
        print("❌ 空分片, 退出")
        sys.exit(0)
    
    total_added, total_err = asyncio.run(run_slice(my_slice, args.slice, args.total))
    print(f"\n📊 slice{args.slice}: +{total_added:,} | err={total_err}")
