# -*- coding: utf-8 -*-
import asyncio, re
from playwright.async_api import async_playwright

async def test():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(headless=True, args=['--no-sandbox','--disable-images','--disable-css'])
        ctx = await b.new_context(user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36')
        p = await ctx.new_page()
        
        # 测试列表页
        await p.goto('https://www.importinfo.com/companies?letter=a&page=1', timeout=25000, wait_until='domcontentloaded')
        await asyncio.sleep(2)
        rows = await p.query_selector_all('table tr')
        print(f'rows: {len(rows)}')
        cnt = 0
        for r in rows[1:6]:
            link = await r.query_selector('a[href^="/"]')
            if link:
                href = await link.get_attribute('href')
                txt = await link.inner_text()
                tds = await r.query_selector_all('td')
                loc = ''
                if tds:
                    loc = (await tds[0].inner_text()).strip()
                print(f'  {txt[:40]} | loc={loc[:30]} | {href}')
                cnt += 1
        
        # 检查翻页
        nxt = await p.query_selector('a:has-text("Next")')
        print(f'next: {nxt is not None}')
        
        # 测试公司详情页
        print('\n--- company detail test ---')
        cctx = await b.new_context(user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36')
        await cctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        cp = await cctx.new_page()
        await cp.goto('https://www.importinfo.com/a-1-fastener-inc', timeout=30000, wait_until='domcontentloaded')
        await asyncio.sleep(3)
        try:
            await cp.wait_for_function("document.body.innerText.includes('Total Records')", timeout=15000)
        except:
            print('timeout waiting Total Records')
        text = await cp.inner_text('body')
        # 地址
        m = re.search(r'([\d]+[^\n]{10,120})', text)
        print(f'addr: {m.group(1)[:80] if m else "none"}')
        # Total Records
        m2 = re.search(r'Total Records[\s\S]*?(\d[\d,]+)', text)
        print(f'total: {m2.group(1) if m2 else "none"}')
        # 中国供应商
        sups = re.findall(r'([A-Z][A-Z0-9\s&.,]{5,60})\n([^,]+,\s*China)', text)
        print(f'china suppliers: {len(sups)}')
        for s in sups[:3]:
            print(f'  {s[0].strip()[:40]} | {s[1].strip()[:30]}')
        
        await cctx.close()
        await b.close()

asyncio.run(test())
