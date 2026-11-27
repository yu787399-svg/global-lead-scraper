"""最终对比: v9 vs 压缩 EXTRACT"""
import os, sys, json, re, time, asyncio, random
from datetime import datetime
from playwright.async_api import async_playwright

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')

with open(QUEUE, 'r', encoding='utf-8') as f:
    q = json.load(f)
pending = [x for x in q if x.get('status')!='done' and x.get('country','') not in {'China','China_Import'}][:50]

# 版本 A: 长格式化 EXTRACT (v9 版)
EXTRACT_A = """
() => {
    var feed = document.querySelector('[role="feed"]');
    if (!feed) return [];
    var seen = new Set();
    var results = [];
    var items = feed.querySelectorAll('a[href*="/place/"]');
    var exclude = ['restaurant','cafe','hotel','bar','hospital','clinic','doctor','school','university','bank','real estate','lawyer','gym','church','government','charging station','charger','ev charging','pet','beauty','spa','salon'];
    for (var i = 0; i < items.length && results.length < 40; i++) {
        var a = items[i];
        var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
        if (!name || seen.has(name.substring(0,30).toLowerCase())) continue;
        var card = a.closest('article') || a.parentElement || a;
        var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim();
        var lower = (name + ' ' + text).toLowerCase();
        var ex = false;
        for (var x of exclude) if (lower.indexOf(x)>=0) { ex=true; break; }
        if (ex) continue;
        seen.add(name.substring(0,30).toLowerCase());
        results.push({name: name.replace(/\\s*[\\(（].*$/,'').trim().substring(0,150), address: text.substring(0,200)});
    }
    return results;
}
"""

# 版本 B: 压缩 EXTRACT
EXTRACT_B = """() => {var f=document.querySelector('[role="feed"]'); if(!f)return[];var s=new Set();var r=[];var items=f.querySelectorAll('a[href*="/place/"]');for(var i=0;i<items.length&&r.length<40;i++){var a=items[i];var n=(a.getAttribute('aria-label')||a.innerText||'').trim();if(!n||s.has(n.substring(0,30).toLowerCase()))continue;s.add(n.substring(0,30).toLowerCase());r.push(n.substring(0,100));}return r;}"""

async def test_version(label, extract_js):
    print(f"\n{'='*60}")
    print(f"🧪 测试 {label}")
    print(f"{'='*60}")
    total = 0
    start = time.time()
    sem = asyncio.Semaphore(15)
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768}, user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36')
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3}', lambda r: r.abort())
        
        async def fetch(item):
            nonlocal total
            async with sem:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=15000)
                    await page.wait_for_timeout(1500)
                    biz = await page.evaluate(extract_js)
                    total += len(biz)
                    if random.random() < 0.1:
                        print(f"     +{len(biz)} | {item['query'][:40]}")
                except Exception as e:
                    print(f"     ERR: {str(e)[:100]}")
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        for bi in range(0, len(pending), 10):
            batch = pending[bi:bi+10]
            tasks = [fetch(item) for item in batch]
            await asyncio.gather(*tasks)
            await asyncio.sleep(1)
        
        await ctx.close()
        await browser.close()
    
    elapsed = time.time() - start
    print(f"\n📊 {label}: +{total} 企业 | {elapsed:.0f}s | {total/max(len(pending),1):.1f} 企业/URL")

async def main():
    await test_version("A: 格式化 EXTRACT (v9)", EXTRACT_A)
    await test_version("B: 压缩 EXTRACT", EXTRACT_B)

asyncio.run(main())
