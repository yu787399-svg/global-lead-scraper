"""找出 v9 多进程错误 - 跑一个 slice 前 50 URL, 打印错误"""
import os, sys, json, re, time, asyncio, csv, random, traceback
from datetime import datetime
from playwright.async_api import async_playwright

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')

with open(QUEUE, 'r', encoding='utf-8') as f:
    q = json.load(f)
pending = [x for x in q if x.get('status')!='done' and x.get('country','') not in {'China','China_Import'}][:50]

EXTRACT = """() => {var f=document.querySelector('[role="feed"]'); if(!f)return[];var s=new Set();var r=[];var items=f.querySelectorAll('a[href*="/place/"]');for(var i=0;i<items.length&&r.length<40;i++){var a=items[i];var n=(a.getAttribute('aria-label')||a.innerText||'').trim();if(!n||s.has(n.substring(0,30).toLowerCase()))continue;s.add(n.substring(0,30).toLowerCase());r.push(n.substring(0,100));}return r;}"""

async def main():
    sem = asyncio.Semaphore(15)
    err_samples = []
    ok = 0
    start = time.time()
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768}, user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36')
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3}', lambda r: r.abort())
        
        async def fetch(item):
            nonlocal ok
            async with sem:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=15000)
                    await page.wait_for_timeout(1500)
                    biz = await page.evaluate(EXTRACT)
                    ok += len(biz)
                    return "OK", len(biz), item['query'][:30]
                except Exception as e:
                    return "ERR", str(e)[:150], traceback.format_exc()[:300]
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        # 分批
        for bi in range(0, len(pending), 10):
            batch = pending[bi:bi+10]
            tasks = [fetch(item) for item in batch]
            results = await asyncio.gather(*tasks)
            
            for r in results:
                if r[0] == "ERR" and len(err_samples) < 3:
                    err_samples.append(r)
                    print(f"  ❌ {r[2]}")
                    print(f"     {r[1]}")
                elif r[0] == "OK":
                    print(f"  ✅ +{r[1]} | {r[2]}")
            
            await asyncio.sleep(1)
        
        await ctx.close()
        await browser.close()
    
    elapsed = time.time() - start
    print(f"\n✅ 完成! +{ok} | {elapsed:.0f}s | {len(pending)/max(elapsed,1):.1f} URL/s")
    
    if err_samples:
        print(f"\n❌ 错误样本:")
        for s in err_samples:
            print(f"\n---\n{s[2]}")
            print(s[1])

asyncio.run(main())
