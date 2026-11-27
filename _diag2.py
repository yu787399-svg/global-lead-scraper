"""诊断：直接跑 5 个 URL，看 Google 到底返回什么"""
import asyncio, json, os, sys
sys.path.insert(0, r".")

from playwright.async_api import async_playwright

QUEUE = r".\_global_queue.json"
with open(QUEUE, 'r', encoding='utf-8') as f:
    queue = json.load(f)

# 取前 5 个
test = [q['url'] for q in queue[:5]]

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=[
            '--no-sandbox','--disable-gpu','--disable-blink-features=AutomationControlled',
            '--no-first-run','--disable-infobars','--window-size=1280,900',
        ])
        
        UAS = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
        ]
        
        for i, url in enumerate(test):
            ua = UAS[i % len(UAS)]
            ctx = await browser.new_context(user_agent=ua, locale='en-US', viewport={'width':1280,'height':900})
            await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
            page = await ctx.new_page()
            
            print(f"\n{'='*60}")
            print(f"[{i+1}] {url}")
            print(f"UA: {ua[:60]}")
            
            try:
                resp = await page.goto(url, wait_until='domcontentloaded', timeout=20000)
                await page.wait_for_timeout(2000)
                
                status = resp.status if resp else 'NO RESPONSE'
                title = await page.title()
                final = page.url
                
                # 查 DOM
                info = await page.evaluate("""() => {
                    var feed = document.querySelector('[role="feed"]');
                    var all_links = document.querySelectorAll('a[href*="/place/"]');
                    var body_text = document.body.innerText || '';
                    var has_captcha = body_text.toLowerCase().includes('captcha') || 
                                     body_text.toLowerCase().includes('unusual traffic') ||
                                     body_text.toLowerCase().includes('verify you');
                    var has_results = body_text.includes('Results for') || 
                                      body_text.toLowerCase().includes('places');
                    return {
                        status: performance.getEntriesByType('navigation')[0]?.responseStatus || '?',
                        title: document.title,
                        contentLen: document.documentElement.innerHTML.length,
                        bodyTextLen: body_text.length,
                        hasFeed: !!feed,
                        placeLinks: all_links.length,
                        hasCaptcha: has_captcha,
                        bodyPreview: body_text.substring(0, 500)
                    };
                }""")
                
                print(f"Status: {status}")
                print(f"Title: {title}")
                print(f"Final: {final[:80]}")
                print(f"HTML size: {info['contentLen']:,} | Body text: {info['bodyTextLen']:,} chars")
                print(f"feed: {info['hasFeed']} | place links: {info['placeLinks']}")
                print(f"hasCaptcha: {info['hasCaptcha']}")
                print(f"Body preview: {info['bodyPreview'][:300]}")
                
            except Exception as e:
                print(f"ERROR: {type(e).__name__}: {str(e)[:200]}")
            
            await page.close()
            await ctx.close()
            await asyncio.sleep(2)
        
        await browser.close()

asyncio.run(main())
