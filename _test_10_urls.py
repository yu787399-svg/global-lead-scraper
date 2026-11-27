"""快速测试: 10 个 Google Maps URL + 代理 + 实际提取量"""
import os, sys, json, asyncio, time
from collections import Counter

BASE = r"."

# 代理配置 (刚才配的 VLESS)
PROXY = "socks5://127.0.0.1:1080"  # V2RayN 默认 socks5 端口

# 先检查代理是否可用
print("🔍 检查本地代理...")
import socket
try:
    s = socket.create_connection(('127.0.0.1', 1080), timeout=3)
    s.close()
    print(f"   ✅ 代理 {PROXY} 可达")
except:
    print(f"   ⚠️  代理 {PROXY} 不可达 (请先启动 V2RayN/Clash)")
    PROXY = None

# 加载队列
with open(os.path.join(BASE, '_global_queue.json'), 'r', encoding='utf-8') as f:
    queue = json.load(f)

# 取前 10 个 pending
pending = [q for q in queue if q.get('status') != 'done'][:10]
print(f"\n📦 测试 {len(pending)} 个 URL")
for q in pending[:3]:
    print(f"   {q['country']:15s} | {q['city']:15s} | {q['query'][:50]}")

# 检查 playwright
try:
    from playwright.async_api import async_playwright
    print("\n✅ playwright OK")
except ImportError:
    print("\n❌ pip install playwright && playwright install chromium")
    sys.exit(1)

EXTRACT_JS = """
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
        var lower = (name + ' ' + text).toLowerCase();
        // 简单过滤
        var exclude = ['restaurant','cafe','hotel','bar','hospital','clinic','school','university','bank','real estate','lawyer','gym','church','beauty','pet shop'];
        var ex = false;
        for (var x of exclude) if (lower.indexOf(x)>=0) { ex=true; break; }
        if (ex) continue;
        seen.add(name.substring(0,30).toLowerCase());
        results.push({
            name: name.substring(0,100),
            text: text.substring(0,200),
        });
    }
    return results;
}
"""

async def run_test():
    LAUNCH = [
        '--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage',
        '--disable-gpu','--disable-extensions','--no-first-run','--disable-background-networking',
        '--media-cache-size=209715200','--disk-cache-size=2147483648',
        '--disk-cache-dir=' + os.path.join(BASE, '_chrome_cache'),
    ]
    
    proxy_arg = {'server': PROXY} if PROXY else None
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=LAUNCH, proxy=proxy_arg)
        ctx = await browser.new_context(
            viewport={'width': 1024, 'height': 768},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        )
        
        BLOCKED = 'png,jpg,jpeg,gif,webp,svg,woff,woff2,mp4,webm,mp3'
        await ctx.route(f'**/*.{{{BLOCKED}}}', lambda r: r.abort())
        
        total_biz = 0
        start = time.time()
        
        for i, q in enumerate(pending):
            page = None
            try:
                page = await ctx.new_page()
                t0 = time.time()
                await page.goto(q['url'], wait_until='domcontentloaded', timeout=15000)
                await page.wait_for_timeout(1500)
                # 滚动 2 次
                for _ in range(2):
                    try:
                        await page.evaluate("var f=document.querySelector('[role=\"feed\"]'); if(f)f.scrollTop=f.scrollHeight;")
                        await page.wait_for_timeout(100)
                    except: pass
                
                biz = await page.evaluate(EXTRACT_JS)
                dt = time.time() - t0
                total_biz += len(biz)
                print(f"  [{i+1}/10] +{len(biz):3d} 家 | {dt:.1f}s | {q['query'][:50]}")
                
            except Exception as e:
                print(f"  [{i+1}/10] ❌ {str(e)[:60]}")
            finally:
                if page: 
                    try: await page.close()
                    except: pass
        
        await ctx.close()
        await browser.close()
    
    elapsed = time.time() - start
    print(f"\n{'='*60}")
    print(f"📊 测试结果:")
    print(f"   总企业: {total_biz}")
    print(f"   平均: {total_biz/max(len(pending),1):.1f} 家/URL")
    print(f"   耗时: {elapsed:.1f}s ({elapsed/10:.1f}s/URL)")
    print(f"   速度: {len(pending)/elapsed:.2f} URL/s (单浏览器)")
    
    # 推算大规模
    urls_per_sec_single = len(pending)/elapsed
    concurrent = 40
    urls_per_sec = urls_per_sec_single * concurrent * 0.7  # 70% 效率
    remaining_urls = 113457 - 10
    time_needed = remaining_urls / urls_per_sec
    avg_biz = total_biz / max(len(pending), 1)
    total_estimate = int(avg_biz * 113457)
    
    print(f"\n📈 大规模推算 ({concurrent} 并发):")
    print(f"   预计速度: {urls_per_sec:.1f} URL/s")
    print(f"   剩余 {remaining_urls:,} URL → {time_needed/3600:.1f} 小时")
    print(f"   预计总产: ~{total_estimate:,} 企业")
    print(f"   加上现有 79,103 → ~{total_estimate + 79103:,} 总计")

asyncio.run(run_test())
