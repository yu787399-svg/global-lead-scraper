"""测试详情页提取"""
import asyncio, urllib.parse
from playwright.async_api import async_playwright

url = "https://www.google.com/maps/search/" + urllib.parse.quote("battery manufacturer Berlin")
print(f"列表: {url}")

LIST_JS = """(async () => {
    var feed = document.querySelector('[role="feed"]');
    if (!feed) return [];
    for (var i = 0; i < 2; i++) {
        feed.scrollTop = feed.scrollHeight;
        await new Promise(r => setTimeout(r, 300));
    }
    var seen = new Set();
    var results = [];
    var items = feed.querySelectorAll('a[href*="/place/"]');
    var exclude = ['restaurant','cafe','hotel','bar','hospital','clinic','doctor','school','university','bank','real estate','lawyer','gym','church','government','charging station','charger','ev charging','pet','beauty','spa','salon'];
    for (var i = 0; i < items.length && results.length < 15; i++) {
        var a = items[i];
        var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
        var href = a.getAttribute('href') || '';
        var placeUrl = href.startsWith('http') ? href : ('https://www.google.com' + href);
        if (!name || !href || seen.has(name.substring(0,30).toLowerCase())) continue;
        var card = a.closest('article') || a.parentElement || a;
        var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim();
        var lower = (name + ' ' + text).toLowerCase();
        var ex = false;
        for (var x of exclude) if (lower.indexOf(x)>=0) { ex=true; break; }
        if (ex) continue;
        seen.add(name.substring(0,30).toLowerCase());
        results.push({ name: name, placeUrl: placeUrl });
    }
    return results;
})()"""

DETAIL_JS = """() => {
    var result = { phone: '', email: '', category: '', website: '', address: '' };
    var catEl = document.querySelector('[data-item-id="authority"]');
    if (catEl) result.category = catEl.innerText.trim().substring(0,100);
    var cat2 = document.querySelectorAll('.hGeKfe, .S2Ppzd');
    var cats = [];
    cat2.forEach(el => { if(el.innerText.trim().length < 60) cats.push(el.innerText.trim()); });
    if (cats.length) result.category = cats.slice(0,3).join(', ');
    var phoneEls = document.querySelectorAll('[data-item-id="phone"], [data-phone-number], [aria-label*="Phone"]');
    phoneEls.forEach(el => { var t = el.innerText.trim() || ''; if (t && !result.phone) result.phone = t.substring(0,50); });
    if (!result.phone) { var tel = document.querySelector('a[href^="tel:"]'); if (tel) result.phone = tel.getAttribute('href','').replace('tel:','').trim().substring(0,50); }
    var emailRe = /[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}/g;
    var body = document.body ? document.body.innerText : '';
    var em = body.match(emailRe); if (em && em.length) result.email = em[0];
    var siteEl = document.querySelector('[data-item-id="authority"] a[href^="http"]');
    if (siteEl) result.website = siteEl.getAttribute('href','').substring(0,200);
    var addrEl = document.querySelector('[data-item-id="address"]');
    if (addrEl) result.address = addrEl.innerText.trim().substring(0,200);
    return result;
}"""

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768})
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg}', lambda r: r.abort())
        
        # 列表
        page = await ctx.new_page()
        await page.goto(url, wait_until='domcontentloaded', timeout=20000)
        await page.wait_for_timeout(2000)
        list_data = await page.evaluate(LIST_JS)
        print(f"\n📋 列表: {len(list_data)} 家")
        for d in list_data[:5]:
            print(f"  {d['name'][:50]} | {d['placeUrl'][:60]}")
        await page.close()
        
        # 详情 (前 3 家)
        print(f"\n🔍 详情抓取 (前 3 家):")
        for d in list_data[:3]:
            detail_page = await ctx.new_page()
            try:
                await detail_page.goto(d['placeUrl'], wait_until='domcontentloaded', timeout=15000)
                await detail_page.wait_for_timeout(1500)
                info = await detail_page.evaluate(DETAIL_JS)
                print(f"\n  🏢 {d['name']}")
                print(f"    📞 电话: {info['phone'] or '无'}")
                print(f"    📧 邮箱: {info['email'] or '无'}")
                print(f"    🏷️  业务: {info['category'] or '无'}")
                print(f"    🌐 网站: {info['website'] or '无'}")
                print(f"    📍 地址: {info['address'] or '无'}")
            except Exception as e:
                print(f"  ❌ {d['name']}: {str(e)[:80]}")
            finally:
                await detail_page.close()
        
        await ctx.close()
        await browser.close()

asyncio.run(main())
