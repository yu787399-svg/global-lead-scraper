"""测试 httpx 能否从 Google Maps 纯 HTTP 拿到数据"""
import httpx, re, json, asyncio
from urllib.parse import quote

async def test():
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml',
        'Accept-Language': 'en-US,en;q=0.9',
    }
    
    url = f"https://www.google.com/maps/search/{quote('battery importer Moscow')}"
    print(f"🌐 GET {url}")
    
    async with httpx.AsyncClient(timeout=15, follow_redirects=True, headers=headers) as c:
        r = await c.get(url)
        print(f"✅ Status: {r.status_code} | Length: {len(r.text)} bytes")
        
        # 尝试提取 window.__INITIAL_STATE__ 或 payload 数据
        patterns = [
            r'window\.__INITIAL_STATE__\s*=\s*({.+?});',
            r'"!3d".+?"!4d"',  # lat/lng 模式
            r'window\.pageData\s*=\s*({.+?});',
            r'"payload"[^>]*>(.+?)</script>',
        ]
        
        for p in patterns:
            m = re.search(p, r.text)
            if m:
                print(f"✅ 匹配到 pattern: {p[:30]}...")
                print(f"   预览: {m.group(0)[:200]}")
        
        # 统计 place/result 相关
        place_count = len(re.findall(r'/place/', r.text))
        result_chunks = len(re.findall(r'class="[^"]*section-result[^"]*"', r.text))
        print(f"\n📊 place链接数: {place_count}")
        print(f"📊 section-result数: {result_chunks}")
        
        # 看HTML结构
        if 'section-result' in r.text:
            print("✅ Google Maps 完整页面返回 (有section-result)")
        elif 'gm-style' in r.text:
            print("⚠️ 页面加载但结果可能被JS渲染")
        else:
            print("❌ 可能收到反爬拦截或重定向")
            print(r.text[:500])
        
        # 尝试提取 JSON payload
        json_match = re.search(r'"APII":"([^"]+)"', r.text)
        if json_match:
            print(f"\n✅ 找到 API token")

asyncio.run(test())
