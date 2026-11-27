"""极简诊断: EXTRACT_JS 到底返回什么"""
import asyncio, json, os
from playwright.async_api import async_playwright

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')

with open(QUEUE, 'r', encoding='utf-8') as f:
    q = json.load(f)
pending = [x for x in q if x.get('status')!='done' and x.get('country','') not in {'China','China_Import'}]

EXTRACT = """
() => {
    var feed = document.querySelector('[role="feed"]');
    if (!feed) return {error: 'no feed'};
    var seen = new Set();
    var results = [];
    var items = feed.querySelectorAll('a[href*="/place/"]');
    for (var i = 0; i < items.length && results.length < 30; i++) {
        var a = items[i];
        var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
        if (!name || seen.has(name.substring(0,30).toLowerCase())) continue;
        seen.add(name.substring(0,30).toLowerCase());
        results.push(name.substring(0,100));
    }
    return {total: items.length, extracted: results.length, names: results};
}
"""

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768}, user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36')
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        
        for i, test in enumerate(pending[:3]):
            page = await ctx.new_page()
            print(f"\n--- URL {i+1}: {test['query']} ---")
            try:
                await page.goto(test['url'], wait_until='domcontentloaded', timeout=15000)
                await page.wait_for_timeout(2000)
                
                # 先检查 captcha
                cap_check = await page.evaluate("() => {var b=document.body.innerText.toLowerCase(); return b.indexOf('unusual')>=0 || b.indexOf('recaptcha')>=0;}")
                print(f"  captcha: {cap_check}")
                
                result = await page.evaluate(EXTRACT)
                print(f"  result: {result}")
            except Exception as e:
                print(f"  ERR: {e}")
            await page.close()
        
        await ctx.close()
        await browser.close()

asyncio.run(main())
