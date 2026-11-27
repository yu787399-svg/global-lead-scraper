"""测单 URL 耗时分布"""
import asyncio, time, random
from playwright.async_api import async_playwright

URLS = [
    'https://www.google.com/maps/search/electric%20vehicle%20importer%20New%20York',
    'https://www.google.com/maps/search/battery%20trade%20in%20New%20York',
    'https://www.google.com/maps/search/solar%20energy%20storage%20Houston',
]

LAUNCH = ['--no-sandbox','--disable-gpu','--disable-dev-shm-usage','--disable-blink-features=AutomationControlled']

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=LAUNCH)
        ctx = await browser.new_context(viewport={'width':1280,'height':900}, user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/YOUR_SERVER_IP')
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        
        for url in URLS * 3:  # 每个 URL 测 3 次
            page = await ctx.new_page()
            t0 = time.time()
            try:
                await page.goto(url, wait_until='domcontentloaded', timeout=10000)
                t1 = time.time()
                await page.wait_for_timeout(200)
                t2 = time.time()
                r = await page.evaluate('1+1')
                t3 = time.time()
                print(f'goto={t1-t0:.2f}s  wait={t2-t1:.2f}s  eval={t3-t2:.2f}s  total={t3-t0:.2f}s  title={await page.title()}')
            except Exception as e:
                print(f'FAIL: {type(e).__name__}: {str(e)[:80]}  goto={time.time()-t0:.2f}s')
            await page.close()
        
        await browser.close()

asyncio.run(main())
