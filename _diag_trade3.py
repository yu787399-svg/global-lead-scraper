# -*- coding: utf-8 -*-
"""第二轮: 公司详情页字段 + 列表卡片结构"""
import asyncio, os, re
from playwright.async_api import async_playwright

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright'))

async def dump_page(page, url, label, wait=3):
    print(f'\n===== {label} =====\n  {url}', flush=True)
    try:
        r = await page.goto(url, timeout=30000, wait_until='domcontentloaded')
        print(f'  HTTP {r.status if r else "?"} final={page.url[:120]}', flush=True)
        await asyncio.sleep(wait)
        html = await page.content()
        # 官网外链
        ext = sorted(set(re.findall(
            r'href="(https?://(?!www\.)?(?!importyeti|indiamart|tradeindia|go4worldbusiness|google|facebook|twitter|linkedin|youtube|instagram|schema|w3|fonts|gstatic|google-analytics|googletagmanager|cloudflare|cdn|jsdelivr|unpkg|pinterest|x\.com|t\.co|apple|whatsapp)[A-Za-z0-9.-]+\.[A-Za-z]{2,}[^"]*)"',
            html)))[:12]
        print(f'  外链官网候选: {ext}', flush=True)
        mails = sorted(set(re.findall(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', html)))[:6]
        tels = sorted(set(re.findall(r'(?:tel:|phoneNumber["\s:]+)["\s]?(\+?\d[\d\s().\-]{7,16}\d)', html)))[:6]
        print(f'  邮箱: {mails}', flush=True)
        print(f'  电话: {tels}', flush=True)
        # 地址关键词
        addr = re.findall(r'(?:address|Headquarters|Location)["\s:<]{0,4}([^<>]{8,100})', html, re.I)[:4]
        print(f'  地址文本: {[a.strip()[:60] for a in addr]}', flush=True)
        print(f'  HTML: {len(html)//1024}KB', flush=True)
    except Exception as e:
        print(f'  ERROR: {e}', flush=True)

async def dump_cards(page, url, label, js):
    print(f'\n===== {label} 卡片 =====\n  {url}', flush=True)
    try:
        await page.goto(url, timeout=30000, wait_until='domcontentloaded')
        await asyncio.sleep(4)
        rows = await page.evaluate(js)
        for r in rows[:8]:
            print('   ', r, flush=True)
    except Exception as e:
        print(f'  ERROR: {e}', flush=True)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-blink-features=AutomationControlled'])
        ctx = await b.new_context(viewport={'width':1280,'height':1000}, locale='en-US',
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                       '(KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36')
        page = await ctx.new_page()

        await dump_page(page, 'https://www.importyeti.com/company/lithium-battery-store', 'ImportYeti公司页')
        await dump_page(page, 'https://export.indiamart.com/company/128851862/', 'IndiaMART公司页')

        # Go4WB: 列表卡片 (买家条目)
        js_go4 = """() => Array.from(document.querySelectorAll('div')).filter(d=>{
            const t=d.innerText||''; return /\\d{2,4}[-.\\s]\\d{6,}/.test(t) && t.length<400 && d.querySelectorAll('*').length<30
          }).slice(0,10).map(d=>d.innerText.replace(/\\s+/g,' ').trim().slice(0,200))"""
        await dump_cards(page, 'https://www.go4worldbusiness.com/find?searchText=lithium%20battery',
                         'Go4WB', js_go4)

        # TradeIndia: 所有看起来像供应商的链接
        js_ti = """() => Array.from(document.querySelectorAll('a[href]')).map(a=>({
            t:(a.innerText||'').trim().replace(/\\s+/g,' ').slice(0,60), h:a.href
          })).filter(x=>/(seller|company|supplier)/i.test(x.h) && x.t.length>4 && !/pipes|fitting|elbow/i.test(x.t)
          ).slice(0,25)"""
        await dump_cards(page, 'https://www.tradeindia.com/search.html?keyword=lithium%20battery',
                         'TradeIndia', js_ti)
        await b.close()

asyncio.run(main())
