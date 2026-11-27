"""测试 20 个 URL 看真实成功率"""
import asyncio, os, json, sys
sys.path.insert(0, os.path.dirname(__file__))
from _v7 import EXTRACT
from playwright.async_api import async_playwright

BASE = r"."
with open(os.path.join(BASE, "_global_queue.json"), 'r', encoding='utf-8') as f:
    queue = json.load(f)

# 跳过前几个（刚测过），测 20 个
test_urls = [q['url'] for q in queue[10:30]]

async def test():
    ok = 0; empty = 0; err = 0
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--disable-blink-features=AutomationControlled'])
        
        for i, url in enumerate(test_urls):
            ctx = await browser.new_context(user_agent=f'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/{120+i} Safari/537.36', locale='en-US')
            await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
            page = await ctx.new_page()
            
            try:
                await page.goto(url, wait_until='domcontentloaded', timeout=20000)
                await page.wait_for_timeout(1200)
                companies = await page.evaluate(EXTRACT)
                if len(companies) > 0:
                    ok += 1
                    print(f"[{i+1:2d}] ✅ {len(companies):2d} companies | {url.split('/')[-1][:50]}")
                else:
                    empty += 1
                    print(f"[{i+1:2d}] ⚠️ 0 companies   | {url.split('/')[-1][:50]}")
            except Exception as e:
                err += 1
                print(f"[{i+1:2d}] ❌ ERROR: {type(e).__name__}")
            finally:
                await page.close()
                await ctx.close()
                await asyncio.sleep(1)
        
        await browser.close()
    
    total = ok + empty + err
    print(f"\n{'='*50}")
    print(f"Results: {ok}✅ | {empty}⚠️(empty) | {err}❌(error)")
    print(f"Success rate: {ok*100//max(total,1)}%")

asyncio.run(test())
