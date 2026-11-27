"""极简 debug - 完整链路"""
import os, sys, json, csv, re, asyncio, random, time
from datetime import datetime
from playwright.async_api import async_playwright

BASE = r"."

EXTRACT = """(async () => {
    var feed = document.querySelector('[role="feed"]');
    if (!feed) return [];
    for (var i = 0; i < 1; i++) { feed.scrollTop = feed.scrollHeight; await new Promise(r => setTimeout(r, 300)); }
    var seen = new Set(); var results = [];
    var items = feed.querySelectorAll('a[href*="/place/"]');
    var exclude = ['restaurant','cafe','hotel','bar','hospital','clinic','doctor','school','university','bank','real estate','lawyer','gym','church','government','charging station','charger','ev charging','pet','beauty','spa','salon'];
    var phoneRe = /\\+?[\\d\\s\\-()]{7,20}/;
    for (var i = 0; i < items.length && results.length < 80; i++) {
        var a = items[i]; var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
        if (!name || seen.has(name.substring(0,30).toLowerCase())) continue;
        var card = a.closest('article') || a.parentElement || a;
        var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim();
        var lower = (name + ' ' + text).toLowerCase(); var ex = false;
        for (var x of exclude) if (lower.indexOf(x)>=0) { ex=true; break; }
        if (ex) continue; seen.add(name.substring(0,30).toLowerCase());
        var phone = ''; var pm = text.match(phoneRe); if (pm) phone = pm[0].replace(/\\s+/g,' ').trim().substring(0,30);
        var category = ''; var parts = text.split(' | ');
        for (var p of parts) { var t = p.trim();
            if (t && t.length < 40 && !phoneRe.test(t) && !/^\\d/.test(t) && t !== name) { category = t.substring(0,60); break; } }
        results.push({name: name.replace(/\\s*[\\(（].*$/,'').trim().substring(0,150), address: text.substring(0,200), phone: phone, category: category });
    }
    return results;
})()"""

def save_one(country, city, query, businesses):
    if not businesses: return 0
    safe = re.sub(r'[\\W]', '_', country)
    csv_path = os.path.join(BASE, safe, safe + '_energy.csv')
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    FIELDS = ['country','city','company','phone','email','category','website','address','query','source','first_seen','place_url']
    rows = []
    for biz in businesses:
        if not biz.get('name'): continue
        rows.append({'country':country,'city':city,'company':biz['name'],'phone':biz.get('phone',''),'email':'','category':biz.get('category',''),'website':'','address':biz.get('address',''),'query':query,'source':'debug','first_seen':datetime.now().strftime('%Y-%m-%d %H:%M:%S'),'place_url':''})
    if rows:
        with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if os.path.getsize(csv_path) == 0: w.writeheader()
            w.writerows(rows)
    return len(rows)

# 取 5 个 Germany URL
with open(os.path.join(BASE, '_global_queue.json')) as f:
    q = json.load(f)
with open(os.path.join(BASE, '_scraped_urls.json')) as f:
    done = set(json.load(f))

test = [x for x in q if x.get('country') == 'Germany' and x['url'] not in done][:5]
print(f"测试 {len(test)} Germany URL")

# 先查 CSV 当前行数
def count_csv():
    c = 0
    csvp = os.path.join(BASE, 'Germany', 'Germany_energy.csv')
    with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
        c = sum(1 for _ in f) - 1
    return c

before = count_csv()
print(f"Germany CSV 开始前: {before} 行")

async def main():
    sem = asyncio.Semaphore(5)
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled'])
        ctx = await browser.new_context(viewport={'width':1024,'height':768})
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3}', lambda r: r.abort())
        
        async def fetch(item):
            async with sem:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(item['url'], wait_until='domcontentloaded', timeout=20000)
                    await page.wait_for_timeout(800)
                    biz = await page.evaluate(EXTRACT)
                    print(f"  ✅ {item['query'][:40]} → {len(biz)} 家")
                    for b in biz[:2]:
                        print(f"      🏢 {b['name'][:40]} | 📞 {b['phone'][:20]}")
                    added = save_one(item['country'], item['city'], item['query'], biz)
                    print(f"      💾 save_one 返回: {added}")
                except Exception as e:
                    print(f"  ❌ {item['query'][:40]} → {str(e)[:80]}")
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        tasks = [fetch(item) for item in test]
        await asyncio.gather(*tasks)
        await ctx.close()
        await browser.close()

asyncio.run(main())

after = count_csv()
print(f"\nGermany CSV 结束后: {after} 行")
print(f"新增: {after - before}")
