# -*- coding: utf-8 -*-
import asyncio, os, re
from urllib.parse import quote
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA',''),'ms-playwright'))

CASES = [
    ('Hewadwal Solar Ltd', 'Kabul Afghanistan'),
    ('JK BATTERY', 'Kabul Afghanistan'),
    ('Nordic Batteries AS', 'Oslo Norway'),
]

async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True,
            args=['--no-sandbox','--disable-blink-features=AutomationControlled',
                  '--blink-settings=imagesEnabled=false'])
        ctx = await browser.new_context(locale='en-US',
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                       '(KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36')
        for co, loc in CASES:
            url = f'https://www.bing.com/search?q={quote(chr(34)+co+chr(34)+" "+loc)}&setlang=en&cc=us'
            page = await ctx.new_page()
            try:
                resp = await page.goto(url, wait_until='domcontentloaded', timeout=12000)
                print(f"\n{'='*50}\n{co}")
                print(f" HTTP {resp.status if resp else '?'} final={page.url[:80]}")
                try:
                    await page.wait_for_selector('li.b_algo h2 a', timeout=7000)
                    got = '等到b_algo'
                except Exception:
                    got = '!! 没等到b_algo'
                print(f" {got}")
                n = await page.locator('li.b_algo').count()
                print(f" b_algo数量={n}")
                data = await page.evaluate("""() => Array.from(document.querySelectorAll('li.b_algo')).slice(0,5).map(li => {
                    const a=li.querySelector('h2 a'); const c=li.querySelector('cite');
                    return {href: a?a.href:'', cite: c?c.innerText:''};
                })""")
                for d in data:
                    print(f"   cite={d['cite'][:45]!r} href={d['href'][:70]}")
                if n == 0:
                    body = await page.locator('body').inner_text()
                    print(f" body前200: {body[:200]}")
                    await page.screenshot(path=f'.\\_diag_bing_{co[:6]}.png')
            finally:
                await page.close()
        await browser.close()

asyncio.run(main())
