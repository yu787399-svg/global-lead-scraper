"""快速 20 URL 验证"""
import os, sys
sys.argv = ['']  # 清空, 防止 v5 误解析

# 跑 20 URL 测试
import json, asyncio, re, time, csv, random
from datetime import datetime
from playwright.async_api import async_playwright

BASE = r"."
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')

with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
    queue = json.load(f)
test_urls = [q for q in queue if q.get('status') != 'done'][:20]

print(f"🧪 快速测试 {len(test_urls)} URL (软路由模式)")
print(f"{'='*60}")

EXTRACT = """
() => {
    var feed = document.querySelector('[role="feed"]');
    if (!feed) return [];
    var seen = new Set();
    var results = [];
    var items = feed.querySelectorAll('a[href*="/place/"]');
    for (var i = 0; i < items.length && results.length < 30; i++) {
        var a = items[i];
        var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
        if (!name || seen.has(name.substring(0,30).toLowerCase())) continue;
        var card = a.closest('article') || a.parentElement || a;
        var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim();
        seen.add(name.substring(0,30).toLowerCase());
        results.push({name: name.substring(0,80), address: text.substring(0,150)});
    }
    return results;
}
"""

async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768}, user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36')
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        
        total_biz = 0
        zero = 0
        captcha = 0
        t0 = time.time()
        
        for i, q in enumerate(test_urls):
            page = await ctx.new_page()
            try:
                t1 = time.time()
                await page.goto(q['url'], wait_until='domcontentloaded', timeout=15000)
                await page.wait_for_timeout(1500)
                
                cap = await page.evaluate("() {var b=document.body.innerText.toLowerCase(); return b.indexOf('unusual traffic')>=0 || b.indexOf('recaptcha')>=0;}")
                if cap:
                    captcha += 1
                    print(f"  [{i+1}] ⚠️ 验证页 | {q['query'][:40]}")
                else:
                    biz = await page.evaluate(EXTRACT)
                    dt = time.time() - t1
                    if biz:
                        total_biz += len(biz)
                        print(f"  [{i+1}] ✅ +{len(biz):2d}家 | {dt:.1f}s | {q['query'][:40]}")
                    else:
                        zero += 1
                        print(f"  [{i+1}] ❌  0家 | {dt:.1f}s | {q['query'][:40]}")
            except Exception as e:
                print(f"  [{i+1}] ERR: {str(e)[:50]}")
            await page.close()
        
        await ctx.close()
        await browser.close()
    
    elapsed = time.time() - t0
    print(f"\n{'='*60}")
    print(f"📊 结果:")
    print(f"   成功提取: +{total_biz} 家")
    print(f"   0结果: {zero}/20")
    print(f"   验证页: {captcha}/20")
    print(f"   平均: {total_biz/20:.1f} 家/URL")
    print(f"   耗时: {elapsed:.0f}s ({elapsed/20:.1f}s/URL)")
    print(f"{'='*60}")

asyncio.run(run())
