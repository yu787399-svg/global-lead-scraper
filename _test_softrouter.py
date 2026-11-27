"""快速测试软路由网络能不能访问 Google Maps"""
import urllib.request, socket, time

def test(url, timeout=10):
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        resp = urllib.request.urlopen(req, timeout=timeout)
        body = resp.read()[:500].decode('utf-8', errors='replace')
        dt = time.time() - t0
        print(f"✅ {url[:60]}")
        print(f"   HTTP {resp.status} | {dt:.1f}s | {len(body)} bytes")
        return True
    except Exception as e:
        dt = time.time() - t0
        print(f"❌ {url[:60]}")
        print(f"   {str(e)[:80]} | {dt:.1f}s")
        return False

print("=" * 60)
print("🌐 软路由网络测试")
print("=" * 60)

print("\n--- 基础连通 ---")
test("https://www.google.com")
test("https://maps.google.com")
test("https://www.gstatic.com/generate_204")

print("\n--- Google Maps 搜索 (关键!) ---")
test("https://www.google.com/maps/search/battery+supplier+New+York")

print("\n--- DNS 测试 ---")
try:
    ip = socket.gethostbyname('www.google.com')
    print(f"✅ www.google.com → {ip}")
except Exception as e:
    print(f"❌ DNS 失败: {e}")

try:
    ip = socket.gethostbyname('maps.google.com')
    print(f"✅ maps.google.com → {ip}")
except Exception as e:
    print(f"❌ DNS 失败: {e}")

print("\n--- Playwright 小测试 ---")
import subprocess, sys, os
base = r"."

# 写个 2 URL 的小测试
test_py = os.path.join(base, '_quick_test.py')
with open(test_py, 'w') as f:
    f.write("""
import asyncio, sys
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768})
        for i, url in enumerate([
            'https://www.google.com/maps/search/battery+supplier+New+York',
            'https://www.google.com/maps/search/lithium+battery+Tokyo'
        ]):
            page = await ctx.new_page()
            try:
                t0 = __import__('time').time()
                await page.goto(url, wait_until='domcontentloaded', timeout=15000)
                await page.wait_for_timeout(2000)
                title = await page.title()
                body = await page.evaluate('document.body.innerText.length')
                feed = await page.evaluate("document.querySelector('[role=\"feed\"]') ? 'YES' : 'NO'")
                dt = __import__('time').time() - t0
                print(f"  [{i+1}] title={title[:40]} | body={body} | feed={feed} | {dt:.1f}s")
            except Exception as e:
                print(f"  [{i+1}] ERR: {str(e)[:60]}")
            await page.close()
        await ctx.close()
        await browser.close()

asyncio.run(main())
""")

r = subprocess.run([sys.executable, test_py], cwd=base, capture_output=True, text=True, timeout=60)
print(r.stdout[-800:] if r.stdout else "")
if r.stderr:
    print(f"  STDERR: {r.stderr[-300:]}")
