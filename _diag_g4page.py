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
        await asyncio.sleep(5)
        pag = await pg.evaluate(
            """() => {
              const cands=[...document.querySelectorAll('ul.pagination, .pagination, nav')].slice(0,3);
              const links=[...document.querySelectorAll('a,button')].filter(e=>
                 /next|»|>|2/.test((e.innerText||'').trim()) && (e.innerText||'').trim().length<5)
                 .slice(0,10).map(e=>({t:e.innerText.trim(),tag:e.tagName,h:e.href||'',
                    cls:(e.className||'').toString().slice(0,60)}));
              return {pagers:cands.map(c=>c.outerHTML.slice(0,600)), links};
            }""")
        for x in pag['pagers']:
            print('PAGER:', x[:500])
        for l in pag['links']:
            print('LINK:', l)
        await b.close()
asyncio.run(m())
