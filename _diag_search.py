# -*- coding: utf-8 -*-
"""诊断 Google 搜索页真实返回 + 测试 headful/Bing 方案"""
import asyncio, os, re, sys
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA',''),'ms-playwright'))

async def test_engine(browser, name, url, consent_click=None):
    ctx = await browser.new_context(
        viewport={'width':1200,'height':900}, locale='en-US',
        user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                   '(KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36')
    page = await ctx.new_page()
    try:
        await page.goto(url, wait_until='domcontentloaded', timeout=20000)
        await page.wait_for_timeout(2000)
        title = await page.title()
        url_now = page.url
        body = (await page.locator('body').inner_text(timeout=5000))[:600]
        n_h3 = await page.locator('h3').count()
        print(f"\n{'='*55}\n[{name}] title={title!r}\n final_url={url_now[:90]}\n h3数量={n_h3}")
        print(f" body前300: {body[:300]}")
        # h3链接样本
        if n_h3:
            hrefs = await page.eval_on_selector_all('h3', """els => els.slice(0,5).map(h => {
                let a=h.closest('a'); return a ? a.href : '';})""")
            for h in hrefs: print(f"   -> {h[:90]}")
        await page.screenshot(path=f'.\\_diag_{name}.png')
    except Exception as e:
        print(f"[{name}] 异常: {e}")
    finally:
        await ctx.close()

async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        # 1) headful Google
        print("启动 headful Chromium (非无头, 反检测更强)...")
        browser = await p.chromium.launch(headless=False,
            args=['--no-sandbox','--disable-blink-features=AutomationControlled'])
        await test_engine(browser, 'google_headful',
            'https://www.google.com/search?q=%22Nordic+Batteries+AS%22&num=10&hl=en')
        await test_engine(browser, 'bing',
            'https://www.bing.com/search?q=%22Nordic+Batteries+AS%22+official+website&setlang=en')
        await test_engine(browser, 'ddg',
            'https://html.duckduckgo.com/html/?q=%22Nordic+Batteries+AS%22+official+website')
        await browser.close()

asyncio.run(main())
