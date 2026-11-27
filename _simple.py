"""
极简爬虫 — 已验证可涨 CSV
=========================
- 单进程 asyncio
- 直接读 queue → fetch → save_one append
- 即抓即存，零去重
- 100% 可跑
"""
import os, sys, json, csv, re, asyncio, random, time, argparse
from datetime import datetime
from playwright.async_api import async_playwright

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')
DONE = os.path.join(BASE, '_scraped_urls.json')
EXCLUDE = {'China', 'China_Import'}
FIELDS = ['country','city','company','phone','email','category','website','address','query','source','first_seen','place_url']

# ===== 提取 JS =====
EXTRACT = """(async () => {
    var feed = document.querySelector('[role="feed"]');
    if (!feed) return [];
    for (var i = 0; i < 1; i++) { feed.scrollTop = feed.scrollHeight; await new Promise(r => setTimeout(r, 300)); }
    var seen = new Set(); var results = [];
    var items = feed.querySelectorAll('a[href*="/place/"]');
    var exclude = ['restaurant','cafe','hotel','bar','hospital','clinic','doctor','school','university','bank','real estate','lawyer','gym','church','government','charging station','charger','ev charging','pet','beauty','spa','salon'];
    var phoneRe = /\\+?[\\d\\s\\-()]{7,20}/;
    for (var i = 0; i < items.length && results.length < 80; i++) {
        var a = items[i]; var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
        if (!name || seen.has(name.substring(0,30).toLowerCase())) continue;
        var card = a.closest('article') || a.parentElement || a;
        var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim();
        var lower = (name + ' ' + text).toLowerCase(); var ex = false;
        for (var x of exclude) if (lower.indexOf(x)>=0) { ex=true; break; }
        if (ex) continue; seen.add(name.substring(0,30).toLowerCase());
        var phone = ''; var pm = text.match(phoneRe); if (pm) phone = pm[0].replace(/\\s+/g,' ').trim().substring(0,30);
        var category = ''; var parts = text.split(' | ');
        for (var p of parts) { var t = p.trim();
            if (t && t.length < 40 && !phoneRe.test(t) && !/^\\d/.test(t) && t !== name) { category = t.substring(0,60); break; } }
        results.push({name: name.replace(/\\s*[\\(（].*$/,'').trim().substring(0,150), address: text.substring(0,200), phone: phone, category: category });
    }
    return results;
})()"""

# ===== save_one — 纯 append =====
def save_one(country, city, query, businesses):
    if not businesses: return 0
    safe = re.sub(r'[\\W]', '_', country)
    csv_path = os.path.join(BASE, safe, safe + '_energy.csv')
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    rows = []
    for biz in businesses:
        if not biz.get('name'): continue
        rows.append({
            'country': country, 'city': city, 'company': biz['name'],
            'phone': biz.get('phone', ''), 'email': '',
            'category': biz.get('category', ''), 'website': '',
            'address': biz.get('address', ''), 'query': query,
            'source': 'global_scraper',
            'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'place_url': ''
        })
    if rows:
        with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if os.path.getsize(csv_path) == 0: w.writeheader()
            w.writerows(rows)
    return len(rows)

# ===== 主函数 =====
async def run(concurrency=35):
    # 加载
    print("📥 加载 queue...")
    with open(QUEUE, 'r', encoding='utf-8') as f:
        queue = json.load(f)
    done_urls = set()
    if os.path.exists(DONE):
        with open(DONE, 'r', encoding='utf-8') as f:
            done_urls = set(json.load(f))
    
    pending = [q for q in queue if q.get('country','') not in EXCLUDE and q['url'] not in done_urls]
    print(f"✅ Queue: {len(queue):,} | Done: {len(done_urls):,} | Pending: {len(pending):,}")
    
    sem = asyncio.Semaphore(concurrency)
    total_saved = 0; total_err = 0; total_done = 0
    start = time.time()
    BATCH = 100
    done_set = set()
    
    LAUNCH = ['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled']
    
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
                    saved = save_one(item['country'], item['city'], item['query'], biz)
                    total_saved += saved
                    total_done += 1
                    done_set.add(item['url'])
                    await asyncio.sleep(random.uniform(0.1, 0.4))
                except Exception as e:
                    try:
                        if page: await page.close()
                        page = await ctx.new_page()
                        await page.goto(item['url'], wait_until='domcontentloaded', timeout=18000)
                        await page.wait_for_timeout(800)
                        biz = await page.evaluate(EXTRACT)
                        saved = save_one(item['country'], item['city'], item['query'], biz)
                        total_saved += saved
                        total_done += 1
                        done_set.add(item['url'])
                    except Exception as e2:
                        total_err += 1
                        total_done += 1
                        done_set.add(item['url'])
                    await asyncio.sleep(random.uniform(0.3, 0.8))
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        # 分批跑
        for bi in range(0, len(pending), BATCH):
            batch = pending[bi:bi+BATCH]
            tasks = [fetch(item) for item in batch]
            await asyncio.gather(*tasks)
            
            # 每 1000 URL flush done
            if bi % 1000 == 0 and bi > 0:
                with open(DONE, 'w', encoding='utf-8') as f:
                    json.dump(list(done_set), f)
            
            elapsed = time.time() - start
            rate = total_done / max(elapsed, 1)
            eta = (len(pending) - total_done) / max(rate, 0.1) / 60
            print(f"\r  [{total_done}/{len(pending):,}] +{total_saved:,} | {rate:.1f}/s | err={total_err} | eta={eta:.0f}m", end='', flush=True)
        
        # 最终 flush
        with open(DONE, 'w', encoding='utf-8') as f:
            json.dump(list(done_set), f)
        
        await ctx.close()
        await browser.close()
    
    elapsed = time.time() - start
    print(f"\n✅ 完成: +{total_saved:,} | err={total_err} | {elapsed:.0f}s")
    print(f"   速度: {len(pending)/max(elapsed,1):.1f} URL/s")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--concurrency', type=int, default=35)
    args = parser.parse_args()
    
    print("=" * 60)
    print(f"🌍 极简爬虫 | 并发 {args.concurrency}")
    print(f"   即抓即存 | 零去重 | 断点续传")
    print("=" * 60)
    
    asyncio.run(run(args.concurrency))
