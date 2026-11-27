# -*- coding: utf-8 -*-
"""第六轮: uktradeinfo/volza可访问性 + IY公司页地址"""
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

        # IY 公司页: 完整innerText前2000 (lithium-battery-store 确实存在的公司)
        print('===== IY lithium-battery-store FULL HEAD =====', flush=True)
        await page.goto('https://www.importyeti.com/company/lithium-battery-store', timeout=30000)
        await asyncio.sleep(6)
        t = await page.evaluate("() => document.body.innerText")
        print(t[:1800], flush=True)
        print('\n--- 含 street/ave/blvd/zip 的行 ---', flush=True)
        for line in t.split('\n'):
            if re.search(r'\b(St|Ave|Blvd|Rd|Drive|Dr|Ln|Way|Suite|Ste|FL|\d{5}(-\d{4})?|United States|USA)\b', line) and 5 < len(line) < 100:
                print('  ADDR>', line.strip(), flush=True)

        # Volza 免费搜索
        print('\n===== Volza =====', flush=True)
        try:
            r = await page.goto('https://www.volza.com/p/lithium-battery/importers/', timeout=30000)
            await asyncio.sleep(5)
            print('status', r.status, 'final', page.url[:100], flush=True)
            vt = await page.evaluate("() => document.body.innerText.slice(0,1200)")
            print(vt, flush=True)
        except Exception as e:
            print('ERR', e, flush=True)

        # UK Trade Info
        print('\n===== UKTradeInfo =====', flush=True)
        try:
            r = await page.goto('https://www.uktradeinfo.com/find-uk-traders/', timeout=30000)
            await asyncio.sleep(4)
            print('status', r.status, 'final', page.url[:100], flush=True)
            ut = await page.evaluate("() => document.body.innerText.slice(0,1000)")
            print(ut, flush=True)
            forms = await page.evaluate("() => Array.from(document.querySelectorAll('input,button,select')).slice(0,12).map(e=>e.name+'|'+e.id+'|'+(e.type||'')+'|'+(e.placeholder||''))")
            print('FORM:', json.dumps(forms, ensure_ascii=False), flush=True)
        except Exception as e:
            print('ERR', e, flush=True)
        await b.close()

asyncio.run(main())
