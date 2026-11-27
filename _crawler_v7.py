"""正式爬虫 - 简化稳定版"""
import os, sys, json, re, time, asyncio, csv, random
from datetime import datetime
from collections import Counter
from playwright.async_api import async_playwright

BASE = r"."
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')

# ============ 配置 ============
CONCURRENCY = 15
EXCLUDE = {'China', 'China_Import'}

# ============ 加载队列 ============
print("📦 加载队列...")
with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
    queue = json.load(f)
pending = [q for q in queue if q.get('status') != 'done' and q.get('country','') not in EXCLUDE]
print(f"   排除中国后: {len(pending):,} URL")

# 国家分布
cc = Counter(q['country'] for q in pending)
print(f"   国家数: {len(cc)}")

# ============ JS ============
EXTRACT = """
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

# ============ 即抓即存 ============
_seen = {}
_saved_count = {}  # 每个 country 保存了多少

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
                'query': query, 'source': 'global_scraper_v7',
                'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            })
            added += 1
    
    if rows:
        with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=['country','city','company','phone','category','address','query','source','first_seen'])
            if os.path.getsize(csv_path) == 0:
                w.writeheader()
            w.writerows(rows)
    
    if added > 0:
        _saved_count[country] = _saved_count.get(country, 0) + added
    return added

# ============ 主运行 ============
async def run_all():
    sem = asyncio.Semaphore(CONCURRENCY)
    total_added = 0
    total_done = 0
    total_err = 0
    start = time.time()
    
    UA_POOL = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
    ]
    
    print(f"\n🚀 启动爬虫 v7 | 并发 {CONCURRENCY} | 排除中国")
    print(f"   全速即抓即存 | 进度每 100 URL 汇报一次\n")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=['--no-sandbox','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled',
                  '--media-cache-size=209715200','--disk-cache-dir=' + os.path.join(BASE, '_chrome_cache')]
        )
        ctx = await browser.new_context(
            viewport={'width': 1024, 'height': 768},
            user_agent=random.choice(UA_POOL),
        )
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        
        BLOCK = 'png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3'
        await ctx.route(f'**/*.{{{BLOCK}}}', lambda r: r.abort())
        
        async def fetch(item):
            async with sem:
                page = None
                try:
                    page = await ctx.new_page(user_agent=random.choice(UA_POOL))
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=15000)
                    await page.wait_for_timeout(1200 + random.randint(0, 800))
                    
                    # 直接提取 (不做 captcha 检测 — 让 EXTRACT 空数组自然处理)
                    biz = await page.evaluate(EXTRACT)
                    added = save_one(item['country'], item['city'], item['query'], biz)
                    return 1, added, False
                except Exception as e:
                    return 1, 0, True
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        # 分批处理, 每批 5000 URL, 批间休息 5s
        BATCH = 5000
        for bi in range(0, len(pending), BATCH):
            batch = pending[bi:bi+BATCH]
            batch_start = time.time()
            
            tasks = [fetch(item) for item in batch]
            batch_added = 0
            batch_done = 0
            batch_err = 0
            
            for coro in asyncio.as_completed(tasks):
                done_n, added_n, err_n = await coro
                batch_done += done_n
                total_done += done_n
                batch_added += added_n
                total_added += added_n
                batch_err += err_n
                total_err += err_n
                
                if total_done % 100 == 0 or total_done == len(pending):
                    elapsed = time.time() - start
                    rate = total_done / max(elapsed, 1)
                    eta = (len(pending) - total_done) / max(rate, 0.1) / 60
                    bar = '█' * (total_done * 30 // len(pending))
                    print(f"\r  [{bar}] {total_done:,}/{len(pending):,} | +{total_added:,} | {rate:.1f}/s | eta={eta:.0f}m", end='', flush=True)
            
            batch_dt = time.time() - batch_start
            print(f"\n  📦 批次 {bi//BATCH+1}: +{batch_added} | {batch_done} done | {batch_err} err | {batch_dt:.0f}s", flush=True)
            
            if bi + BATCH < len(pending):
                await asyncio.sleep(5)
        
        await ctx.close()
        await browser.close()
    
    elapsed = time.time() - start
    print(f"\n{'='*70}")
    print(f"✅ 爬虫完成!")
    print(f"   总 URL: {total_done:,}")
    print(f"   新增企业: +{total_added:,}")
    print(f"   错误: {total_err}")
    print(f"   耗时: {elapsed:.0f}s ({elapsed/3600:.1f}h)")
    print(f"   速度: {total_done/max(elapsed,1):.1f} URL/s")
    print(f"   每 URL 平均: {total_added/max(total_done,1):.1f} 企业")
    print(f"{'='*70}")
    
    # 最终 CSV 统计
    total_csv = 0
    country_cnt = {}
    for dname in os.listdir(BASE):
        dpath = os.path.join(BASE, dname)
        if not os.path.isdir(dpath): continue
        for cf in os.listdir(dpath):
            if cf.endswith('_energy.csv'):
                try:
                    with open(os.path.join(dpath, cf), 'r', encoding='utf-8-sig') as f:
                        cnt = sum(1 for _ in f) - 1
                        total_csv += cnt
                        country_cnt[dname] = cnt
                except: pass
    
    print(f"\n📊 CSV 统计:")
    print(f"   总企业: {total_csv:,}")
    print(f"   目标: 2,000,000")
    print(f"   差距: {2_000_000 - total_csv:,}")
    
    if _saved_count:
        top = sorted(_saved_count.items(), key=lambda x: -x[1])[:10]
        print(f"\n🔥 本轮 TOP 10 国家:")
        for c, n in top:
            print(f"   {c:25s}: +{n:,}")

asyncio.run(run_all())
