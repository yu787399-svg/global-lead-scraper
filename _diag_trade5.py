# -*- coding: utf-8 -*-
"""第四轮: Go4WB买家详情链接 + ImportYeti API/__NEXT_DATA__"""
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

        # ---- Go4WB: 卡片内链接 + 详情页 ----
        print('===== Go4WB links =====', flush=True)
        await page.goto('https://www.go4worldbusiness.com/find?searchText=lithium%20battery',
                        timeout=30000)
        await asyncio.sleep(5)
        links = await page.evaluate("""() => [...new Set(
           Array.from(document.querySelectorAll('a[href]')).map(a=>a.href)
        )].filter(h=>/(importer|exporter|buy-requirement|buyrequirement|requirement|member)/i.test(h)
                 && !/member\/(new|display|become|console)/i.test(h)).slice(0,15)""")
        print(json.dumps(links, ensure_ascii=False, indent=1), flush=True)

        if links:
            print('\n===== Go4WB detail page =====', flush=True)
            try:
                await page.goto(links[0], timeout=30000)
                await asyncio.sleep(4)
                t = await page.evaluate("() => document.body.innerText.slice(0,2500)")
                print(t, flush=True)
                html = await page.content()
                print('EMAILS:', set(re.findall(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', html)), flush=True)
                print('TELS:', set(re.findall(r'\+?\d[\d\s().\-]{8,16}\d', html)) - set(), flush=True)
            except Exception as e:
                print('ERR', e, flush=True)

        # ---- ImportYeti: 抓 __NEXT_DATA__ 和内部 API ----
        print('\n===== ImportYeti search page scripts =====', flush=True)
        await page.goto('https://www.importyeti.com/search?q=solar%20panel', timeout=30000)
        await asyncio.sleep(6)
        data = await page.evaluate("""() => {
          const n = document.getElementById('__NEXT_DATA__');
          const cards = [...document.querySelectorAll('a[href*="/company/"]')].map(a=>({
             h:a.href, t:(a.innerText||'').trim().slice(0,60)}));
          return {hasNext: !!n, nextLen: n? n.textContent.length:0,
                  nextHead: n? n.textContent.slice(0,600):'',
                  cards: cards.slice(0,10), totalCards: cards.length};
        }""")
        print('cards:', data['totalCards'], json.dumps(data['cards'][:5], ensure_ascii=False), flush=True)
        print('hasNext:', data['hasNext'], 'len:', data['nextLen'], flush=True)
        print('nextHead:', data['nextHead'][:500], flush=True)

        # 试内部 API
        for api in ['https://www.importyeti.com/api/search?q=solar+panel',
                    'https://www.importyeti.com/api/companies?q=solar+panel']:
            try:
                r = await ctx.request.get(api, timeout=15000,
                    headers={'accept':'application/json','referer':'https://www.importyeti.com/'})
                body = await r.text()
                print(f'API {api} -> {r.status} {body[:200]}', flush=True)
            except Exception as e:
                print(f'API {api} ERR {e}', flush=True)
        await b.close()

asyncio.run(main())
