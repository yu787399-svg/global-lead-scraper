# -*- coding: utf-8 -*-
"""探测4个贸易数据源搜索页结构 (只探测, 不保存)"""
import asyncio, os, re, sys
from urllib.parse import quote
from playwright.async_api import async_playwright

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright'))

KW = 'lithium battery'
SOURCES = [
    ('importyeti', f'https://www.importyeti.com/search?q={quote(KW)}'),
    ('indiamart', f'https://dir.indiamart.com/search.mp?ss={quote(KW)}'),
    ('tradeindia', f'https://www.tradeindia.com/search.html?keyword={quote(KW)}'),
    ('go4wb', f'https://www.go4worldbusiness.com/find?searchText={quote(KW)}'),
]

JS_LINKS = """(sel) => Array.from(document.querySelectorAll(sel)).slice(0,30).map(a=>({
    t:(a.innerText||'').trim().slice(0,80), h:a.href})).filter(x=>x.h)"""

async def probe(page, name, url):
    print(f'\n===== {name}: {url} =====', flush=True)
    try:
        resp = await page.goto(url, timeout=30000, wait_until='domcontentloaded')
        print(f'  HTTP {resp.status if resp else "?"} final={page.url}', flush=True)
        await asyncio.sleep(3)
        title = await page.title()
        print(f'  title: {title}', flush=True)
        # 通用: 打印所有出站/详情候选链接
        links = await page.evaluate("""() => Array.from(document.querySelectorAll('a[href]'))
            .map(a=>({t:(a.innerText||'').trim().replace(/\\s+/g,' ').slice(0,70),
                      h:a.href})).filter(x=>x.t && x.t.length>3)""")
        # 只留看起来像公司详情的
        pat = {
            'importyeti': r'/company/',
            'indiamart': r'(indiamart|imimg)\.[a-z.]+/',
            'tradeindia': r'tradeindia\.com/(Seller|companies|company)',
            'go4wb': r'go4worldbusiness\.com/(member|company|buy-requirement)',
        }[name]
        rx = re.compile(pat, re.I)
        seen = set(); hits = []
        for l in links:
            if rx.search(l['h']) and l['h'] not in seen:
                seen.add(l['h']); hits.append(l)
        print(f'  详情候选链接 {len(hits)} 条:', flush=True)
        for h in hits[:15]:
            print(f'    {h["t"][:50]:50} | {h["h"][:110]}', flush=True)
        # 邮箱/社媒/电话直出
        html = await page.content()
        mails = sorted(set(re.findall(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', html)))[:5]
        tels = re.findall(r'(?:tel:|phone["\s:>+]+)(\+?\d[\d\s().\-]{7,16}\d)', html)[:3]
        print(f'  页面内邮箱: {mails}', flush=True)
        print(f'  页面内电话: {tels}', flush=True)
        print(f'  HTML大小: {len(html)//1024}KB', flush=True)
    except Exception as e:
        print(f'  ERROR: {e}', flush=True)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-blink-features=AutomationControlled'])
        ctx = await b.new_context(
            viewport={'width':1280,'height':900}, locale='en-US',
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                       '(KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36')
        page = await ctx.new_page()
        for name, url in SOURCES:
            await probe(page, name, url)
        await b.close()

asyncio.run(main())
