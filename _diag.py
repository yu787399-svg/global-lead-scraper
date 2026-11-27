"""
错误诊断：跑 10 个 URL 看具体是什么错误
然后用不同 UA 重试看能不能解
"""
import asyncio, random, re, os, json
from playwright.async_api import async_playwright

BASE = r"."
QUEUE = os.path.join(BASE, "_global_queue.json")

with open(QUEUE, 'r', encoding='utf-8') as f:
    queue = json.load(f)

# 选前 10 个 URL
test_urls = [q['url'] for q in queue[:10]]
print(f"Testing 10 URLs...")

UAS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
]

async def test_all():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=[
            '--no-sandbox','--disable-gpu','--disable-blink-features=AutomationControlled',
            '--disable-infobars','--window-size=1280,900',
        ])
        
        for i, url in enumerate(test_urls):
            ua = UAS[i % len(UAS)]
            ctx = await browser.new_context(user_agent=ua, locale='en-US', viewport={'width':1280,'height':900})
            await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
            
            page = await ctx.new_page()
            try:
                resp = await page.goto(url, wait_until='domcontentloaded', timeout=20000)
                await page.wait_for_timeout(1000)
                
                status = resp.status if resp else 'no response'
                final_url = page.url[:80]
                title = await page.title()
                content = await page.content()
                
                has_feed = 'role="feed"' in content[:50000]
                has_captcha = 'captcha' in content.lower()[:10000] or 'unusual traffic' in content.lower()[:10000] or 'verify' in content.lower()[:10000]
                company_count = content.count('/place/')
                
                print(f"\n[{i+1}/10] Status: {status} | UA: {ua[:50]}")
                print(f"  Title: {title[:60]}")
                print(f"  Final URL: {final_url}")
                print(f"  Content length: {len(content):,}")
                print(f"  Has feed: {has_feed} | Has captcha: {has_captcha}")
                print(f"  Company links (/place/): {company_count}")
                
            except Exception as e:
                print(f"\n[{i+1}/10] ERROR: {type(e).__name__}: {str(e)[:100]}")
            finally:
                await page.close()
                await ctx.close()
                await asyncio.sleep(random.uniform(1, 3))
        
        await browser.close()

asyncio.run(test_all())
