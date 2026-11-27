"""测不同并发级别下 goto 的耗时分布"""
import asyncio, time
from playwright.async_api import async_playwright

URL = 'https://www.google.com/maps/search/electric%20vehicle%20importer%20New%20York'
LAUNCH = ['--no-sandbox','--disable-gpu','--disable-dev-shm-usage','--disable-blink-features=AutomationControlled']

async def test_concurrency(p, concurrency, samples):
    browser = await p.chromium.launch(headless=True, args=LAUNCH)
    ctx = await browser.new_context(viewport={'width':1280,'height':900}, user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/YOUR_SERVER_IP')
    await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
    
    sem = asyncio.Semaphore(concurrency)
    times = []
    errors = 0
    
    async def one():
        async with sem:
            page = None
            t0 = time.time()
            try:
                page = await ctx.new_page()
                await page.goto(URL, wait_until='domcontentloaded', timeout=10000)
                await page.wait_for_timeout(100)
                r = await page.evaluate('document.title')
                dt = time.time() - t0
                times.append(dt)
                await page.close()
            except Exception as e:
                errors += 1
                if page:
                    try: await page.close()
                    except: pass
    
    await asyncio.gather(*[one() for _ in range(samples)])
    
    await browser.close()
    
    if times:
        avg = sum(times) / len(times)
        print(f'concurrency={concurrency:>3} | samples={len(times):>3} | avg_goto={avg:.2f}s | min={min(times):.2f}s | max={max(times):.2f}s | errors={errors}')
    else:
        print(f'concurrency={concurrency:>3} | ALL ERRORS ({errors})')

async def main():
    async with async_playwright() as p:
        print('Testing goto time by concurrency (fixed URL)...')
        print()
        for c in [1, 5, 10, 20, 35]:
            await test_concurrency(p, c, 20)
        print()
        print('Note: each concurrency test uses a fresh browser.')

asyncio.run(main())
