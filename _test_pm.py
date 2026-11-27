"""快速验证 Playwright 单 URL 能否拿到数据"""
import asyncio, sys, json

async def test_single():
    from playwright.async_api import async_playwright
    
    EXTRACT_JS = """
    () => {
        var feed = document.querySelector('[role="feed"]');
        if (!feed) return [];
        var seen = new Set();
        var results = [];
        var items = feed.querySelectorAll('a[href*="/place/"]');
        for (var i = 0; i < items.length && results.length < 30; i++) {
            var a = items[i];
            var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
            if (!name || seen.has(name.substring(0,30).toLowerCase())) continue;
            seen.add(name.substring(0,30).toLowerCase());
            var card = a.closest('article') || a.parentElement || a;
            var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim();
            var phone = '';
            var pm = text.match(/(?:\\+?\\d[\\d\\s.\\-\\(\\)]{6,}\\d)/);
            if (pm) { var pd = pm[0].replace(/[^\\d+]/g,''); if (pd.length>=7 && pd.length<=15) phone = pm[0].trim(); }
            results.push({name:name.replace(/\\s*[\\(（].*$/,'').trim().substring(0,150),phone:phone});
        }
        return results;
    }
    """
    
    url = "https://www.google.com/maps/search/energy+storage+Moscow"
    print(f"🔗 测试 URL: {url}")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, args=['--no-sandbox'])
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
            viewport={'width': 1920, 'height': 1080},
        )
        page = await context.new_page()
        
        print("⏳ 导航中...")
        await page.goto(url, wait_until='domcontentloaded', timeout=20000)
        await page.wait_for_timeout(5000)
        
        print("⏳ 滚动加载...")
        for _ in range(20):
            await page.evaluate("var f=document.querySelector('[role=\"feed\"]'); if(f)f.scrollTop=f.scrollHeight;")
            await page.wait_for_timeout(200)
        
        print("📊 提取数据...")
        results = await page.evaluate(EXTRACT_JS)
        
        print(f"\n✅ 提取到 {len(results)} 条结果:")
        for r in results[:10]:
            print(f"   • {r['name']} | ☎ {r['phone'] or '无'}")
        
        await browser.close()
        return results

if __name__ == '__main__':
    asyncio.run(test_single())
