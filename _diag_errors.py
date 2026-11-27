"""诊断 88% 错误率根因"""
import os, sys, json, asyncio, random
from playwright.async_api import async_playwright

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')
DONE_LOG = os.path.join(BASE, '_done_urls.log')

# 先加载 queue 里前 5 个 pending URL
with open(QUEUE, 'r', encoding='utf-8') as f:
    queue = json.load(f)

# 加载已完成
done = set()
if os.path.exists(DONE_LOG):
    with open(DONE_LOG, 'r', encoding='utf-8', errors='replace') as f:
        for line in f:
            line = line.strip()
            if line: done.add(line)

pending = [q for q in queue if q['url'] not in done]
print(f"Total queue: {len(queue):,}, Done: {len(done):,}, Pending: {len(pending):,}")
print(f"Testing first 5 URLs...\n")

TEST = pending[:5]

async def test_one(item):
    try:
        async with async_playwright() as p:
            ua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36'
            launch_args = ['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled']
            browser = await p.chromium.launch(headless=True, args=launch_args)
            ctx = await browser.new_context(viewport={'width':1280,'height':900}, user_agent=ua, locale='en-US')
            await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
            
            page = await ctx.new_page()
            print(f"  → Going: {item['url'][:80]}...")
            
            try:
                resp = await page.goto(item['url'], wait_until='domcontentloaded', timeout=20000)
                print(f"    goto OK, status={resp.status if resp else 'N/A'}")
            except Exception as e:
                print(f"    goto FAIL: {type(e).__name__}: {str(e)[:100]}")
                return
            
            # 等 place 链接
            try:
                await page.wait_for_selector('a[href*="/place/"]', timeout=5000)
                print(f"    place links found!")
            except Exception as e:
                print(f"    no place links after 5s: {type(e).__name__}: {str(e)[:100]}")
                # 截图看看到底是什么页面
                await page.screenshot(path="_diag_page.png")
                content = await page.content()
                print(f"    page HTML length: {len(content)}")
                print(f"    page title: {await page.title()}")
                # 检查是否被 Google 拦截
                if 'unusual traffic' in content.lower() or 'captcha' in content.lower() or 'verify' in content.lower():
                    print(f"    ❌ GOOGLE BLOCKED (CAPTCHA/VERIFY)")
                if '429' in str(resp.status) or '403' in str(resp.status):
                    print(f"    ❌ HTTP {resp.status} BLOCKED")
            
            await page.close()
            await browser.close()
    except Exception as e:
        print(f"  BROWSER FAIL: {type(e).__name__}: {str(e)[:200]}")

async def main():
    for item in TEST:
        await test_one(item)
        print()

asyncio.run(main())
