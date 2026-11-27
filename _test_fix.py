"""验证爬虫修复：跑 3 个 URL 看能不能提取到公司"""
import asyncio, os, json, sys
sys.path.insert(0, os.path.dirname(__file__))

# 直接 import 爬虫的 EXTRACT JS
from _v7 import EXTRACT

# 打印看看修复后的 JS
print("=== 修复后的提取 JS ===")
print(EXTRACT[:300])
print("...")

from playwright.async_api import async_playwright

BASE = r"."
with open(os.path.join(BASE, "_global_queue.json"), 'r', encoding='utf-8') as f:
    queue = json.load(f)

test_urls = [q['url'] for q in queue[:3]]

async def test():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=[
            '--no-sandbox','--disable-gpu','--disable-blink-features=AutomationControlled',
        ])
        
        for i, url in enumerate(test_urls):
            ctx = await browser.new_context(user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36', locale='en-US')
            await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
            page = await ctx.new_page()
            
            print(f"\n[{i+1}] {url[:80]}")
            try:
                await page.goto(url, wait_until='domcontentloaded', timeout=20000)
                await page.wait_for_timeout(1500)
                
                # 先查 feed 元素
                has_feed = await page.evaluate("""() => {
                    var f = document.querySelector('[role="feed"]');
                    var r1 = document.querySelector('div[aria-label*="Results"], div[aria-label*="result"], #pane');
                    var r2 = document.body;
                    return {
                        feed: !!f,
                        results_pane: !!r1,
                        page_links: document.querySelectorAll('a[href*="/place/"]').length
                    };
                }""")
                print(f"  Feed: {has_feed}")
                
                # 跑修复后的提取
                companies = await page.evaluate(EXTRACT)
                print(f"  提取公司数: {len(companies)}")
                for c in companies[:3]:
                    print(f"    - {c.get('name','?')[:50]} | phone={c.get('phone','N/A')}")
                    
            except Exception as e:
                print(f"  ERROR: {e}")
            finally:
                await page.close()
                await ctx.close()
        
        await browser.close()

asyncio.run(test())
