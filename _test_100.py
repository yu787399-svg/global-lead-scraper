"""测试稳定并发数"""
import asyncio, time, random
from playwright.async_api import async_playwright

async def worker(context, url, i, results, delay=0):
    page = None
    if delay > 0:
        await asyncio.sleep(random.uniform(0, delay))
    try:
        page = await context.new_page()
        await page.goto(url, wait_until='domcontentloaded', timeout=10000)
        await page.wait_for_timeout(1500)
        feed = await page.query_selector('[role="feed"]')
        cnt = await feed.evaluate("el => el.querySelectorAll('a[href*=\"/place/\"]').length") if feed else 0
        results.append((i, cnt, True))
    except Exception as e:
        results.append((i, 0, False, str(e)[:80]))
    finally:
        if page:
            try: await page.close()
            except: pass

async def run_pool(pw, n_pages, url, label):
    browser = await pw.chromium.launch(
        headless=True,
        args=['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage',
              '--disable-gpu','--disable-extensions','--no-first-run','--no-default-browser-check']
    )
    ctx = await browser.new_context(viewport={'width':1280,'height':800})
    await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,ico}', lambda r: r.abort())
    
    results = []
    tasks = [worker(ctx, url, i, results, delay=0.5) for i in range(n_pages)]
    await asyncio.gather(*tasks)
    
    await ctx.close()
    await browser.close()
    return results

async def test_config(label, n_browsers, n_pages, url):
    print(f"\n{'='*60}")
    print(f"🧪 测试 {label}: {n_browsers}浏览器 × {n_pages}page = {n_browsers*n_pages}并发")
    t0 = time.time()
    
    async with async_playwright() as pw:
        if n_browsers == 1:
            all_r = await run_pool(pw, n_pages, url, label)
        else:
            pools = await asyncio.gather(*[run_pool(pw, n_pages, url, f"{label}-{i}") for i in range(n_browsers)])
            all_r = []
            for p in pools: all_r.extend(p)
    
    elapsed = time.time() - t0
    done = [r for r in all_r if r[2]]
    failed = [r for r in all_r if not r[2]]
    total_places = sum(r[1] for r in done)
    
    # 统计失败原因
    from collections import Counter
    fail_reasons = Counter(r[3].split(':')[0] if len(r)>3 else 'unknown' for r in failed)
    
    print(f"   成功: {len(done)}/{len(all_r)} ({len(done)/len(all_r)*100:.0f}%) | 失败: {len(failed)}")
    print(f"   平均place: {total_places/max(len(done),1):.1f} | {len(all_r)/elapsed:.1f} req/s | {elapsed:.0f}s")
    if fail_reasons:
        print(f"   失败原因: {dict(fail_reasons.most_common(5))}")
    return len(done)/len(all_r)

async def main():
    url = 'https://www.google.com/maps/search/battery+import+Berlin'
    
    await test_config("1×30", 1, 30, url)
    await test_config("1×50", 1, 50, url)
    await test_config("2×25=50", 2, 25, url)
    await test_config("2×30=60", 2, 30, url)
    await test_config("2×40=80", 2, 40, url)
    await test_config("2×50=100", 2, 50, url)

asyncio.run(main())
