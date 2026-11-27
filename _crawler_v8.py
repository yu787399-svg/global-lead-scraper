"""最简爬虫 - 无分批, 小并发, 打印异常"""
import os, sys, json, re, time, asyncio, csv, random, traceback
from datetime import datetime
from playwright.async_api import async_playwright

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')

with open(QUEUE, 'r', encoding='utf-8') as f:
    q = json.load(f)
pending = [x for x in q if x.get('status')!='done' and x.get('country','') not in {'China','China_Import'}]

# 先只跑前 100 URL 验证
TEST = 100
test_urls = pending[:TEST]
print(f"🧪 先跑 {TEST} URL 验证...")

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
            rows.append({'country':country,'city':city,'company':biz['name'],'phone':'','category':'','address':biz.get('address',''),'query':query,'source':'v8','first_seen':datetime.now().strftime('%Y-%m-%d %H:%M:%S')})
            added += 1
    if rows:
        with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=['country','city','company','phone','category','address','query','source','first_seen'])
            if os.path.getsize(csv_path) == 0: w.writeheader()
            w.writerows(rows)
    return added

async def main():
    sem = asyncio.Semaphore(15)
    total_added = 0
    total_err = 0
    start = time.time()
    err_samples = []
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768}, user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36')
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        
        BLOCK = 'png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3'
        await ctx.route(f'**/*.{{{BLOCK}}}', lambda r: r.abort())
        
        async def fetch(item):
            nonlocal total_added, total_err
            async with sem:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=15000)
                    await page.wait_for_timeout(1200 + random.randint(0, 800))
                    biz = await page.evaluate(EXTRACT)
                    added = save_one(item['country'], item['city'], item['query'], biz)
                    total_added += added
                except Exception as e:
                    total_err += 1
                    if len(err_samples) < 3:
                        err_samples.append(f"ERR: {str(e)[:120]}\n{traceback.format_exc()[:400]}")
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        # 小批次: 50 URL 一批
        for bi in range(0, len(test_urls), 50):
            batch = test_urls[bi:bi+50]
            tasks = [fetch(item) for item in batch]
            await asyncio.gather(*tasks)
            
            elapsed = time.time() - start
            done = bi + len(batch)
            rate = done / max(elapsed, 1)
            print(f"  ✅ {done}/{TEST} | +{total_added} | {rate:.1f}/s | err={total_err}", flush=True)
        
        await ctx.close()
        await browser.close()
    
    elapsed = time.time() - start
    print(f"\n{'='*60}")
    print(f"结果: +{total_added} 企业 | err={total_err} | {elapsed:.0f}s | {TEST/max(elapsed,1):.1f} URL/s")
    
    if err_samples:
        print(f"\n❌ 错误样本 (前 3 个):")
        for s in err_samples:
            print(f"  {s[:200]}")

asyncio.run(main())
