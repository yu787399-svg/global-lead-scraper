# -*- coding: utf-8 -*-
"""实测 maps 搜索 URL: 状态码/是否sorry/空结果/耗时"""
import asyncio, os, time, random
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright'))
from playwright.async_api import async_playwright

URLS = [
 'https://www.google.com/maps/search/battery%20importer%20Chicago',
 'https://www.google.com/maps/search/solar%20panel%20supplier%20Nairobi',
 'https://www.google.com/maps/search/lithium%20battery%20Lima',
 'https://www.google.com/maps/search/inverter%20distributor%20Manila',
 'https://www.google.com/maps/search/battery%20wholesale%20Berlin',
]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=True,
            args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu',
                  '--blink-settings=imagesEnabled=false'])
        ctx = await b.new_context(locale='en-US', viewport={'width':1280,'height':900},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36')
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        pg = await ctx.new_page()
        for u in URLS:
            t0=time.time()
            try:
                r = await pg.goto(u, wait_until='domcontentloaded', timeout=30000)
                await pg.wait_for_timeout(2500)
                body = await pg.evaluate("() => document.body ? document.body.innerText.slice(0,400) : ''")
                title = await pg.title()
                dt=time.time()-t0
                sorry = ('sorry' in body.lower() or 'unusual traffic' in body.lower()
                         or 'detected unusual' in title.lower())
                ncards = await pg.evaluate("() => document.querySelectorAll('a[href*=\"/place/\"]').length")
                print(f'--- {r.status if r else "?"} {dt:.1f}s cards={ncards} sorry={sorry} title={title[:50]!r}')
                print('   body:', repr(body[:180].replace(chr(10),' ')))
            except Exception as e:
                print(f'--- EXC {time.time()-t0:.1f}s {type(e).__name__}: {str(e)[:100]}')
            await asyncio.sleep(2)
        await b.close()

asyncio.run(main())
