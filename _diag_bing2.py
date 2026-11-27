# -*- coding: utf-8 -*-
"""测试 Bing 纯HTTP 和 渲染等待两种方式"""
import asyncio, os, re
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA',''),'ms-playwright'))

QUERIES = [
    ('Nordic Batteries AS', 'Oslo Norway'),
    ('GEN SOLAR S.A.S.', 'Colombia'),
    ('Solar-Make Kft.', 'Hungary'),
]

async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True,
            args=['--no-sandbox','--disable-blink-features=AutomationControlled',
                  '--blink-settings=imagesEnabled=false'])
        ctx = await browser.new_context(locale='en-US',
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                       '(KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36')

        for co, loc in QUERIES:
            from urllib.parse import quote
            q = quote(f'"{co}" {loc}')
            url = f'https://www.bing.com/search?q={q}&setlang=en&cc=us'
            print(f"\n{'='*55}\n查询: {co}")
            # 方式1: 纯HTTP
            try:
                resp = await ctx.request.get(url, timeout=10000,
                    headers={'Accept-Language':'en-US,en;q=0.9'})
                html = await resp.text()
                algos = re.findall(r'<h2><a[^>]+href="(https?://[^"]+)"', html)
                print(f"[纯HTTP] {resp.status} {len(html)//1024}KB, b_algo链接 {len(algos)} 个")
                for a in algos[:4]: print(f"   -> {a[:95]}")
            except Exception as e:
                print(f"[纯HTTP] 失败: {e}")
            # 方式2: 渲染+等待
            page = await ctx.new_page()
            try:
                await page.goto(url, wait_until='domcontentloaded', timeout=12000)
                try:
                    await page.wait_for_selector('li.b_algo h2 a', timeout=8000)
                except Exception:
                    pass
                links = await page.eval_on_selector_all('li.b_algo h2 a',
                    'els => els.slice(0,4).map(a => a.href)')
                print(f"[渲染] b_algo链接 {len(links)} 个")
                for a in links: print(f"   -> {a[:95]}")
            except Exception as e:
                print(f"[渲染] 失败: {e}")
            finally:
                await page.close()
        await browser.close()

asyncio.run(main())
