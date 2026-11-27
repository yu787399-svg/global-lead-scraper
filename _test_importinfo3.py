# -*- coding: utf-8 -*-
import asyncio, os
from playwright.async_api import async_playwright

async def test():
    PWPATH = os.environ.get('PLAYWRIGHT_BROWSERS_PATH', '')
    launch_args = {'headless': True, 'args': ['--no-sandbox','--disable-blink-features=AutomationControlled']}
    if PWPATH:
        exe = os.path.join(PWPATH, 'chromium-1155', 'chrome-win', 'chrome.exe')
        if os.path.exists(exe):
            launch_args['executable_path'] = exe
    
    async with async_playwright() as pw:
        b = await pw.chromium.launch(**launch_args)
        ctx = await b.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'
        )
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        p = await ctx.new_page()
        
        url = 'https://www.importinfo.com/companies?letter=a&page=1'
        resp = await p.goto(url, timeout=45000, wait_until='networkidle')
        print(f'status: {resp.status if resp else "None"}')
        print(f'url after: {p.url}')
        
        html = await p.content()
        print(f'html length: {len(html)}')
        
        # 检查是否是 Cloudflare 拦截
        if 'cf-browser-verification' in html or 'challenge' in html.lower():
            print('CLOUDFLARE CHALLENGE detected!')
        if 'Just a moment' in html:
            print('CLOUDFLARE "Just a moment"')
        
        # 看 title
        title = await p.title()
        print(f'title: {title}')
        
        # 看表格
        rows = await p.query_selector_all('table tr')
        print(f'table rows: {len(rows)}')
        
        # 看 body 文本前 500 字符
        text = await p.inner_text('body')
        print(f'body text (first 500): {text[:500]}')
        
        await b.close()

asyncio.run(test())
