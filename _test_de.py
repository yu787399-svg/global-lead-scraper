"""快速测试 Germany URL"""
import asyncio, json, urllib.parse, random
from playwright.async_api import async_playwright

# Germany Berlin URL
url = f"https://www.google.com/maps/search/{urllib.parse.quote('battery manufacturer Berlin')}"
print(f"测试: {url}")

EXTRACT_JS = """(async () => {
    var feed = document.querySelector('[role="feed"]');
    if (!feed) return [];
    for (var i = 0; i < 3; i++) {
        feed.scrollTop = feed.scrollHeight;
        await new Promise(r => setTimeout(r, 350));
    }
    var seen = new Set();
    var results = [];
    var items = feed.querySelectorAll('a[href*="/place/"]');
    var exclude = ['restaurant','cafe','hotel','bar','hospital','clinic','doctor','school','university','bank','real estate','lawyer','gym','church','government','charging station','charger','ev charging','pet','beauty','spa','salon'];
    for (var i = 0; i < items.length && results.length < 120; i++) {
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
})()"""

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768})
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg}', lambda r: r.abort())
        
        page = await ctx.new_page()
        try:
            await page.goto(url, wait_until='domcontentloaded', timeout=20000)
            await page.wait_for_timeout(2500)
            
            # 看页面有没有 feed
            feed = await page.evaluate("document.querySelector('[role=\"feed\"]') ? 'YES' : 'NO'")
            print(f"Feed 存在: {feed}")
            
            # 看 place 链接数量
            place_count = await page.evaluate("document.querySelectorAll('a[href*=\"/place/\"]').length")
            print(f"Place 链接: {place_count}")
            
            # 提取
            biz = await page.evaluate(EXTRACT_JS)
            print(f"提取结果: {len(biz)} 家")
            for b in biz[:10]:
                print(f"  {b['name'][:60]} | {b['address'][:50]}")
        except Exception as e:
            print(f"❌ 错误: {e}")
        finally:
            await page.close()
            await ctx.close()
            await browser.close()

asyncio.run(main())
