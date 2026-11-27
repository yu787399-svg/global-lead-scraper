# -*- coding: utf-8 -*-
"""UK CSV API 直连测试 + 公司详情"""
import asyncio, os, re, json
from urllib.parse import quote
from playwright.async_api import async_playwright

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright'))

HS = '850760'  # 锂离子蓄电池
CSV_URL = (f'https://www.uktradeinfo.com/umbraco/api/searchdownload/traders?q={HS}'
           f'&t=Traders%3a%3acommodity-code&filename={quote(HS+" trader search results.csv")}')

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=True, args=['--no-sandbox'])
        ctx = await b.new_context(viewport={'width':1280,'height':1000}, locale='en-GB',
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                       '(KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36')
        # 1) HTTP 直连 CSV
        print('===== CSV API direct =====', flush=True)
        try:
            r = await ctx.request.get(CSV_URL, timeout=30000)
            body = await r.text()
            print(f'status={r.status} bytes={len(body)}', flush=True)
            print(body[:1500], flush=True)
        except Exception as e:
            print('ERR', e, flush=True)

        # 2) 搜索页列表 + 公司详情链接
        print('\n===== search page =====', flush=True)
        page = await ctx.new_page()
        await page.goto(f'https://www.uktradeinfo.com/search/traders/?q={HS}&t=Traders%3A%3Acommodity-code',
                        timeout=30000)
        await asyncio.sleep(3)
        rows = await page.evaluate(r"""() => {
           const links=[...document.querySelectorAll('a')].filter(a=>/trader-details|traders\//i.test(a.href))
             .map(a=>({t:a.innerText.trim().slice(0,60),h:a.href})).filter(x=>x.t);
           const tbl=document.querySelector('table');
           return {links:links.slice(0,10),
                   tableHead: tbl? tbl.innerText.slice(0,300):'no table',
                   resultTxt: (document.body.innerText.match(/[\d,]+ results?[^\n]*/i)||[''])[0]};
        }""")
        print(json.dumps(rows, ensure_ascii=False, indent=1)[:2500], flush=True)
        await b.close()

asyncio.run(main())
