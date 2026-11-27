"""对比测试: 前 50 URL vs 5 万 URL 切片的前 50"""
import os, sys, json, asyncio, random, traceback
from playwright.async_api import async_playwright

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')

with open(QUEUE, 'r', encoding='utf-8') as f:
    q = json.load(f)
pending = [x for x in q if x.get('status')!='done' and x.get('country','') not in {'China','China_Import'}]

# v9 方式切片 (前 50 URL)
slice_size = len(pending) // 4 + 1
v9_urls = pending[0:slice_size][:50]  # slice0 前 50
direct_urls = pending[:50]  # 直接取前 50

print(f"slice0 前 50 URL == 直接前 50? {v9_urls == direct_urls}")
if v9_urls != direct_urls:
    print(f"  slice0[0]: {v9_urls[0]['query']}")
    print(f"  direct[0]: {direct_urls[0]['query']}")

# 都用 v9 的前 50 URL
test_urls = v9_urls
print(f"\n测试 URL 样本:")
for x in test_urls[:3]:
    print(f"  {x['url'][:80]}")

EXTRACT = """() => {var f=document.querySelector('[role="feed"]'); if(!f)return[];var s=new Set();var r=[];var items=f.querySelectorAll('a[href*="/place/"]');for(var i=0;i<items.length&&r.length<40;i++){var a=items[i];var n=(a.getAttribute('aria-label')||a.innerText||'').trim();if(!n||s.has(n.substring(0,30).toLowerCase()))continue;s.add(n.substring(0,30).toLowerCase());r.push(n.substring(0,100));}return r;}"""

async def main():
    sem = asyncio.Semaphore(15)
    err_list = []
    ok_count = 0
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768}, user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36')
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3}', lambda r: r.abort())
        
        async def fetch(item):
            async with sem:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=15000)
                    await page.wait_for_timeout(1500)
                    biz = await page.evaluate(EXTRACT)
                    return ("OK", len(biz), item['query'])
                except Exception as e:
                    return ("ERR", str(e), traceback.format_exc(), item['query'])
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        for bi in range(0, len(test_urls), 10):
            batch = test_urls[bi:bi+10]
            tasks = [fetch(item) for item in batch]
            results = await asyncio.gather(*tasks)
            
            for r in results:
                if r[0] == "ERR":
                    err_list.append(r)
                    print(f"  ❌ ERR: {r[1][:120]} | {r[3]}")
                else:
                    ok_count += 1
                    print(f"  ✅ +{r[1]} | {r[2][:40]}")
            
            await asyncio.sleep(1)
        
        await ctx.close()
        await browser.close()
    
    print(f"\n✅ OK: {ok_count}/50 | ERR: {len(err_list)}/50")
    if err_list:
        print(f"\n❌ 完整错误 (前 3):")
        for e in err_list[:3]:
            print(f"\n  query: {e[3]}")
            print(f"  msg: {e[1][:200]}")
            print(f"  traceback:\n{e[2][:400]}")

asyncio.run(main())
