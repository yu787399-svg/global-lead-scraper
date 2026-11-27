"""Debug v2 worker - 10 URLs"""
import os, sys, json, csv, re, asyncio, random
from datetime import datetime
from playwright.async_api import async_playwright

BASE = r"."
with open(os.path.join(BASE, '_global_queue.json')) as f:
    q = json.load(f)
done = set()
if os.path.exists(os.path.join(BASE, '_scraped_urls.json')):
    with open(os.path.join(BASE, '_scraped_urls.json')) as f:
        done = set(json.load(f))

# 取 10 个 Germany/Japan/US URL
test_urls = []
for item in q:
    if item.get('country') in {'Germany', 'Japan', 'United_States'} and item['url'] not in done:
        test_urls.append(item)
        if len(test_urls) >= 10:
            break

print(f"测试 {len(test_urls)} URL:")
for t in test_urls:
    print(f"  {t['country']}/{t['city']}: {t['query'][:40]}")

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

async def main():
    sem = asyncio.Semaphore(5)
    LAUNCH = ['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled']
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=LAUNCH)
        ctx = await browser.new_context(viewport={'width':1024,'height':768})
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3}', lambda r: r.abort())
        
        async def fetch(item):
            async with sem:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=18000)
                    await page.wait_for_timeout(500 + random.randint(0, 300))
                    biz = await page.evaluate(EXTRACT)
                    print(f"  ✅ {item['query'][:30]} → {len(biz)} 家")
                    for b in biz[:2]:
                        print(f"      🏢 {b['name'][:40]} | 📞 {b['phone'][:20]}")
                except Exception as e:
                    print(f"  ❌ {item['query'][:30]} → ERR: {str(e)[:80]}")
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        tasks = [fetch(item) for item in test_urls]
        await asyncio.gather(*tasks)
        await ctx.close()
        await browser.close()

asyncio.run(main())
