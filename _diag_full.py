"""最小诊断: 模拟 v6 流程的 5 个 URL"""
import asyncio, json, os, time, csv, re, random
from datetime import datetime
from playwright.async_api import async_playwright

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')

with open(QUEUE, 'r', encoding='utf-8') as f:
    q = json.load(f)
pending = [x for x in q if x.get('status')!='done' and x.get('country','') not in {'China','China_Import'}][:5]

print(f"测试 5 个 URL:")
for x in pending:
    print(f"  {x['country']} | {x['city']} | {x['query']}")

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

_seen = {}
def save_one(country, city, query, businesses):
    print(f"    save_one: {len(businesses)} 条输入", flush=True)
    if not businesses:
        print(f"    → 空, 返回 0", flush=True)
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
                'query': query, 'source': 'diag',
                'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            })
            added += 1
    
    if rows:
        with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=['country','city','company','phone','category','address','query','source','first_seen'])
            if os.path.getsize(csv_path) == 0:
                w.writeheader()
            w.writerows(rows)
    
    print(f"    → 保存 {added} 条新记录", flush=True)
    return added

async def main():
    sem = asyncio.Semaphore(3)
    stats = {'done':0,'added':0,'start':time.time()}
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768}, user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36')
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        
        BLOCK = 'png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3'
        await ctx.route(f'**/*.{{{BLOCK}}}', lambda r: r.abort())
        
        async def fetch(item):
            nonlocal stats
            async with sem:
                page = None
                print(f"\n  🚀 fetch start: {item['query'][:40]}", flush=True)
                try:
                    page = await ctx.new_page()
                    print(f"    page created", flush=True)
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=15000)
                    print(f"    goto done", flush=True)
                    await page.wait_for_timeout(1500)
                    print(f"    wait done", flush=True)
                    
                    biz = await page.evaluate(EXTRACT_JS)
                    print(f"    extract done: {len(biz)} results", flush=True)
                    
                    added = save_one(item['country'], item['city'], item['query'], biz)
                    stats['done'] += 1
                    stats['added'] += added
                    print(f"    ✅ done, +{added}", flush=True)
                except Exception as e:
                    print(f"    ❌ ERR: {str(e)[:100]}", flush=True)
                    stats['done'] += 1
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        from asyncio import as_completed
        tasks = [fetch(item) for item in pending]
        for coro in as_completed(tasks):
            await coro
        
        await ctx.close()
        await browser.close()
    
    print(f"\n{'='*60}")
    print(f"总结果: done={stats['done']}, +{stats['added']}, 耗时={time.time()-stats['start']:.1f}s")

asyncio.run(main())
