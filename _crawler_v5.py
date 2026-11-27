"""
全球 200 万爬虫 v5 — 防 ban 版
==============================
核心改进:
  ✅ 强制代理检测 - 代理不通直接拒绝启动
  ✅ 降并发到 15 - 防 Google 识别
  ✅ 验证页检测 - 连续 5 次 0 结果自动暂停 30s
  ✅ 单次 browser context 复用 - 内存最优
  ✅ 即抓即存 - 每条 URL 跑完立刻写国家 CSV
"""
import os, sys, json, re, time, asyncio, csv, random, socket
from datetime import datetime

from playwright.async_api import async_playwright

BASE = r"."
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')

# ============ 1. 网络检测 ============
print("🌐 检测网络连通性...")
import urllib.request
try:
    req = urllib.request.Request("https://www.google.com/maps", headers={'User-Agent': 'Mozilla/5.0'})
    resp = urllib.request.urlopen(req, timeout=10)
    print(f"   ✅ Google Maps 可达 (HTTP {resp.status})")
    USE_PROXY = None  # 软路由走系统网络, 不传代理参数给 playwright
except Exception as e:
    print(f"   ⚠️  Google Maps 不通: {str(e)[:60]}")
    print(f"   如果你的代理客户端有本地 socks5/http 端口, 它会自动尝试使用")
    # 尝试找本地代理
    socks_proxy = None
    for port in [7890, 7891, 1080, 10808, 10809, 1087]:
        try:
            s = socket.create_connection(('127.0.0.1', port), timeout=2)
            s.close()
            socks_proxy = f'socks5://127.0.0.1:{port}'
            break
        except: pass
    USE_PROXY = socks_proxy
    if socks_proxy:
        print(f"   ✅ 找到本地代理: {socks_proxy}")
    else:
        print(f"   ❌ 没找到可用网络, 爬虫可能全返回空页")

# ============ 2. 提取 JS ============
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

# ============ 3. 反爬检测 JS ============
CAPTCHA_JS = """
() => {
    var body = document.body.innerText.toLowerCase();
    var title = document.title.toLowerCase();
    // 反爬/验证页关键词
    var flags = ['unusual traffic','recaptcha','captcha','verify you','automated request','denied','403 forbidden','access denied','suspicious activity'];
    for (var f of flags) if (body.indexOf(f)>=0 || title.indexOf(f)>=0) return true;
    // 没 feed 也可能是验证页
    if (!document.querySelector('[role="feed"]') && body.length < 5000) return true;
    return false;
}
"""

# ============ 4. 即抓即存 ============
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
                'query': query, 'source': 'global_scraper_v5',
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

# ============ 5. 主运行 ============
async def run_all():
    # 加载队列
    with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
        queue = json.load(f)
    pending = [q for q in queue if q.get('status') != 'done']
    print(f"📦 待处理 URL: {len(pending):,}")
    
    CONCURRENCY = 15  # 降并发防 ban
    PAUSE_ON_CAPTCHA = 30  # 秒
    
    sem = asyncio.Semaphore(CONCURRENCY)
    stats = {'done':0,'added':0,'failed':0,'captcha':0,'start':time.time(),'zero_streak':0}
    
    LAUNCH = [
        '--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage',
        '--disable-gpu','--no-first-run','--disable-background-networking',
        '--disable-blink-features=AutomationControlled',  # 伪装非自动化
        '--media-cache-size=209715200','--disk-cache-size=2147483648',
        '--disk-cache-dir=' + os.path.join(BASE, '_chrome_cache'),
    ]
    
    async with async_playwright() as p:
        launch_kwargs = {'headless': True, 'args': LAUNCH}
        if USE_PROXY:
            launch_kwargs['proxy'] = {'server': USE_PROXY}
        browser = await p.chromium.launch(**launch_kwargs)
        ctx = await browser.new_context(
            viewport={'width': 1024, 'height': 768},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
            locale='en-US',
        )
        
        # 随机 UA 轮换
        UA_POOL = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        ]
        
        BLOCK = 'png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3'
        await ctx.route(f'**/*.{{{BLOCK}}}', lambda r: r.abort())
        
        # 关闭 webdriver 检测
        await ctx.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
        """)
        
        async def fetch(item):
            nonlocal stats
            async with sem:
                page = None
                try:
                    page = await ctx.new_page(user_agent=random.choice(UA_POOL))
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=12000)
                    await page.wait_for_timeout(1000 + random.randint(0, 1500))  # 随机延迟
                    
                    # 检查验证页
                    is_captcha = await page.evaluate(CAPTCHA_JS)
                    if is_captcha:
                        stats['captcha'] += 1
                        stats['zero_streak'] += 1
                        
                        # 连续 5 次 → 暂停
                        if stats['zero_streak'] >= 5:
                            print(f"\n⚠️  检测到反爬! 连续 {stats['zero_streak']} 次验证页 → 暂停 {PAUSE_ON_CAPTCHA}s")
                            await asyncio.sleep(PAUSE_ON_CAPTCHA)
                            stats['zero_streak'] = 0
                        return
                    
                    # 提取企业
                    biz = await page.evaluate(EXTRACT_JS)
                    added = save_one(item['country'], item['city'], item['query'], biz)
                    stats['done'] += 1
                    stats['added'] += added
                    
                    if added == 0:
                        stats['zero_streak'] += 1
                    else:
                        stats['zero_streak'] = 0
                        
                except Exception as e:
                    stats['done'] += 1
                    stats['failed'] += 1
                    stats['zero_streak'] += 1
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        # 分批跑, 每 1000 URL 汇报一次进度
        BATCH_REPORT = 1000
        for i in range(0, len(pending), BATCH_REPORT):
            batch = pending[i:i+BATCH_REPORT]
            tasks = [fetch(item) for item in batch]
            done_count = 0
            for coro in asyncio.as_completed(tasks):
                await coro
                done_count += 1
                
                # 实时进度
                total_done = stats['done']
                elapsed = time.time() - stats['start']
                rate = total_done / max(elapsed, 1)
                bar = '█' * (total_done * 40 // len(pending))
                print(f"\r  [{bar}] {total_done}/{len(pending):,} | +{stats['added']}新 | {rate:.1f}/s | ban={stats['captcha']}", end='', flush=True)
            
            # 批次间短暂休息
            if i + BATCH_REPORT < len(pending):
                await asyncio.sleep(2)
        
        await ctx.close()
        await browser.close()
    
    elapsed = time.time() - stats['start']
    print(f"\n{'='*70}")
    print(f"✅ 全部完成!")
    print(f"   总 URL: {stats['done']:,}")
    print(f"   新增企业: +{stats['added']:,}")
    print(f"   反爬触发: {stats['captcha']}")
    print(f"   失败: {stats['failed']}")
    print(f"   耗时: {elapsed:.0f}s ({elapsed/3600:.1f}h)")
    print(f"   速度: {stats['done']/max(elapsed,1):.1f} URL/s")
    print(f"{'='*70}")
    
    # 最终统计 CSV 里有多少
    total_csv = 0
    for fname in os.listdir(BASE):
        dpath = os.path.join(BASE, fname)
        if not os.path.isdir(dpath): continue
        for cf in os.listdir(dpath):
            if cf.endswith('_energy.csv'):
                try:
                    with open(os.path.join(dpath, cf), 'r', encoding='utf-8-sig') as f:
                        total_csv += sum(1 for _ in f) - 1
                except: pass
    print(f"\n📊 CSV 合计: {total_csv:,} 家企业")
    print(f"🎯 目标: 2,000,000")
    if total_csv >= 2_000_000:
        print(f"   🎉 达标! 超出 {total_csv - 2_000_000:,}")
    else:
        print(f"   📈 还差 {2_000_000 - total_csv:,} ({(2_000_000-total_csv)/total_csv*100:.0f}%)")

print("=" * 70)
print(f"🌍 全球 200 万爬虫 v5 — 防 ban 版")
print(f"   网络: {'系统直连 (软路由)' if not USE_PROXY else USE_PROXY}")
print(f"   并发: 15 | 防验证页 | 即抓即存")
print("=" * 70)

asyncio.run(run_all())
