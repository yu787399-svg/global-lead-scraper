"""找出错误原因"""
import os, sys, json, time, asyncio, random, traceback
from playwright.async_api import async_playwright

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')

with open(QUEUE, 'r', encoding='utf-8') as f:
    q = json.load(f)
pending = [x for x in q if x.get('status')!='done' and x.get('country','') not in {'China','China_Import'}][:10]

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768}, user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36')
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        
        BLOCK = 'png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3'
        await ctx.route(f'**/*.{{{BLOCK}}}', lambda r: r.abort())
        
        sem = asyncio.Semaphore(15)
        
        async def fetch(item):
            async with sem:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=15000)
                    await page.wait_for_timeout(1500)
                    return "OK", item['query'][:40]
                except Exception as e:
                    return f"ERR: {str(e)[:100]}\n{traceback.format_exc()[:300]}", item['query'][:40]
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        tasks = [fetch(item) for item in pending]
        for i, coro in enumerate(asyncio.as_completed(tasks)):
            result = await coro
            print(f"  [{i+1}] {result}")
        
        await ctx.close()
        await browser.close()

asyncio.run(main())
