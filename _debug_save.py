"""v2 debug - 加 print 看 save_one 返回"""
import sys, os
sys.path.insert(0, r".")

# monkey-patch save_one
import _crawler_v2 as v2

orig_save = v2.save_one
def debug_save(country, city, query, businesses):
    r = orig_save(country, city, query, businesses)
    if r > 0:
        print(f"  💾 save_one({country}/{query[:30]}) = {r}")
    return r
v2.save_one = debug_save

# 临时改 queue 只留 10 URL
import json, asyncio
with open(os.path.join(v2.BASE, '_global_queue.json')) as f:
    q = json.load(f)
with open(os.path.join(v2.BASE, '_scraped_urls.json')) as f:
    done = set(json.load(f))

exc = {'China', 'China_Import'}
# 找 Germany 或 US
test = [x for x in q if x.get('country') in {'Germany','United_States'} and x['url'] not in done][:10]
print(f"测试 {len(test)} URL")
for t in test:
    print(f"  {t['country']}/{t['query'][:40]}")

# 改 run_worker 直接跑 10 个
async def test_run():
    # 直接复用 v2 的 run_worker 但只跑 test URL
    pass

# 手动复现
import random, re, csv, time
from datetime import datetime
from playwright.async_api import async_playwright

async def main():
    sem = asyncio.Semaphore(10)
    total_saved = 0
    total_err = 0
    LAUNCH = ['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled']
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=LAUNCH)
        ctx = await browser.new_context(viewport={'width':1024,'height':768}, user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36')
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3}', lambda r: r.abort())
        
        async def fetch(item):
            nonlocal total_saved, total_err
            async with sem:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=18000)
                    await page.wait_for_timeout(500 + random.randint(0, 300))
                    biz = await page.evaluate(v2.EXTRACT)
                    added = v2.save_one(item['country'], item['city'], item['query'], biz)
                    total_saved += added
                    print(f"  ✅ {item['query'][:35]} → {len(biz)} 家 | save_one={added} | total={total_saved}")
                    await asyncio.sleep(random.uniform(0.1, 0.4))
                except Exception as e:
                    try:
                        if page: await page.close()
                        page = await ctx.new_page()
                        await page.goto(item['url'], wait_until='domcontentloaded', timeout=18000)
                        await page.wait_for_timeout(800)
                        biz = await page.evaluate(v2.EXTRACT)
                        added = v2.save_one(item['country'], item['city'], item['query'], biz)
                        total_saved += added
                    except Exception as e2:
                        total_err += 1
                        print(f"  ❌ {item['query'][:35]} → {str(e2)[:60]}")
                    await asyncio.sleep(random.uniform(0.3, 0.8))
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        tasks = [fetch(item) for item in test]
        await asyncio.gather(*tasks)
        await ctx.close()
        await browser.close()
    
    print(f"\n✅ total_saved={total_saved} | err={total_err}")

before = 0
import os
csvp = os.path.join(v2.BASE, 'Germany', 'Germany_energy.csv')
if os.path.exists(csvp):
    with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
        before = sum(1 for _ in f) - 1

print(f"\nGermany CSV before: {before}")
asyncio.run(main())

after = 0
if os.path.exists(csvp):
    with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
        after = sum(1 for _ in f) - 1
print(f"Germany CSV after: {after} | 新增: {after - before}")
