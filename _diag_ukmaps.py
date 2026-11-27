# -*- coding: utf-8 -*-
import asyncio, os, re
from urllib.parse import quote
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', os.path.join(os.environ['LOCALAPPDATA'],'ms-playwright'))
from playwright.async_api import async_playwright

TESTS = [
    ('SEGEN LIMITED', 'GU14 7JP'),
    ('JAGUAR LAND ROVER LIMITED', 'CV3 4LF'),
    ('TAB BATTERY UK LIMITED', 'LE16 7WB'),
    ('PREMIER FARNELL LIMITED', 'LS12 2TU'),
]

JS = r"""
() => {
  const out = [];
  document.querySelectorAll('a[href*="/place/"]').forEach(a => {
    if (out.length >= 8) return;
    let label = a.getAttribute('aria-label') || '';
    if (!label) {
      const t = a.querySelector('div.fontHeadlineSmall, div[role="gridcell"]');
      label = t ? t.innerText : '';
    }
    out.push({href: a.href.slice(0,100), label: label.slice(0,70)});
  });
  const h1 = document.querySelector('h1');
  return {url: location.href.slice(0,100), h1: h1?h1.innerText:'', places: out,
          title: document.title.slice(0,60)};
}
"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=True, args=['--no-sandbox','--blink-settings=imagesEnabled=false'])
        ctx = await b.new_context(locale='en-GB', viewport={'width':1100,'height':900},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36')
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        pg = await ctx.new_page()
        for comp, pc in TESTS:
            q = quote(f'{comp} {pc}')
            for tmpl in ['https://www.google.com/maps?q={q}&hl=en&gl=GB']:
                await pg.goto(tmpl.format(q=q), wait_until='domcontentloaded', timeout=25000)
                try:
                    await pg.wait_for_function(
                        "() => document.querySelector('h1') || document.querySelector('a[href*=\"/place/\"]')",
                        timeout=10000)
                except: pass
                await pg.wait_for_timeout(1200)
                r = await pg.evaluate(JS)
                print('='*70)
                print(comp, pc)
                print(' title:', r['title'], '| h1:', r['h1'][:50], '| placeURL:', '/place/' in r['url'])
                for pl in r['places'][:5]:
                    print('   -', pl['label'], '|', pl['href'][:70])
                await asyncio.sleep(2)
        await b.close()

asyncio.run(main())
