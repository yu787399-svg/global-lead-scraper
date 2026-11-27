"""直接测试: save_one 去重是不是把东西过滤没了"""
import os, sys, json, re, time, asyncio, csv, random
from datetime import datetime
from playwright.async_api import async_playwright

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')

with open(QUEUE, 'r', encoding='utf-8') as f:
    q = json.load(f)
pending = [x for x in q if x.get('status')!='done' and x.get('country','') not in {'China','China_Import'}][:50]

EXTRACT = """
() => {
    var feed = document.querySelector('[role="feed"]');
    if (!feed) return [];
    var seen = new Set();
    var results = [];
    var items = feed.querySelectorAll('a[href*="/place/"]');
    var exclude = ['restaurant','cafe','hotel','bar','hospital','clinic','doctor','school','university','bank','real estate','lawyer','gym','church','government','charging station','charger','ev charging','pet','beauty','spa','salon'];
    for (var i = 0; i < items.length && results.length < 40; i++) {
        var a = items[i];
        var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
        if (!name || seen.has(name.substring(0,30).toLowerCase())) continue;
        var card = a.closest('article') || a.parentElement || a;
        var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim();
        var lower = (name + ' ' + text).toLowerCase();
        var ex = false;
        for (var x of exclude) if (lower.indexOf(x)>=0) { ex=true; break; }
        if (ex) continue;
        seen.add(name.substring(0,30).toLowerCase());
        results.push({name: name.replace(/\\s*[\\(（].*$/,'').trim().substring(0,150), address: text.substring(0,200)});
    }
    return results;
}
"""

# 先清空测试 CSV 来排除干扰
TEST_CSV = os.path.join(BASE, 'United_States', 'United_States_energy.csv')
if os.path.exists(TEST_CSV):
    os.remove(TEST_CSV)
    print(f"已清空旧 CSV: {TEST_CSV}")

_seen = {}
def save_one(country, city, query, businesses):
    if not businesses: return 0
    safe = re.sub(r'[\\W]', '_', country)
    d = os.path.join(BASE, safe)
    os.makedirs(d, exist_ok=True)
    csv_path = os.path.join(d, safe + '_energy.csv')
    if country not in _seen:
        s = set()
        if os.path.exists(csv_path):
            try:
                with open(csv_path, 'r', encoding='utf-8-sig', errors='replace') as f:
                    for r in csv.DictReader(f):
                        s.add((r.get('company','').lower(), (r.get('address','') or '')[:30].lower()))
            except: pass
        _seen[country] = s
    
    added = 0
    total_in = len(businesses)
    duped_out = 0
    rows = []
    for biz in businesses:
        key = (biz['name'].lower(), biz.get('address','')[:30].lower())
        if key not in _seen[country] and biz['name']:
            _seen[country].add(key)
            rows.append({'country':country,'city':city,'company':biz['name'],'phone':'','category':'','address':biz.get('address',''),'query':query,'source':'test','first_seen':datetime.now().strftime('%Y-%m-%d %H:%M:%S')})
            added += 1
        else:
            duped_out += 1
    
    if rows:
        with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=['country','city','company','phone','category','address','query','source','first_seen'])
            if os.path.getsize(csv_path) == 0: w.writeheader()
            w.writerows(rows)
    
    if total_in > 0 and duped_out > 0:
        print(f"    save: {total_in} in → {added} added | {duped_out} duped")
    return added

async def main():
    sem = asyncio.Semaphore(15)
    total_added = 0
    total_raw = 0
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768}, user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36')
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3}', lambda r: r.abort())
        
        async def fetch(item):
            nonlocal total_added, total_raw
            async with sem:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=15000)
                    await page.wait_for_timeout(1500)
                    biz = await page.evaluate(EXTRACT)
                    total_raw += len(biz)
                    added = save_one(item['country'], item['city'], item['query'], biz)
                    total_added += added
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        for bi in range(0, len(pending), 10):
            batch = pending[bi:bi+10]
            tasks = [fetch(item) for item in batch]
            await asyncio.gather(*tasks)
            print(f"  [{bi+10}/50] raw={total_raw} | saved={total_added}")
            await asyncio.sleep(1)
        
        await ctx.close()
        await browser.close()
    
    # 验证 CSV
    csv_cnt = 0
    if os.path.exists(TEST_CSV):
        with open(TEST_CSV, 'r', encoding='utf-8-sig') as f:
            csv_cnt = sum(1 for _ in f) - 1
    
    print(f"\n{'='*60}")
    print(f"📊 EXTRACT 原始提取: {total_raw}")
    print(f"📊 save_one 保存:    {total_added}")
    print(f"📊 CSV 实际行数:      {csv_cnt}")

asyncio.run(main())
