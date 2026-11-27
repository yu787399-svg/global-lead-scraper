"""
精准爬虫 v6 — 源头白名单过滤
只保存包含目标关键词的公司，彻底排除无关数据
目标：电动车/电摩/滑板车/家庭储能/储能仓库/电池仓库/进出口企业
"""
import os, json, csv, re, asyncio, random, time
from datetime import datetime
from playwright.async_api import async_playwright

BASE = r"."
QUEUE = os.path.join(BASE, '_global_queue.json')
DONE = os.path.join(BASE, '_scraped_urls.json')
EXCLUDE_COUNTRIES = {'China', 'China_Import'}
FIELDS = ['country','city','company','phone','email','category','website','address','query','source','first_seen','place_url']

# ==================== 白名单：必须包含以下至少一个才保存 ====================
INCLUDE_KEYWORDS = [
    # 电动车
    'electric vehicle', 'electric car', 'ev car', 'bev', 'phev',
    '电动车', '电动汽车', '电动車', '新能源汽车', '新能源車',
    # 电摩/电驴/滑板车
    'electric motorcycle', 'e-bike', 'ebike', 'e-scooter', 'escooter',
    'electric scooter', 'electric bike', 'mobility scooter',
    '電動車', '电摩', '电动摩托车', '電動摩托車', '電動自行車', '电动自行车',
    '滑板車', '滑板车', '电动滑板车', '電動滑板車',
    # 储能
    'energy storage', 'battery storage', 'home storage', 'residential storage',
    'grid storage', 'commercial storage', 'industrial storage',
    '储能', '儲能', '家庭储能', '家庭儲能', '户用储能', '戶用儲能',
    '储能系统', '儲能系統', '储能电池', '儲能電池',
    # 电池
    'battery', 'lithium battery', 'li-ion battery', 'lithium-ion',
    'power battery', 'rechargeable battery', 'battery cell',
    '電池', '电池', '鋰電池', '锂电池', '动力锂电池', '動力鋰電池',
    '磷酸铁锂', '磷酸鐵鋰', '三元锂', '三元鋰',
    # 太阳能
    'solar energy', 'solar panel', 'solar power', 'photovoltaic', 'pv system',
    '太陽能', '太阳能', '光伏',
    # 仓库/仓储
    'warehouse', 'distribution center', 'storage facility', 'logistics hub',
    '倉庫', '仓库', '儲存', '储存', '物流倉', '物流仓', '批發倉庫', '批发仓库',
    # 进出口/分销
    'importer', 'exporter', 'import export', 'importing', 'exporting',
    'distributor', 'distribution', 'wholesale',
    '進口', '进口', '出口', '進出口', '进出口', '批發', '批发', '經銷', '经销',
    # ⚠️ 电池回收已移除（用户要求排除）
    # ⚠️ EV 充电站在黑名单里
]

# ==================== 黑名单：包含这些直接排除 ====================
EXCLUDE_KEYWORDS = [
    # 充电站
    'charging station', 'ev charging', 'supercharger', 'charger', 'chargepoint',
    '充电桩', '充電站', '充電樁', '充电站', '加電站', '加氢', 'hydrogen station',
    # 商场/零售
    'shopping mall', 'shopping center', 'retail store', 'department store',
    'boutique', 'fashion store', 'clothing store',
    '商場', '商场', '購物中心', '购物中心',
    # 电脑/电器店
    'computer store', 'computer shop', 'electronics store', 'phone store',
    '電腦店', '電器舖', '手機店',
    # 传统汽车维修/销售
    'car wash', 'auto repair', 'car repair', 'auto body shop',
    'car dealership', 'auto dealership', 'gas station', 'fuel station',
    '汽車維修', '汽車美容', '加油站', '車行', '二手車',
    # 消费器材
    'sporting goods', 'fitness equipment store', 'toy store', 'furniture store',
    'home appliance', 'appliance store',
    # 餐饮/酒店/医疗/教育/金融（Google Maps 也会抓到）
    'restaurant', 'cafe', 'coffee shop', 'hotel', 'motel', 'bakery',
    'hospital', 'clinic', 'pharmacy', 'dentist',
    'university', 'college',
    'bank', 'atm',
    'lawyer', 'law firm', 'real estate', 'realtor',
    'gym', 'fitness center', 'beauty salon', 'spa',
    'pet store', 'grocery store', 'supermarket',
]

def is_relevant(company, category, address='', query=''):
    """白名单 + 黑名单双重过滤"""
    text = (company + ' ' + category + ' ' + address + ' ' + query).lower()
    
    # 1. 黑名单检查（优先）
    for kw in EXCLUDE_KEYWORDS:
        if kw.lower() in text:
            return False, f'BLACKLIST:{kw}'
    
    # 2. 白名单检查
    for kw in INCLUDE_KEYWORDS:
        if kw.lower() in text:
            return True, kw
    
    return False, 'no_match'

# ==================== Google Maps 提取 JS ====================
EXTRACT = """(async () => {
    var feed = document.querySelector('[role="feed"]');
    if (!feed) return [];
    for (var i = 0; i < 2; i++) { feed.scrollTop = feed.scrollHeight; await new Promise(r => setTimeout(r, 400)); }
    var seen = new Set(); var results = [];
    var items = feed.querySelectorAll('a[href*="/place/"]');
    var phoneRe = /\\+?[\\d\\s\\-()]{7,20}/;
    var emailRe = /[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}/g;
    
    for (var i = 0; i < items.length && results.length < 100; i++) {
        var a = items[i];
        var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
        if (!name || seen.has(name.substring(0,30).toLowerCase())) continue;
        var card = a.closest('article') || a.parentElement || a;
        var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim();
        
        // 提取电话
        var phone = '';
        var pm = text.match(phoneRe);
        if (pm) phone = pm[0].replace(/\\s+/g,' ').trim().substring(0,30);
        
        // 提取 email
        var email = '';
        var em = text.match(emailRe);
        if (em) email = em[0];
        
        // 提取行业分类
        var category = '';
        var parts = text.split(' | ');
        for (var p of parts) {
            var t = p.trim();
            if (t && t.length > 2 && t.length < 60 && !phoneRe.test(t) && !emailRe.test(t) && !/^\\d/.test(t) && t !== name) {
                category = t.substring(0,80); break;
            }
        }
        
        // place URL
        var placeUrl = a.getAttribute('href') || '';
        if (placeUrl && !placeUrl.startsWith('http')) placeUrl = 'https://www.google.com' + placeUrl;
        
        seen.add(name.substring(0,30).toLowerCase());
        results.push({
            name: name.replace(/\\s*[\\(（].*$/,'').trim().substring(0,200),
            address: text.substring(0,250),
            phone: phone,
            email: email,
            category: category,
            place_url: placeUrl
        });
    }
    return results;
})()"""

def save_one(country, city, query, businesses):
    """只保存通过白名单的公司"""
    if not businesses: return 0, 0, []
    safe = re.sub(r'[\\W]', '_', country)
    csv_path = os.path.join(BASE, safe, safe + '_energy.csv')
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    
    rows = []; matched = 0; rejected = 0; match_kw = []
    for biz in businesses:
        ok, kw = is_relevant(
            biz.get('name',''),
            biz.get('category',''),
            biz.get('address',''),
            query
        )
        if ok:
            matched += 1
            match_kw.append(kw)
            rows.append({
                'country': country, 'city': city,
                'company': biz['name'],
                'phone': biz.get('phone',''),
                'email': biz.get('email',''),
                'category': biz.get('category',''),
                'website': '',
                'address': biz.get('address',''),
                'query': query,
                'source': 'precise_crawler_v6',
                'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'place_url': biz.get('place_url','')
            })
        else:
            rejected += 1
    
    if rows:
        with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if os.path.getsize(csv_path) == 0: w.writeheader()
            w.writerows(rows)
    
    return matched, rejected, match_kw

async def main():
    print("=" * 70)
    print("🎯 精准爬虫 v6 — 白名单+黑名单双重过滤")
    print(f"   ✅ 白名单关键词: {len(INCLUDE_KEYWORDS)} 个")
    print(f"   ❌ 黑名单关键词: {len(EXCLUDE_KEYWORDS)} 个")
    print(f"   🎯 目标: 电动车/电摩/滑板车/储能/电池/仓库/进出口")
    print("=" * 70)
    
    with open(QUEUE, 'r', encoding='utf-8') as f:
        queue = json.load(f)
    done_urls = set()
    if os.path.exists(DONE):
        with open(DONE, 'r', encoding='utf-8') as f:
            done_urls = set(json.load(f))
    
    pending = [q for q in queue if q.get('country','') not in EXCLUDE_COUNTRIES and q['url'] not in done_urls]
    print(f"\n📥 待处理 URL: {len(pending):,}")
    
    CONCURRENCY = 25
    BROWSER_RESTART = 400
    LAUNCH = ['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled']
    UAS = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
    ]
    
    total_saved = 0; total_rejected = 0; total_err = 0; total_done = 0
    start = time.time()
    done_set = set()
    
    # 匹配原因统计
    match_stats = {}
    
    async with async_playwright() as p:
        browser = None
        
        for bi in range(0, len(pending), BROWSER_RESTART):
            if browser:
                try: await browser.close()
                except: pass
            
            ua = random.choice(UAS)
            browser = await p.chromium.launch(headless=True, args=LAUNCH)
            ctx = await browser.new_context(viewport={'width':1280,'height':900}, user_agent=ua, locale='en-US')
            await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
            await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3}', lambda r: r.abort())
            
            sem = asyncio.Semaphore(CONCURRENCY)
            chunk = pending[bi:bi+BROWSER_RESTART]
            
            async def fetch(item):
                async with sem:
                    page = None
                    try:
                        page = await ctx.new_page()
                        await page.goto(item['url'], wait_until='domcontentloaded', timeout=12000)
                        await page.wait_for_timeout(400 + random.randint(0, 400))
                        biz = await page.evaluate(EXTRACT)
                        saved, rej, kws = save_one(item['country'], item['city'], item['query'], biz)
                        await asyncio.sleep(random.uniform(0.1, 0.3))
                        return saved, rej, True, kws
                    except:
                        return 0, 0, False, []
                    finally:
                        if page:
                            try: await page.close()
                            except: pass
            
            for ci in range(0, len(chunk), 50):
                batch = chunk[ci:ci+50]
                tasks = [asyncio.wait_for(fetch(item), timeout=30) for item in batch]
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                for item, r in zip(batch, results):
                    total_done += 1
                    done_set.add(item['url'])
                    if isinstance(r, Exception):
                        total_err += 1
                    else:
                        saved, rej, ok, kws = r
                        total_saved += saved
                        total_rejected += rej
                        if not ok: total_err += 1
                        for kw in kws:
                            match_stats[kw] = match_stats.get(kw, 0) + 1
                
                if total_done % 2000 == 0:
                    with open(DONE, 'w', encoding='utf-8') as f:
                        json.dump(list(done_set), f)
                
                elapsed = time.time() - start
                rate = total_done / max(elapsed, 1)
                eta = (len(pending) - total_done) / max(rate, 0.1) / 60
                print(f"\r  [{total_done:,}/{len(pending):,}] ✅{total_saved:,} ❌{total_rejected:,} | {rate:.1f}/s | err={total_err} | eta={eta:.0f}m", end='', flush=True)
            
            await asyncio.sleep(random.uniform(1, 3))
        
        with open(DONE, 'w', encoding='utf-8') as f:
            json.dump(list(done_set), f)
        await browser.close()
    
    elapsed = time.time() - start
    print(f"\n\n{'='*70}")
    print(f"✅ 完成!")
    print(f"   有效保存: {total_saved:,} 条")
    print(f"   黑名单/不匹配: {total_rejected:,} 条")
    print(f"   错误: {total_err}")
    print(f"   耗时: {elapsed/60:.1f} 分钟")
    print(f"   速度: {len(pending)/max(elapsed,1):.1f} URL/s")
    print(f"\n📊 匹配关键词分布 TOP 15:")
    for kw, cnt in sorted(match_stats.items(), key=lambda x:-x[1])[:15]:
        print(f"   {cnt:>8,}  ← {kw}")

if __name__ == '__main__':
    asyncio.run(main())
