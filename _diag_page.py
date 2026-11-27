"""诊断: 单 URL 慢跑, dump 页面内容"""
import asyncio, json, os
from playwright.async_api import async_playwright

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')

with open(QUEUE, 'r', encoding='utf-8') as f:
    q = json.load(f)
# 取第一个非 China 的
pending = [x for x in q if x.get('status')!='done' and x.get('country','') not in {'China','China_Import'}]
test = pending[0]
print(f"测试: {test['country']} | {test['city']} | {test['query']}")
print(f"URL: {test['url']}")

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, args=['--no-sandbox','--disable-gpu','--no-first-run'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768}, user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36')
        page = await ctx.new_page()
        print("\n打开页面...")
        await page.goto(test['url'], wait_until='networkidle', timeout=30000)
        print("等 3 秒让结果加载...")
        await page.wait_for_timeout(3000)
        
        title = await page.title()
        body_len = await page.evaluate('document.body.innerText.length')
        has_feed = await page.evaluate("!!document.querySelector('[role=\"feed\"]')")
        places_count = await page.evaluate("document.querySelectorAll('a[href*=\"/place/\"]').length")
        first_500 = await page.evaluate('document.body.innerText.substring(0,500)')
        
        print(f"\n=== 诊断结果 ===")
        print(f"Title: {title}")
        print(f"Body 长度: {body_len}")
        print(f"有 feed: {has_feed}")
        print(f"/place/ 链接数: {places_count}")
        print(f"\n前 500 字符:")
        print(first_500)
        
        # 等用户看
        print("\n浏览器保持打开 15 秒供你查看...")
        await page.wait_for_timeout(15000)
        await ctx.close()
        await browser.close()

asyncio.run(main())
