# -*- coding: utf-8 -*-
"""探测海关贸易数据/B2B名录站在当前IP的可达性 (非搜索引擎, 直连测试)"""
import asyncio, os
from urllib.parse import quote
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA',''),'ms-playwright'))

# (站名, 搜索电池/太阳能相关买家的URL, 页面里判断成功的关键字)
SITES = [
    ('ImportYeti(美国海关提单)', 'https://www.importyeti.com/search?q=' + quote('lithium battery'),
        ['battery','shipment','supplier','importer']),
    ('52wmb外贸邦(中国出口)', 'https://www.52wmb.com/search?query=' + quote('lithium battery'),
        ['battery','电池','company']),
    ('Europages(欧洲企业)', 'https://www.europages.co.uk/companies/battery%20distributor.html',
        ['battery','companies','results']),
    ('IndiaMART(印度)', 'https://dir.indiamart.com/search.mp?ss=' + quote('lithium battery'),
        ['battery','lithium','price']),
    ('Go4WorldBusiness', 'https://www.go4worldbusiness.com/find?searchText=' + quote('lithium battery'),
        ['battery','buyers','suppliers']),
    ('Yellowpages美国', 'https://www.yellowpages.com/search?search_terms=' +
        quote('battery distributor') + '&geo_location=CA',
        ['battery','results','business']),
    ('Kompass(全球B2B)', 'https://www.kompass.com/searchCompanies?text=' + quote('battery'),
        ['battery','companies','results']),
    ('TradeIndia(印度)', 'https://www.tradeindia.com/search.html?keyword=' + quote('lithium battery'),
        ['battery','suppliers','lithium']),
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
        for name, url, kws in SITES:
            page = await ctx.new_page()
            try:
                resp = await page.goto(url, wait_until='domcontentloaded', timeout=18000)
                await page.wait_for_timeout(2500)
                code = resp.status if resp else '?'
                final = page.url[:80]
                title = (await page.title())[:60]
                body = ((await page.locator('body').inner_text(timeout=4000)) or '').lower()
                hit = [k for k in kws if k.lower() in body]
                cloud = 'cloudflare' in body or 'captcha' in body or 'robot' in body
                nlinks = await page.locator('a').count()
                print(f"[{name}]")
                print(f"   HTTP{code} 链接数{nlinks} 关键词命中{hit} {'[验证/防火墙]' if cloud else ''}")
                print(f"   title={title!r}")
                print(f"   final={final}")
            except Exception as e:
                print(f"[{name}] 异常: {str(e)[:80]}")
            finally:
                await page.close()
        await browser.close()

asyncio.run(main())
