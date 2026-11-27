"""Test v2 EXTRACT directly"""
import sys; sys.path.insert(0, r'.')
from _crawler_v2 import EXTRACT
print('=== EXTRACT ===')
print(EXTRACT[:300])
print('...')
print()

from playwright.async_api import async_playwright
import asyncio

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768})
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        page = await ctx.new_page()
        await page.goto('https://www.google.com/maps/search/electric+battery+warehouse+Berlin', timeout=20000)
        await page.wait_for_timeout(1500)
        r = await page.evaluate(EXTRACT)
        print(f'EXTRACT 结果: {len(r)} 家')
        for b in r[:3]:
            print(f'  🏢 {b["name"][:40]}')
            print(f'  📞 {b["phone"][:20]}')
            print(f'  🏷️  {b["category"][:30]}')
        await ctx.close()
        await browser.close()

asyncio.run(main())
