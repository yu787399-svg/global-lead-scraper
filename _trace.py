"""模拟爬虫跑一个 URL，看完整链路哪里卡了"""
import os, sys, json, csv, time, re
from datetime import datetime
import asyncio

BASE = r"."
sys.path.insert(0, BASE)

# 直接 import 爬虫
import importlib.util
spec = importlib.util.spec_from_file_location("v7", os.path.join(BASE, "_v7.py"))
v7 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v7)

# 测 URL 1
test_url = "https://www.google.com/maps/search/electric%20vehicle%20importer%20New%20York"
test_item = {'url': test_url, 'country': 'United_States', 'city': 'New York', 'query': 'electric vehicle importer New York'}

print(f"测试 URL: {test_url}")
print(f"EXTRACT JS 前 200 字符: {v7.EXTRACT[:200]}")
print()

async def test_run():
    from playwright.async_api import async_playwright
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=[
            '--no-sandbox','--disable-gpu','--disable-blink-features=AutomationControlled',
        ])
        ctx = await browser.new_context(user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131', locale='en-US')
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        
        page = await ctx.new_page()
        print("1. 打开页面...")
        await page.goto(test_url, wait_until='domcontentloaded', timeout=20000)
        await page.wait_for_timeout(1500)
        
        print("2. 执行 EXTRACT JS...")
        companies = await page.evaluate(v7.EXTRACT)
        print(f"   提取到 {len(companies)} 个公司")
        
        if companies:
            print("\n3. 前 5 个公司原始数据:")
            for i, c in enumerate(companies[:5]):
                print(f"   [{i}] name={c.get('name','?')[:40]}")
                print(f"       phone={c.get('phone','?')[:30]}")
                print(f"       category={c.get('category','?')[:30]}")
                print(f"       address={c.get('address','?')[:50]}")
                
                # 跑 is_relevant 检查
                ok, kw = v7.is_relevant(c.get('name',''), c.get('category',''), c.get('address',''), test_item['query'])
                print(f"       is_relevant={ok}, kw={kw}")
        else:
            print("   ❌ 0 companies! 看看 DOM 结构...")
            dom_info = await page.evaluate("""() => {
                var feed = document.querySelector('[role="feed"]');
                var all_links = document.querySelectorAll('a[href*="/place/"]');
                return {hasFeed: !!feed, placeLinks: all_links.length};
            }""")
            print(f"   feed={dom_info['hasFeed']}, place_links={dom_info['placeLinks']}")
        
        print(f"\n4. 调用 save_one...")
        saved, rej = v7.save_one(test_item['country'], test_item['city'], test_item['query'], companies)
        print(f"   返回: saved={saved}, rej={rej}")
        
        # 验证文件
        csvp = os.path.join(BASE, 'United_States', 'United_States_energy.csv')
        if os.path.exists(csvp):
            with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
                lines = sum(1 for _ in f) - 1
            mtime = os.path.getmtime(csvp)
            print(f"\n5. CSV 文件: {lines:,} 行 | 最后修改: {time.strftime('%H:%M:%S', time.localtime(mtime))}")
        
        await page.close()
        await ctx.close()
        await browser.close()

asyncio.run(test_run())
