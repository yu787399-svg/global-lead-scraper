"""v2 直接测试 - 跑 50 URL 看写入"""
import os, sys, json, csv
sys.path.insert(0, r".")

BASE = r"."

def count_total():
    t = 0
    for d in os.listdir(BASE):
        dp = os.path.join(BASE, d)
        if not os.path.isdir(dp) or d.startswith('_'): continue
        csvp = os.path.join(dp, d + '_energy.csv')
        if not os.path.exists(csvp): continue
        try:
            with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
                t += sum(1 for _ in f) - 1
        except: pass
    return t

before = count_total()
print(f"开始前 CSV: {before:,}")

# 临时改 queue 只留 50 个 URL
with open(os.path.join(BASE, '_global_queue.json')) as f:
    q = json.load(f)
with open(os.path.join(BASE, '_scraped_urls.json')) as f:
    done = set(json.load(f))

exc = {'China', 'China_Import'}
pending = [x for x in q if x.get('country','') not in exc and x['url'] not in done][:50]
print(f"测试: {len(pending)} URL")

# 临时把 queue 改成只有 50 个
with open(os.path.join(BASE, '_global_queue_50test.json'), 'w') as f:
    json.dump(pending, f)

# 手动跑 v2 的核心逻辑
import _crawler_v2 as v2
# 用 50 URL 临时测试

import asyncio, random, re, time
from datetime import datetime
from playwright.async_api import async_playwright

async def test():
    queue = pending
    done_urls = set()
    sem = asyncio.Semaphore(30)
    total_saved = 0
    total_err = 0
    total_done = 0
    start = time.time()
    
    LAUNCH = ['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled']
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=LAUNCH)
        ctx = await browser.new_context(
            viewport={'width':1024,'height':768},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        )
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3}', lambda r: r.abort())
        
        async def fetch(item):
            nonlocal total_saved, total_err, total_done
            async with sem:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=18000)
                    await page.wait_for_timeout(500 + random.randint(0, 300))
                    biz = await page.evaluate(v2.EXTRACT)
                    saved = v2.save_one(item['country'], item['city'], item['query'], biz)
                    total_saved += saved
                    total_done += 1
                    print(f"  ✅ {item['country']}/{item['query'][:25]} → {len(biz)} 家 | 保存 {saved}")
                    await asyncio.sleep(random.uniform(0.1, 0.4))
                except Exception as e:
                    try:
                        if page: await page.close()
                        page = await ctx.new_page()
                        await page.goto(item['url'], wait_until='domcontentloaded', timeout=18000)
                        await page.wait_for_timeout(800)
                        biz = await page.evaluate(v2.EXTRACT)
                        saved = v2.save_one(item['country'], item['city'], item['query'], biz)
                        total_saved += saved
                    except Exception as e2:
                        total_err += 1
                        print(f"  ❌ {item['query'][:25]} → {str(e2)[:60]}")
                    total_done += 1
                    await asyncio.sleep(random.uniform(0.3, 0.8))
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        tasks = [fetch(item) for item in queue]
        await asyncio.gather(*tasks)
        
        await ctx.close()
        await browser.close()
    
    elapsed = time.time() - start
    print(f"\n✅ 完成: +{total_saved} | err={total_err} | {len(queue)/max(elapsed,1):.1f} URL/s")

asyncio.run(test())

after = count_total()
print(f"\n📊 CSV 开始: {before:,} → 结束: {after:,} | 新增: {after - before}")
