"""
全球 200 万爬虫 v6 — 多进程并行版
================================
特点:
  ✅ 排除中国 (China / China_Import)
  ✅ 多进程分片并行 (--slice N --total 4)
  ✅ 防 ban: 15并发 + 验证页检测 + 随机延迟 + UA轮换
  ✅ 即抓即存: 每条 URL 跑完立刻写国家 CSV
  ✅ 软路由直连: 不传代理给 Playwright
"""
import os, sys, json, re, time, asyncio, csv, random, argparse
from datetime import datetime
from playwright.async_api import async_playwright

BASE = r"."
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')

# ============ 网络检测 ============
print("🌐 网络检测...")
import urllib.request
try:
    req = urllib.request.Request("https://www.google.com/maps", headers={'User-Agent': 'Mozilla/5.0'})
    resp = urllib.request.urlopen(req, timeout=10)
    print(f"   ✅ Google Maps 可达 (HTTP {resp.status})")
except Exception as e:
    print(f"   ⚠️  Google Maps: {str(e)[:60]}")

# ============ 提取 JS ============
EXTRACT_JS = """
() => {
    var feed = document.querySelector('[role="feed"]');
    if (!feed) return [];
    var seen = new Set();
    var results = [];
    var items = feed.querySelectorAll('a[href*="/place/"]');
    var exclude = ['restaurant','cafe','hotel','bar','hospital','clinic','doctor','school','university','bank','real estate','lawyer','gym','church','government','charging station','charger','ev charging','充電','充电','充电站','pet','beauty','spa','salon'];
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

CAPTCHA_JS = """
() => {
    var b = document.body.innerText.toLowerCase();
    var t = document.title.toLowerCase();
    var flags = ['unusual traffic','recaptcha','captcha','automated request','access denied','suspicious activity'];
    for (var f of flags) if (b.indexOf(f)>=0 || t.indexOf(f)>=0) return true;
    return false;
}
"""

# ============ 即抓即存 ============
_seen = {}

def save_one(country, city, query, businesses):
    if not businesses:
        return 0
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
                'query': query, 'source': 'global_scraper_v6',
                'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            })
            added += 1
    
    if rows:
        with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=['country','city','company','phone','category','address','query','source','first_seen'])
            if os.path.getsize(csv_path) == 0:
                w.writeheader()
            w.writerows(rows)
    return added

# ============ 主运行 ============
async def run_slice(slice_urls, slice_id, total_slices):
    CONCURRENCY = 15
    sem = asyncio.Semaphore(CONCURRENCY)
    stats = {'done':0,'added':0,'failed':0,'captcha':0,'start':time.time(),'zero_streak':0}
    
    LAUNCH = [
        '--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage',
        '--disable-gpu','--no-first-run','--disable-background-networking',
        '--disable-blink-features=AutomationControlled',
        '--media-cache-size=209715200','--disk-cache-size=2147483648',
        '--disk-cache-dir=' + os.path.join(BASE, '_chrome_cache'),
    ]
    
    UA_POOL = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
    ]
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=LAUNCH)
        ctx = await browser.new_context(
            viewport={'width': 1024, 'height': 768},
            user_agent=random.choice(UA_POOL),
            locale='en-US',
        )
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        
        BLOCK = 'png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3'
        await ctx.route(f'**/*.{{{BLOCK}}}', lambda r: r.abort())
        
        async def fetch(item):
            nonlocal stats
            async with sem:
                page = None
                try:
                    page = await ctx.new_page(user_agent=random.choice(UA_POOL))
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=12000)
                    await page.wait_for_timeout(800 + random.randint(0, 1200))
                    
                    is_cap = await page.evaluate(CAPTCHA_JS)
                    if is_cap:
                        stats['captcha'] += 1
                        stats['zero_streak'] += 1
                        if stats['zero_streak'] >= 8:
                            print(f"\n⚠️  slice{slice_id}: 连续 {stats['zero_streak']} 验证页 → 暂停 45s")
                            await asyncio.sleep(45)
                            stats['zero_streak'] = 0
                        return
                    
                    biz = await page.evaluate(EXTRACT_JS)
                    added = save_one(item['country'], item['city'], item['query'], biz)
                    stats['done'] += 1
                    stats['added'] += added
                    
                    if added == 0:
                        stats['zero_streak'] += 1
                    else:
                        stats['zero_streak'] = 0
                        
                except:
                    stats['done'] += 1
                    stats['failed'] += 1
                    stats['zero_streak'] += 1
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        # 分批跑 + 实时进度
        from asyncio import as_completed
        BATCH = 5000
        for bi in range(0, len(slice_urls), BATCH):
            batch = slice_urls[bi:bi+BATCH]
            tasks = [fetch(item) for item in batch]
            
            for coro in as_completed(tasks):
                await coro
                d = stats['done']
                if d % 200 == 0 or d == len(slice_urls):
                    elapsed = time.time() - stats['start']
                    rate = d / max(elapsed, 1)
                    bar = '█' * (d * 30 // len(slice_urls))
                    print(f"\r  [slice{slice_id}] [{bar}] {d}/{len(slice_urls):,} | +{stats['added']} | {rate:.1f}/s | ban={stats['captcha']}", end='', flush=True)
            
            if bi + BATCH < len(slice_urls):
                await asyncio.sleep(2)
        
        await ctx.close()
        await browser.close()
    
    elapsed = time.time() - stats['start']
    print(f"\n  ✅ slice{slice_id} 完成! +{stats['added']}新 | {elapsed:.0f}s | {len(slice_urls)/max(elapsed,1):.1f} URL/s")
    return stats

# ============ CLI ============
if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--slice', type=int, default=0)
    parser.add_argument('--total', type=int, default=4)
    args = parser.parse_args()
    
    print("=" * 70)
    print(f"🌍 全球 200 万爬虫 v6 | 排除中国 | 并行分片")
    print(f"   slice {args.slice}/{args.total-1}")
    print("=" * 70)
    
    # 加载队列 + 排除中国
    with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
        queue = json.load(f)
    
    EXCLUDE = {'China', 'China_Import'}
    pending = [q for q in queue if q.get('status') != 'done' and q.get('country','') not in EXCLUDE]
    
    print(f"\n📦 原始待处理: {sum(1 for q in queue if q.get('status')!='done'):,} URL")
    print(f"   排除中国后:   {len(pending):,} URL")
    
    # 分片
    slice_size = len(pending) // args.total + 1
    start = args.slice * slice_size
    end = min(start + slice_size, len(pending))
    my_slice = pending[start:end]
    
    print(f"   我的分片: [{start}:{end}] = {len(my_slice):,} URL")
    
    if not my_slice:
        print("❌ 这个分片没东西")
        sys.exit(0)
    
    stats = asyncio.run(run_slice(my_slice, args.slice, args.total))
    
    print(f"\n📊 slice{args.slice}: +{stats['added']} | fail={stats['failed']} | captcha={stats['captcha']}")
