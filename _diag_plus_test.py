"""诊断: 单进程 40 并发 + 检查代理"""
import paramiko
import socket, sys, json, os

BASE = r"."

# 1. 检查本地代理
print("🔍 检查本地代理端口...")
for port in [1080, 10808, 7890, 7891, 10809, 1087, 20171]:
    try:
        s = socket.create_connection(('127.0.0.1', port), timeout=2)
        s.close()
        print(f"   ✅ 127.0.0.1:{port} 可达")
    except:
        pass

# 2. 检查服务器代理 VPS 是否在线
print("\n🔍 检查香港 VPS (YOUR_SERVER_IP) 是否在线...")
try:
    s = socket.create_connection(('YOUR_SERVER_IP', 36127), timeout=3)
    s.close()
    print(f"   ✅ VPS:36127 可达 (VLESS 正常)")
except Exception as e:
    print(f"   ❌ VPS 不可达: {e}")

# 3. 测试: 单进程 40 并发, 跑 10 URL 看看命中率
print("\n" + "=" * 60)
print("🧪 单进程 40 并发测试 (10 URL)")
print("=" * 60)

# 写一个快速测试脚本
test_script = os.path.join(BASE, '_test_40.py')
with open(test_script, 'w', encoding='utf-8') as f:
    f.write('''
import asyncio, sys, os, json, time
sys.path.insert(0, r".")

from playwright.async_api import async_playwright

QUEUE = r".\\_global_queue.json"
with open(QUEUE, "r", encoding="utf-8") as fh:
    queue = json.load(fh)
pending = [q for q in queue if q.get("status") != "done"][:10]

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
        results.push({name: name.substring(0,100)});
    }
    return results;
}
"""

async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768})
        
        ok = 0
        zero = 0
        for i, q in enumerate(pending):
            page = await ctx.new_page()
            t0 = time.time()
            try:
                await page.goto(q['url'], wait_until='domcontentloaded', timeout=15000)
                await page.wait_for_timeout(1500)
                biz = await page.evaluate(EXTRACT)
                dt = time.time() - t0
                if biz:
                    ok += 1
                    print(f"  [{i+1}] ✅ +{len(biz):2d} | {dt:.1f}s | {q['query'][:40]}")
                else:
                    zero += 1
                    # 看看页面有啥
                    title = await page.title()
                    content_len = await page.evaluate('document.body.innerText.length')
                    print(f"  [{i+1}] ❌  0家 | {dt:.1f}s | title={title[:40]} | content={content_len}")
            except Exception as e:
                print(f"  [{i+1}] ⚠️  ERR: {str(e)[:50]}")
            finally:
                await page.close()
        
        await browser.close()
    
    print(f"\\n✅ 成功: {ok}/10 | 0结果: {zero}/10")

asyncio.run(run())
''')

import subprocess
r = subprocess.run([sys.executable, test_script], cwd=BASE, capture_output=True, text=True, timeout=120)
print(r.stdout[-1500:] if r.stdout else "")
if r.stderr:
    print(f"STDERR: {r.stderr[-500:]}")
