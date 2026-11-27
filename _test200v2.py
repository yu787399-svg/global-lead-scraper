"""v2 测试 — 200 URL 验证"""
import os, sys, json, csv, re, time, asyncio, random
from datetime import datetime
from playwright.async_api import async_playwright

BASE = r"."
with open(os.path.join(BASE, '_global_queue.json')) as f:
    q = json.load(f)
done = set()
if os.path.exists(os.path.join(BASE, '_scraped_urls.json')):
    with open(os.path.join(BASE, '_scraped_urls.json')) as f:
        done = set(json.load(f))
# 只测 200 个 Germany/Japan URL
pending = [x for x in q 
           if x.get('country') in {'Germany','Japan'} 
           and x['url'] not in done][:200]
print(f"测试: {len(pending)} URL ({pending[0]['country']}, {pending[100]['country']})")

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

def save_one(country, city, query, businesses):
    if not businesses: return 0
    safe = re.sub(r'[\\W]', '_', country)
    csv_path = os.path.join(BASE, safe, safe + '_energy.csv')
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    FIELDS = ['country','city','company','phone','email','category','website','address','query','source','first_seen','place_url']
    rows = []
    for biz in businesses:
        if not biz.get('name'): continue
        rows.append({'country':country,'city':city,'company':biz['name'],'phone':biz.get('phone',''),'email':'','category':biz.get('category',''),'website':'','address':biz.get('address',''),'query':query,'source':'test','first_seen':datetime.now().strftime('%Y-%m-%d %H:%M:%S'),'place_url':''})
    if rows:
        with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if os.path.getsize(csv_path) == 0: w.writeheader()
            w.writerows(rows)
    return len(rows)

async def main():
    sem = asyncio.Semaphore(20)
    total_saved = 0; total_err = 0; start = time.time()
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768})
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3}', lambda r: r.abort())
        async def fetch(item):
            nonlocal total_saved, total_err
            async with sem:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=18000)
                    await page.wait_for_timeout(500)
                    biz = await page.evaluate(EXTRACT)
                    total_saved += save_one(item['country'], item['city'], item['query'], biz)
                except: total_err += 1
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        tasks = [fetch(item) for item in pending]
        await asyncio.gather(*tasks)
        await ctx.close(); await browser.close()
    elapsed = time.time() - start
    print(f"\n✅ 完成! +{total_saved:,} | err={total_err} | {len(pending)/max(elapsed,1):.1f} URL/s | {elapsed:.0f}s")

asyncio.run(main())
