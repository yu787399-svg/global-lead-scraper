# -*- coding: utf-8 -*-
import asyncio, re
import aiohttp

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml',
    'Accept-Language': 'en-US,en;q=0.9',
}

async def test():
    async with aiohttp.ClientSession(headers=HEADERS) as session:
        # 测试列表页
        url = 'https://www.importinfo.com/companies?letter=a&page=1'
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=25)) as r:
            print(f'status: {r.status}')
            html = await r.text()
            print(f'length: {len(html)}')
        
        # 找公司链接
        links = re.findall(r'href="(/[a-z0-9\-]+)"', html)
        # 过滤导航链接
        company_links = [l for l in links if len(l) > 10 and not l.startswith('/companies')]
        print(f'company links: {len(company_links)}')
        for l in company_links[:10]:
            print(f'  {l}')
        
        # 找表格行
        rows = re.findall(r'<tr[^>]*>(.*?)</tr>', html, re.S)
        print(f'\ntable rows: {len(rows)}')
        if rows:
            # 看第一行数据
            print(rows[1][:300] if len(rows) > 1 else rows[0][:300])
        
        # 找分页
        pages = re.findall(r'page=(\d+)', html)
        print(f'\npages found: {sorted(set(pages))[:10]}')
        
        # 看有没有 "Next" 文字
        if 'Next' in html:
            print('Found Next button')
        if 'next' in html.lower():
            print('Found next text')

asyncio.run(test())
