"""修正的 Playwright 测试 - 软路由模式"""
import asyncio, time, sys, os

async def main():
    from playwright.async_api import async_playwright
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=['--no-sandbox','--disable-gpu','--no-first-run',
                  '--disable-blink-features=AutomationControlled'],
        )
        ctx = await browser.new_context(
            viewport={'width':1024,'height':768},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        )
        # 隐藏 webdriver
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        
        extract_js = """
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
                results.push(name.substring(0,80));
            }
            return results;
        }
        """
        
        for i, url in enumerate([
            'https://www.google.com/maps/search/battery+supplier+New+York',
            'https://www.google.com/maps/search/lithium+battery+Tokyo',
            'https://www.google.com/maps/search/solar+battery+Germany',
        ]):
            page = await ctx.new_page()
            try:
                t0 = time.time()
                await page.goto(url, wait_until='domcontentloaded', timeout=15000)
                await page.wait_for_timeout(2000)
                
                # 检查验证页
                captcha = await page.evaluate("() => {var b=document.body.innerText.toLowerCase(); return b.indexOf('unusual traffic')>=0 || b.indexOf('recaptcha')>=0 || b.indexOf('automated')>=0;}")
                title = await page.title()
                body_len = await page.evaluate('document.body.innerText.length')
                
                biz = []
                if not captcha:
                    biz = await page.evaluate(extract_js)
                
                dt = time.time() - t0
                print(f"  [{i+1}] title={title[:35]} | body={body_len} | feed={len(biz)}家 | captcha={captcha} | {dt:.1f}s")
            except Exception as e:
                print(f"  [{i+1}] ERR: {str(e)[:60]}")
            await page.close()
        
        await ctx.close()
        await browser.close()

asyncio.run(main())
