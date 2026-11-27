"""
全球 200 万爬虫 - 即抓即存版
- 每个国家单独 CSV 文件
- 抓取一条 URL 立即保存
- 不节流, 全速跑
- 支持多进程并行 (通过 --slice 参数)
"""
import os, sys, csv, json, re, time, asyncio, argparse
from datetime import datetime
from pathlib import Path
from collections import Counter

try:
    from playwright.async_api import async_playwright
except ImportError:
    print("❌ pip install playwright && playwright install chromium")
    sys.exit(1)

BASE = r"."
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')

# ============ 提取 JS ============
EXTRACT_JS = """
() => {
    var feed = document.querySelector('[role="feed"]');
    if (!feed) return [];
    var seen = new Set();
    var results = [];
    var items = feed.querySelectorAll('a[href*="/place/"]');
    for (var i = 0; i < items.length && results.length < 40; i++) {
        var a = items[i];
        var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
        if (!name || seen.has(name.substring(0,30).toLowerCase())) continue;
        var card = a.closest('article') || a.parentElement || a;
        var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim();
        var lower = (name + ' ' + text).toLowerCase();
        // 快速排除
        var exclude = ['restaurant','cafe','hotel','bar','pub','club','hospital','clinic','doctor','dentist',
                      'pharmacy','school','university','college','bank','insurance','real estate','lawyer',
                      'accounting','supermarket','grocery','clothing','fashion','beauty','spa','salon',
                      'pet shop','veterinary','gym','fitness','yoga','stadium','church','temple','mosque',
                      'government','embassy','police','charging station','charger station','ev charging',
                      'ladestation','şarj istasyonu','محطة شحن','充电','充电站'];
        var ex = false;
        for (var x of exclude) if (lower.indexOf(x)>=0) { ex=true; break; }
        if (ex) continue;
        seen.add(name.substring(0,30).toLowerCase());
        
        var addr = '';
        var lines = (card.innerText || '').split('\\n').filter(function(l){return l.trim();});
        for (var li=0; li<lines.length; li++) {
            var ll = lines[li];
            if ((/[\\d].*[a-zA-Z]|[a-zA-Z].*[\\d]/.test(ll) && ll.length>8) || ll.indexOf('·')>=0) { addr = ll.trim(); break; }
        }
        
        results.push({
            name: name.replace(/\\s*[\\(（].*$/,'').trim().substring(0,150),
            phone: '',
            address: addr.substring(0,200),
            text: text.substring(0,300),
        });
    }
    return results;
}
"""

# ============ 即抓即存 ============
# 内存缓存去重 (每个国家一个 set)
_seen_cache = {}  # country -> set of (company.lower(), address_prefix)

def save_results(country, city, query, businesses):
    """即抓即存 — 立刻写 CSV"""
    if not businesses:
        return 0
    
    safe_cc = re.sub(r'[\\W]', '_', country)
    country_dir = os.path.join(BASE, safe_cc)
    os.makedirs(country_dir, exist_ok=True)
    csv_path = os.path.join(country_dir, f'{safe_cc}_energy.csv')
    
    FIELDS = ['country','city','company','phone','category','address','query','source','first_seen']
    
    # 首次加载去重缓存
    if country not in _seen_cache:
        seen = set()
        if os.path.exists(csv_path):
            try:
                with open(csv_path, 'r', encoding='utf-8-sig', errors='replace') as f:
                    for row in csv.DictReader(f):
                        key = (row.get('company','').lower(), (row.get('address','') or '')[:30].lower())
                        seen.add(key)
            except:
                pass
        _seen_cache[country] = seen
    
    added = 0
    new_rows = []
    for biz in businesses:
        key = (biz['name'].lower(), biz.get('address','')[:30].lower())
        if key not in _seen_cache[country] and biz['name']:
            _seen_cache[country].add(key)
            row = {
                'country': country, 'city': city,
                'company': biz['name'],
                'phone': '', 'category': '',
                'address': biz.get('address', ''),
                'query': query,
                'source': 'global_scraper_v3',
                'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            }
            new_rows.append(row)
            added += 1
    
    if new_rows:
        # 追加写入
        with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            # 如果文件是空的, 写 header
            if os.path.getsize(csv_path) == 0:
                w.writeheader()
            w.writerows(new_rows)
    
    return added

# ============ Worker ============
async def process_url(ctx, queue_item, sem, stats):
    url = queue_item['url']
    country = queue_item['country']
    city = queue_item['city']
    query = queue_item['query']
    
    async with sem:
        page = None
        try:
            page = await ctx.new_page()
            await page.goto(url, wait_until='domcontentloaded', timeout=12000)
            await page.wait_for_timeout(1200)  # 等结果加载
            
            # 快速滚一次 (够了)
            try:
                await page.evaluate("var f=document.querySelector('[role=\"feed\"]'); if(f)f.scrollTop=f.scrollHeight;")
                await page.wait_for_timeout(100)
            except: pass
            
            biz = await page.evaluate(EXTRACT_JS)
            added = save_results(country, city, query, biz)
            
            stats['done'] += 1
            stats['added'] += added
            
        except:
            stats['done'] += 1
            stats['failed'] += 1
        finally:
            if page:
                try: await page.close()
                except: pass

# ============ 运行 ============
async def run_slice(slice_items, slice_id, total_slices, concurrency):
    sem = asyncio.Semaphore(concurrency)
    stats = {'done': 0, 'added': 0, 'failed': 0, 'start': time.time()}
    
    LAUNCH = [
        '--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage',
        '--disable-gpu','--disable-extensions','--no-first-run','--no-default-browser-check',
        '--disable-background-networking','--disable-sync','--metrics-recording-only',
        '--disable-font-subpixel-positioning','--disable-3d-apis','--no-pings',
        '--media-cache-size=209715200','--disk-cache-size=2147483648',
        '--disk-cache-dir=' + os.path.join(BASE, '_chrome_cache'),
    ]
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=LAUNCH)
        ctx = await browser.new_context(
            viewport={'width': 1024, 'height': 768},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        )
        
        # 屏蔽非必要资源
        BLOCK_MEDIA = 'png,jpg,jpeg,gif,webp,svg,ico,bmp,tiff,avif,woff,woff2,ttf,eot,mp4,webm,ogg,mp3'
        await ctx.route(f'**/*.{{{BLOCK_MEDIA}}}', lambda r: r.abort())
        
        # 用 gather 一次性并发所有 (但受 semaphore 限制)
        tasks = [process_url(ctx, item, sem, stats) for item in slice_items]
        
        # 用 as_completed 做进度输出
        from asyncio import as_completed
        done_count = 0
        for coro in as_completed(tasks):
            await coro
            done_count += 1
            
            if done_count % 20 == 0 or done_count == len(slice_items):
                elapsed = time.time() - stats['start']
                rate = done_count / max(elapsed, 1)
                bar = '█' * (done_count * 40 // len(slice_items))
                print(f"\r  [{bar}] {done_count}/{len(slice_items)} | +{stats['added']}新 | {rate:.1f}/s | slice{slice_id}", end='', flush=True)
        
        await ctx.close()
        await browser.close()
    
    elapsed = time.time() - stats['start']
    print(f"\n  ✅ slice{slice_id} 完成! +{stats['added']}新 | {elapsed:.0f}s | {len(slice_items)/max(elapsed,1):.1f} URL/s")
    return stats

# ============ CLI ============
if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--slice', type=int, default=0, help='当前进程的 slice index')
    parser.add_argument('--total-slices', type=int, default=1, help='总 slice 数 (多进程时设为 4 或 6)')
    parser.add_argument('--concurrency', type=int, default=50, help='并发数 (每个进程)')
    parser.add_argument('--max-urls', type=int, default=0, help='最多处理多少 URL (0=全部)')
    args = parser.parse_args()
    
    print("=" * 70)
    print(f"🌍 全球 200 万爬虫 v3 — 即抓即存")
    print(f"   slice {args.slice}/{args.total_slices} | 并发 {args.concurrency}/进程")
    print(f"   不节流 | 全速 | 每个国家单独 CSV")
    print("=" * 70)
    
    # 加载队列
    with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
        queue = json.load(f)
    
    pending = [q for q in queue if q.get('status') != 'done']
    print(f"\n📦 待处理: {len(pending):,} URL")
    
    # 分片
    slice_size = len(pending) // args.total_slices + 1
    start = args.slice * slice_size
    end = min(start + slice_size, len(pending))
    my_slice = pending[start:end]
    
    if args.max_urls > 0:
        my_slice = my_slice[:args.max_urls]
    
    print(f"   我的 slice: [{start}:{end}] = {len(my_slice):,} URL")
    
    if not my_slice:
        print("❌ 这个 slice 没有待处理的 URL")
        sys.exit(0)
    
    # 跑
    asyncio.run(run_slice(my_slice, args.slice, args.total_slices, args.concurrency))
