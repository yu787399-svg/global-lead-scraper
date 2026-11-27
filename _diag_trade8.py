# -*- coding: utf-8 -*-
"""第七轮: UKTradeInfo真实搜索 + IY公司页JSON字段盘点"""
import asyncio, os, re, json
from playwright.async_api import async_playwright

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright'))

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-blink-features=AutomationControlled'])
        ctx = await b.new_context(viewport={'width':1280,'height':1000}, locale='en-GB',
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                       '(KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36')
        page = await ctx.new_page()

        print('===== UK search submit =====', flush=True)
        await page.goto('https://www.uktradeinfo.com/find-uk-traders/', timeout=30000)
        await asyncio.sleep(2)
        try:
            await page.click("text=Accept all cookies", timeout=4000)
        except Exception: pass
        # 填搜索词
        await page.fill("input[id^='search-main-']:not([id$='dropdown'])", 'lithium battery')
        # 选 commodity description
        await page.select_option("select[id^='search-main-']", label='Traders by commodity description')
        # 提交 (回车)
        forminfo = await page.evaluate("""() => {
          const f=document.querySelector("form[id^='search-main-']");
          return f? {action:f.action, method:f.method,
                     html:f.outerHTML.slice(0,700)}:null}""")
        print('FORM:', json.dumps(forminfo, ensure_ascii=False), flush=True)
        async with page.expect_navigation(timeout=30000):
            await page.press("input[id^='search-main-']:not([id$='dropdown'])", 'Enter')
        await asyncio.sleep(3)
        print('RESULT URL:', page.url, flush=True)
        t = await page.evaluate("() => document.body.innerText")
        print(t[:2500], flush=True)
        links = await page.evaluate("() => Array.from(document.querySelectorAll('a[href]')).map(a=>a.href).filter(h=>/trader/i.test(h)).slice(0,15)")
        print('TRADER LINKS:', json.dumps(links, ensure_ascii=False, indent=1), flush=True)
        await b.close()

asyncio.run(main())
