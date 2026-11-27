"""Debug - 看实际 Google Maps 页面 + EXTRACT JS 输出"""
import sys, json, asyncio
from playwright.async_api import async_playwright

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

TEST_URLS = [
    "https://www.google.com/maps/search/electric+battery+warehouse+Berlin",
    "https://www.google.com/maps/search/electric+battery+warehouse+Tokyo",
    "https://www.google.com/maps/search/electric+battery+warehouse+New+York",
]

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768})
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        
        for url in TEST_URLS:
            page = await ctx.new_page()
            try:
                await page.goto(url, wait_until='domcontentloaded', timeout=20000)
                await page.wait_for_timeout(1500)
                
                # 先看 feed 存在吗
                has_feed = await page.evaluate('() => !!document.querySelector("[role=feed]")')
                num_links = await page.evaluate('() => document.querySelectorAll("a[href*=\'/place/\']").length')
                
                print(f"\n🌐 {url[-40:]}")
                print(f"   feed={has_feed} | place_links={num_links}")
                
                biz = await page.evaluate(EXTRACT)
                print(f"   EXTRACT 结果: {len(biz)} 家")
                for b in biz[:3]:
                    print(f"     🏢 {b['name'][:40]}")
                    print(f"     📞 {b['phone'][:30]}")
                    print(f"     🏷️  {b['category'][:40]}")
            except Exception as e:
                print(f"   ERR: {e}")
            finally:
                await page.close()
        
        await ctx.close()
        await browser.close()

asyncio.run(main())
