# -*- coding: utf-8 -*-
"""第三轮: ImportYeti DOM深挖 + Go4WB/TradeIndia body文本"""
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

        # ---------- ImportYeti 公司页 DOM ----------
        url='https://www.importyeti.com/company/lithium-battery-store'
        print('===== IY company DOM =====', flush=True)
        await page.goto(url, timeout=30000, wait_until='domcontentloaded')
        await asyncio.sleep(5)
        info = await page.evaluate("""() => {
          const out={links:[], text:document.body.innerText.slice(0,2500)};
          document.querySelectorAll('a[href]').forEach(a=>{
            const t=(a.innerText||'').trim().replace(/\\s+/g,' ').slice(0,50);
            if(/website|visit|official|www\\./i.test(t) ||
               (/^https?:\\/\\//.test(a.href) && !/(importyeti|facebook|twitter|linkedin|youtube|instagram|google|gstatic|cloudflare|one-line|cbp\\.gov|schema|w3\\.org)/i.test(a.href)))
              out.links.push(t+' => '+a.href.slice(0,120));
          });
          out.links=[...new Set(out.links)].slice(0,20);
          return out;
        }""")
        print('LINKS:', json.dumps(info['links'], ensure_ascii=False, indent=1)[:2000], flush=True)
        print('TEXT:', info['text'][:1800], flush=True)

        # ---------- ImportYeti 搜索页翻页 ----------
        await page.goto('https://www.importyeti.com/search?q=lithium%20battery', timeout=30000)
        await asyncio.sleep(4)
        pg = await page.evaluate("""() => {
          const next=document.querySelector('a[rel=next], button[aria-label*=next i], li.ant-pagination-next a, .ant-pagination-next a');
          const cards=[...document.querySelectorAll('a[href*="/company/"]')].map(a=>a.href);
          return {next: next? next.outerHTML.slice(0,200):null, nCards:new Set(cards).size,
                  sample:[...new Set(cards)].slice(0,3)};
        }""")
        print('\n===== IY search pagination =====', flush=True)
        print(json.dumps(pg, ensure_ascii=False, indent=1), flush=True)

        # ---------- Go4WB body text ----------
        print('\n===== Go4WB text =====', flush=True)
        await page.goto('https://www.go4worldbusiness.com/find?searchText=lithium%20battery', timeout=30000)
        await asyncio.sleep(5)
        txt = await page.evaluate("() => document.body.innerText")
        i = txt.lower().find('buyer')
        print(txt[max(0,i-200):i+2000], flush=True)
        await b.close()

asyncio.run(main())
