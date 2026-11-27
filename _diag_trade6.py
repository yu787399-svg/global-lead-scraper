# -*- coding: utf-8 -*-
"""第五轮: IY滚动加载+地址区块; Go4WB分页"""
import asyncio, os, re, json
from playwright.async_api import async_playwright

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright'))

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-blink-features=AutomationControlled'])
        ctx = await b.new_context(viewport={'width':1280,'height':1000}, locale='en-US',
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                       '(KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36')
        page = await ctx.new_page()

        # IY 搜索滚动
        print('===== IY scroll test =====', flush=True)
        await page.goto('https://www.importyeti.com/search?q=lithium%20battery', timeout=30000)
        await asyncio.sleep(4)
        for i in range(6):
            await page.mouse.wheel(0, 3000)
            await asyncio.sleep(1.5)
        n = await page.evaluate("""() => {
          const cs=[...new Set([...document.querySelectorAll('a[href*="/company/"]')].map(a=>a.href))];
          const pag=document.querySelector('.ant-pagination, nav[role=navigation]');
          return {n:cs.length, pag: pag?pag.innerText.replace(/\\s+/g,' ').slice(0,200):null};
        }""")
        print(json.dumps(n, ensure_ascii=False), flush=True)
        # 试 page=2
        await page.goto('https://www.importyeti.com/search?q=lithium%20battery&page=2', timeout=30000)
        await asyncio.sleep(4)
        n2 = await page.evaluate("""() => [...new Set([...document.querySelectorAll('a[href*="/company/"]')].map(a=>a.href))].length""")
        print('page=2 cards:', n2, flush=True)

        # IY 公司页地址区块 (找一个像真公司的)
        print('\n===== IY company address =====', flush=True)
        await page.goto('https://www.importyeti.com/company/byd-lithium-battery', timeout=30000)
        await asyncio.sleep(5)
        addr = await page.evaluate(r"""() => {
          const all=document.body.innerText;
          const i=all.search(/headquarters|address|location/i);
          // 外链
          const ext=[...new Set([...document.querySelectorAll('a[href^=http]')].map(a=>a.href))]
            .filter(h=>!/importyeti|google|facebook|linkedin|twitter|youtube|instagram|schema|w3|gstatic|cloudflare|one-line|cbp\.gov|fonts|stripe|segment|amplitude|hotjar|intercom/i.test(h));
          return {around: i>=0? all.slice(i,i+300):'NOT FOUND', ext: ext.slice(0,10)};
        }""")
        print(json.dumps(addr, ensure_ascii=False, indent=1)[:1500], flush=True)

        # Go4WB 分页
        print('\n===== Go4WB pagination =====', flush=True)
        for u in ['https://www.go4worldbusiness.com/find/2?searchText=lithium+battery',
                  'https://www.go4worldbusiness.com/find?searchText=lithium+battery&page=2',
                  'https://www.go4worldbusiness.com/find/lithium-battery/2']:
            try:
                r = await page.goto(u, timeout=25000)
                await asyncio.sleep(3)
                cnt = await page.evaluate("() => (document.body.innerText.match(/Buyer From/g)||[]).length")
                print(f'{r.status} cards={cnt}  {u}', flush=True)
            except Exception as e:
                print(f'ERR {u} {e}', flush=True)
        await b.close()

asyncio.run(main())
