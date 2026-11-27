
import asyncio, sys
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768})
        for i, url in enumerate([
            'https://www.google.com/maps/search/battery+supplier+New+York',
            'https://www.google.com/maps/search/lithium+battery+Tokyo'
        ]):
            page = await ctx.new_page()
            try:
                t0 = __import__('time').time()
                await page.goto(url, wait_until='domcontentloaded', timeout=15000)
                await page.wait_for_timeout(2000)
                title = await page.title()
                body = await page.evaluate('document.body.innerText.length')
                feed = await page.evaluate("document.querySelector('[role="feed"]') ? 'YES' : 'NO'")
                dt = __import__('time').time() - t0
                print(f"  [{i+1}] title={title[:40]} | body={body} | feed={feed} | {dt:.1f}s")
            except Exception as e:
                print(f"  [{i+1}] ERR: {str(e)[:60]}")
            await page.close()
        await ctx.close()
        await browser.close()

asyncio.run(main())
