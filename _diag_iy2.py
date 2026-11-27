# -*- coding: utf-8 -*-
import asyncio, os
from playwright.async_api import async_playwright
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA'), '', 'ms-playwright'))
async def m():
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-blink-features=AutomationControlled'])
        ctx = await b.new_context(locale='en-US',
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                       '(KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36')
        pg = await ctx.new_page()
        r = await pg.goto('https://www.importyeti.com/company/lithium-battery-store', timeout=30000)
        print('status', r.status)
        await asyncio.sleep(8)
        t = await pg.evaluate("() => document.body.innerText")
        print('len', len(t))
        print(t[:700])
        print('---HAS SHIPMENTS:', 'Total Sea Shipments' in t)
        await b.close()
asyncio.run(m())
