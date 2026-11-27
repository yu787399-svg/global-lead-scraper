"""跑 20 个 URL，统计：每个提取多少、多少被过滤、被什么关键词过滤"""
import asyncio, json, os, sys
from collections import Counter

BASE = r"."
sys.path.insert(0, BASE)

from playwright.async_api import async_playwright
import importlib.util
spec = importlib.util.spec_from_file_location("v7", os.path.join(BASE, "_v7.py"))
v7 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v7)

with open(os.path.join(BASE, '_global_queue.json'), 'r', encoding='utf-8') as f:
    queue = json.load(f)

# 跳过前 20 个（可能 done_urls 里有）
test = queue[20:40]

# 统计
total_extracted = 0
total_saved = 0
total_rejected = 0
reject_reasons = Counter()
per_url_stats = []

async def main():
    global total_extracted, total_saved, total_rejected
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=[
            '--no-sandbox','--disable-gpu','--disable-blink-features=AutomationControlled',
        ])
        
        ctx = await browser.new_context(user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131', locale='en-US')
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        
        for i, item in enumerate(test):
            page = await ctx.new_page()
            try:
                await page.goto(item['url'], wait_until='domcontentloaded', timeout=20000)
                await page.wait_for_timeout(1200)
                
                companies = await page.evaluate(v7.EXTRACT)
                
                extracted = len(companies)
                saved = 0
                rejected = 0
                
                for biz in companies:
                    ok, kw = v7.is_relevant(biz.get('name',''), biz.get('category',''), biz.get('address',''), item['query'])
                    if ok:
                        saved += 1
                    else:
                        rejected += 1
                        reject_reasons[kw] += 1
                
                total_extracted += extracted
                total_saved += saved
                total_rejected += rejected
                
                query_short = item['query'][:50]
                rate = saved / max(extracted, 1) * 100
                per_url_stats.append((saved, extracted, rejected, query_short))
                
                status = "✅" if saved > 0 else "⚠️"
                print(f"[{i+1:2d}] {status} URL+{saved:>2}/{extracted:>2} | {rate:3.0f}% | {query_short}")
                
            except Exception as e:
                print(f"[{i+1:2d}] ❌ ERR | {type(e).__name__}")
            finally:
                await page.close()
                await asyncio.sleep(1)
        
        await browser.close()
    
    print(f"\n{'='*60}")
    print(f"SUMMARY")
    print(f"{'='*60}")
    print(f"URLs tested:        {len(test)}")
    print(f"Total extracted:    {total_extracted}")
    print(f"Total saved:        {total_saved} ({total_saved*100//max(total_extracted,1)}%)")
    print(f"Total rejected:     {total_rejected}")
    print(f"Avg per URL:        {total_extracted/len(test):.1f} extracted → {total_saved/len(test):.1f} saved")
    
    print(f"\nReject reasons (TOP 10):")
    for reason, count in reject_reasons.most_common(10):
        print(f"  {count:>4} | {reason}")

asyncio.run(main())
