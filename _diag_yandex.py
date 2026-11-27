# -*- coding: utf-8 -*-
"""测试 Yandex / Mojeek / Startpage 对机房IP的可用性"""
import asyncio, os, re
from urllib.parse import quote
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA',''),'ms-playwright'))

CASES = [('Hewadwal Solar Ltd','Kabul'), ('Nordic Batteries AS','Oslo'),
         ('GEN SOLAR S.A.S.','Colombia'), ('Solar-Make Kft.','Hungary')]

ENGINES = [
    ('yandex', 'https://yandex.com/search/?text={q}'),
    ('mojeek', 'https://www.mojeek.com/search?q={q}'),
    ('startpage', 'https://www.startpage.com/sp/search?q={q}'),
    ('brave', 'https://search.brave.com/search?q={q}'),
]

async def main():
    from playwright.async_api import async_playwright
    co, loc = CASES[1]   # Nordic Batteries AS (确定有官网的公司)
    q = quote(f'"{co}" {loc}')
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True,
            args=['--no-sandbox','--disable-blink-features=AutomationControlled',
                  '--blink-settings=imagesEnabled=false'])
        for name, tpl in ENGINES:
            ctx = await browser.new_context(locale='en-US',
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                           '(KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36')
            page = await ctx.new_page()
            try:
                url = tpl.format(q=q)
                await page.goto(url, wait_until='domcontentloaded', timeout=15000)
                await page.wait_for_timeout(3000)
                title = await page.title()
                final = page.url[:70]
                # 各种引擎的链接
                hrefs = await page.evaluate("""() => {
                    const out = [];
                    document.querySelectorAll('a[href^="http"]').forEach(a => {
                        const h = a.href;
                        if (!h.includes(location.hostname) &&
                            !/google|bing|yandex|mojeek|startpage|brave|gstatic|microsoft/.test(h))
                            out.push(h);
                    });
                    return [...new Set(out)].slice(0,8);
                }""")
                print(f"\n[{name}] title={title[:50]!r}")
                print(f"  final={final}")
                print(f"  外链 {len(hrefs)}:")
                for h in hrefs: print(f"    {h[:85]}")
            except Exception as e:
                print(f"\n[{name}] 异常: {e}")
            finally:
                await ctx.close()
        await browser.close()

asyncio.run(main())
