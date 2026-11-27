"""诊断脚本 - 逐步测试, 不闪退"""
import sys, os
print("=" * 50)
print("诊断开始")
print(f"Python: {sys.version}")
print(f"dir: {os.getcwd()}")
print("=" * 50)

# Step 1: 基础 import
print("\n[1/5] 基础 import ...")
try:
    import json, csv, re, asyncio, random, time
    print("  OK: 标准库")
except Exception as e:
    print(f"  FAIL: {e}")
    sys.exit(1)

# Step 2: playwright
print("\n[2/5] playwright import ...")
try:
    from playwright.async_api import async_playwright
    print("  OK: playwright")
except Exception as e:
    print(f"  FAIL: {e}")
    sys.exit(1)

# Step 3: 队列文件
print("\n[3/5] 队列文件 ...")
queue_path = r".\_global_queue.json"
if os.path.exists(queue_path):
    with open(queue_path, 'r', encoding='utf-8') as f:
        q = json.load(f)
    print(f"  OK: queue={len(q):,}")
else:
    print("  FAIL: queue not found")
    sys.exit(1)

# Step 4: done 文件
print("\n[4/5] done_urls.log ...")
done_path = r".\_done_urls.log"
try:
    with open(done_path, 'a', encoding='utf-8') as f:
        f.write("https://test.example.com/diag\n")
    os.remove(done_path)
    print("  OK: 可写")
except Exception as e:
    print(f"  FAIL: {e}")
    sys.exit(1)

# Step 5: playwright 浏览器启动 (仅启动, 不访问页面)
print("\n[5/5] playwright 浏览器启动 ...")
async def test_browser():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768})
        page = await ctx.new_page()
        print(f"  OK: browser started, page created")
        await page.goto('about:blank')
        print(f"  OK: about:blank loaded")
        await page.close()
        await browser.close()
        print(f"  OK: browser closed")

try:
    asyncio.run(test_browser())
except Exception as e:
    print(f"  FAIL: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 50)
print("✅ 全部 5 项诊断通过! 爬虫可以正常运行")
print("=" * 50)
input("\n按回车退出...")
