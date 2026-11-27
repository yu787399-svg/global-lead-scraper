# -*- coding: utf-8 -*-
import asyncio, os
from playwright.async_api import async_playwright
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA'), '', 'ms-playwright'))

async def m():
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=True, args=['--no-sandbox'])
        ctx = await b.new_context(locale='en-US',
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                       '(KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36')
        pg = await ctx.new_page()
        await pg.goto('https://www.go4worldbusiness.com/find?searchText=lithium%20battery', timeout=30000)
        await asyncio.sleep(6)
        r = await pg.evaluate(
            """() => {
              const all=[...document.querySelectorAll('*')];
              const hits=all.filter(e=>(e.innerText||'').includes('Buyer From'));
              const leafs=hits.filter(e=>![...e.children].some(c=>(c.innerText||'').includes('Buyer From')));
              return {title:document.title, totalHits:hits.length, leafN:leafs.length,
                samples: leafs.slice(0,5).map(e=>({tag:e.tagName,
                   cls:(e.className||'').toString().slice(0,80),
                   nchild:e.querySelectorAll('*').length,
                   t:(e.innerText||'').slice(0,450)}))};
            }""")
        print(r['title'], 'hits', r['totalHits'], 'leafs', r['leafN'])
        for s in r['samples']:
            print('---', s['tag'], s['cls'], 'children', s['nchild'])
            print(s['t'])
        await b.close()

asyncio.run(m())
