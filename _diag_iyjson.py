# -*- coding: utf-8 -*-
"""盘点 IY 公司页 JSON 键 + UK API 年份参数"""
import asyncio, os, re, json
from urllib.parse import quote
from playwright.async_api import async_playwright

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright'))

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=True, args=['--no-sandbox'])
        ctx = await b.new_context(locale='en-US',
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                       '(KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36')
        page = await ctx.new_page()
        await page.goto('https://www.importyeti.com/company/lithium-battery-store', timeout=30000)
        await asyncio.sleep(6)
        html = await page.content()
        # 所有形如 "key": 的字段名, 过滤含 address/web/phone/email/company/name/city/state/postal
        keys = sorted(set(re.findall(r'"([A-Za-z_][A-Za-z0-9_ ]{2,40})"\s*:', html)))
        interesting = [k for k in keys if re.search(
            r'address|web|site|phone|email|mail|company|name|city|state|postal|zip|country|contact|url|consign|shipper', k, re.I)]
        print('INTERESTING KEYS:', json.dumps(interesting, ensure_ascii=False, indent=1), flush=True)
        # 打印含 website/url 的键值
        for m in re.finditer(r'"([^"]*(?:website|web_site|url|company_address[^"]*)[^"]*)"\s*:\s*"([^"]{0,120})"', html, re.I):
            print(f'  {m.group(1)} = {m.group(2)}', flush=True)
        await b.close()

asyncio.run(main())
