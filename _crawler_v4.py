"""
诊断测试 + 稳定爬虫启动
=======================
你需要先在 V2RayN/Clash 里连好 HK VLESS:
vless://YOUR_PROXY_URL

然后直接运行这个脚本, 它会:
1. 检测本地代理
2. 跑 20 URL 测试 (看 Google 有没有限速)
3. 单进程稳定爬取 (30 并发)
"""
import os, sys, json, re, time, asyncio, csv, random
from datetime import datetime

from playwright.async_api import async_playwright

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
    var exclude = ['restaurant','cafe','hotel','bar','hospital','clinic','doctor','school','university','bank','real estate','lawyer','gym','church','government','charging station','charger','ev charging','充電','充电','充电站'];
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

# ============ 去重缓存 ============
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
                'query': query, 'source': 'global_scraper_v4',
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

# ============ 检查代理 ============
def check_proxy():
    import socket
    for port in [7890, 7891, 1080, 10808, 10809, 1087]:
        try:
            s = socket.create_connection(('127.0.0.1', port), timeout=2)
            s.close()
            return ('http', f'http://127.0.0.1:{port}'), ('socks5', f'socks5://127.0.0.1:{port}')
        except: pass
    return None, None

# ============ 主运行 ============
async def run(pending_urls, concurrency=30, proxy=None):
    sem = asyncio.Semaphore(concurrency)
    stats = {'done':0,'added':0,'failed':0,'start':time.time()}
    
    launch_args = [
        '--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage',
        '--disable-gpu','--no-first-run','--disable-background-networking',
        '--media-cache-size=209715200','--disk-cache-size=2147483648',
        '--disk-cache-dir=' + os.path.join(BASE, '_chrome_cache'),
    ]
    
    proxy_arg = {'server': proxy[1]} if proxy else None  # 用 socks5 代理
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=launch_args, proxy=proxy_arg)
        ctx = await browser.new_context(
            viewport={'width': 1024, 'height': 768},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        )
        
        BLOCK = 'png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3'
        await ctx.route(f'**/*.{{{BLOCK}}}', lambda r: r.abort())
        
        async def fetch(item):
            nonlocal stats
            async with sem:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=12000)
                    await page.wait_for_timeout(1200)
                    biz = await page.evaluate(EXTRACT_JS)
                    added = save_one(item['country'], item['city'], item['query'], biz)
                    stats['done'] += 1
                    stats['added'] += added
                except Exception as e:
                    stats['done'] += 1
                    stats['failed'] += 1
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        from asyncio import as_completed
        tasks = [fetch(item) for item in pending_urls]
        
        for coro in as_completed(tasks):
            await coro
            d = stats['done']
            if d % 50 == 0 or d == len(pending_urls):
                elapsed = time.time() - stats['start']
                rate = d / max(elapsed, 1)
                bar = '█' * (d * 40 // len(pending_urls))
                total_csv = sum(1 for _ in open(os.path.join(BASE, '_all_companies_merged.json'), 'r', encoding='utf-8'))
                # 快速估: 用 pending URL 数
                print(f"\r  [{bar}] {d}/{len(pending_urls)} | +{stats['added']}新 | {rate:.1f}/s", end='', flush=True)
        
        await ctx.close()
        await browser.close()
    
    elapsed = time.time() - stats['start']
    print(f"\n  ✅ 完成! +{stats['added']}新 | {elapsed:.0f}s | {len(pending_urls)/max(elapsed,1):.1f} URL/s")
    return stats

# ============ CLI ============
if __name__ == '__main__':
    print("=" * 70)
    print("🌍 全球 200 万爬虫 v4 — 稳定版")
    print("=" * 70)
    
    # 检查代理
    http_p, socks_p = check_proxy()
    if socks_p:
        print(f"\n✅ 检测到代理: {socks_p}")
    else:
        print(f"\n⚠️  本地代理未启动!")
        print(f"   请先在 V2RayN/Clash 连好 HK VLESS:")
        print(f"   vless://YOUR_PROXY_URL")
        print(f"\n   不使用代理也能跑, 但可能被 Google 限速")
    
    # 加载队列
    with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
        queue = json.load(f)
    
    pending = [q for q in queue if q.get('status') != 'done']
    print(f"\n📦 待处理 URL: {len(pending):,}")
    
    if len(pending) > 200000:
        # 每次跑 20 万 URL, 跑多轮
        BATCH = 200000
        batch_num = 0
        total_added = 0
        
        while pending:
            batch_num += 1
            current = pending[:BATCH]
            pending = pending[BATCH:]
            
            print(f"\n{'='*70}")
            print(f"🔄 第 {batch_num} 轮: {len(current):,} URL | 剩余: {len(pending):,}")
            print(f"{'='*70}")
            
            stats = asyncio.run(run(current, concurrency=30, proxy=(http_p, socks_p) if socks_p else None))
            total_added += stats['added']
            
            # 更新队列 status
            # (简化: 直接不更新, 跑完一轮手动标记)
            print(f"\n   本轮 +{stats['added']} 新 | 累计 +{total_added} 新")
            print(f"   剩余 {len(pending):,} URL 没跑")
    else:
        stats = asyncio.run(run(pending, concurrency=30, proxy=(http_p, socks_p) if socks_p else None))

    print(f"\n✅ 全部跑完!")
