"""最终版爬虫 — 基于实际网络瓶颈的最优配置 (内存安全版)"""
import os, sys, json, csv, re, asyncio, random, time, gc
from datetime import datetime
from playwright.async_api import async_playwright

# ============ 内存监控 ============
def free_ram_gb():
    try:
        import ctypes
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                         ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                         ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                         ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                         ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]
        stat = MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(stat)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
        return stat.ullAvailPhys / (1024**3)
    except Exception:
        return 99.0

def mem_guard(min_gb=3.0, max_wait=120):
    """内存不足时等待释放，防止溢出"""
    waited = 0
    while free_ram_gb() < min_gb and waited < max_wait:
        gc.collect()
        time.sleep(3)
        waited += 3
    return waited

BASE = r"."
OUT = BASE  # CSV 输出目录, 可由 --out 覆盖
QUEUE = os.path.join(BASE, '_global_queue.json')
DONE_LOG = os.path.join(BASE, '_done_urls.log')
EXCLUDE_COUNTRIES = {'China', 'China_Import'}
FIELDS = ['country','city','company','phone','email','website','address','category','social_media','query','source','first_seen','place_url','whatsapp_link']

INCLUDE_KEYWORDS = [
    'electric vehicle', 'ev car', 'bev', 'phev', '电动车',
    'electric motorcycle', 'e-bike', 'ebike', 'e-scooter', 'escooter',
    'electric scooter', 'electric bike', 'mobility scooter',
    '電動車', '电摩', '电动摩托车', '電動摩托車', '電動自行車', '电动自行车',
    '滑板車', '滑板车', '电动滑板车', '電動滑板車',
    'energy storage', 'battery storage', 'home storage', 'residential storage',
    'grid storage', 'commercial storage', 'industrial storage',
    '储能', '儲能', '家庭储能', '家庭儲能', '户用储能', '戶用儲能',
    '储能系统', '儲能系統', '储能电池', '儲能電池',
    'battery', 'lithium battery', 'li-ion battery', 'lithium-ion',
    'power battery', 'rechargeable battery', 'battery cell',
    '電池', '电池', '鋰電池', '锂电池', '动力锂电池', '動力鋰電池',
    '磷酸铁锂', '磷酸鐵鋰', '三元锂', '三元鋰',
    'solar energy', 'solar panel', 'solar power', 'photovoltaic', 'pv system',
    '太陽能', '太阳能', '光伏',
    'warehouse', 'distribution center', 'storage facility', 'logistics hub',
    '倉庫', '仓库', '儲存', '储存', '批發倉庫', '批发仓库',
    'importer', 'exporter', 'import export', 'importing', 'exporting',
    'distributor', 'distribution', 'wholesale',
    '進口', '进口', '出口', '進出口', '进出口', '批發', '批发', '經銷', '经销',
    'wholesale electric', 'wholesale ev', 'electric vehicle market',
    '电动车批发市场', '电动车批發市場', '电摩批发市场', '电摩批發市場',
    '电动自行车批发市场', '电动滑板车批发市场',
    'trade company', 'trading company', 'business trading',
    '贸易公司', '貿易公司', '国际贸易', '國際貿易',
    'electric vehicle trade', 'ev trade', 'energy storage trade',
    '电动车贸易', '電動車貿易', '储能贸易', '儲能貿易',
]

EXCLUDE_KEYWORDS = [
    'charging station', 'ev charging', 'supercharger', 'charger', 'chargepoint',
    '充电桩', '充電站', '充電樁', '充电站', '加電站', 'hydrogen station',
    'shopping mall', 'shopping center', 'retail store', 'department store',
    'boutique', 'fashion store', 'clothing store',
    '商場', '商场', '購物中心', '购物中心',
    'computer store', 'computer shop', 'electronics store', 'phone store',
    'phone repair', 'computer repair',
    '電腦店', '電器舖', '手機店',
    'car wash', 'auto repair', 'car repair', 'auto body shop',
    'car dealership', 'auto dealership', 'gas station', 'fuel station',
    '汽車維修', '汽車美容', '加油站', '車行', '二手車',
    'sporting goods', 'fitness equipment store', 'toy store', 'furniture store',
    'home appliance', 'appliance store',
    'restaurant', 'cafe', 'coffee shop', 'hotel', 'motel', 'bakery',
    'hospital', 'clinic', 'pharmacy', 'dentist',
    'university', 'college',
    'bank', 'atm',
    'lawyer', 'law firm', 'real estate', 'realtor',
    'gym', 'fitness center', 'beauty salon', 'spa',
    'pet store', 'grocery store', 'supermarket',
    'recycling', 'recycler', '回收',
]

# 关键词过滤统一走 v7 的精准实现（词边界 + 不再泄漏 query/地址）
try:
    import _v7  # 打包 EXE 时由 PyInstaller 直接捆绑
except ImportError:
    import importlib.util as _ilu
    _v7spec = _ilu.spec_from_file_location('_v7mod', os.path.join(BASE, '_v7.py'))
    _v7 = _ilu.module_from_spec(_v7spec); _v7spec.loader.exec_module(_v7)
def is_relevant(company, category, address='', query=''):
    ok, kw = _v7.is_relevant(company, category, address, query)
    return ok

# ==================== 极限提取 JS (简化版) ====================
EXTRACT_MAIN = """(async () => {
    var results = [];
    var allText = document.body ? document.body.innerText || '' : '';
    
    var aTags = document.querySelectorAll('a[href*="/place/"]');
    if (aTags.length > 0) {
        var seen = new Set();
        var phoneRe = /(?:\\+?\\d{1,3}[\\s\\-]?)?\\(?\\d{2,4}\\)?[\\s\\-]?\\d{3,4}[\\s\\-]?\\d{3,4}/;
        
        for (var i = 0; i < aTags.length && results.length < 80; i++) {
            var a = aTags[i];
            var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
            if (!name || seen.has(name.substring(0,30).toLowerCase())) continue;
            seen.add(name.substring(0,30).toLowerCase());
            var card = a.closest('article') || a.closest('[data-review-id]') || a.parentElement;
            var cardHtml = card.outerHTML;
            var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim();
            
            var phone = '';
            var telMatch = cardHtml.match(/href="tel:([^"]+)"/);
            if (telMatch) phone = telMatch[1].replace(/[^\\d+]/g,'').substring(0,30);
            if (!phone) {
                var pm = text.match(phoneRe);
                if (pm) phone = pm[0].replace(/[^\\d+\\s\\-()]/g,'').trim().substring(0,30);
            }
            
            var category = '';
            var parts = text.split(' | ');
            for (var p = 0; p < parts.length; p++) {
                var t = parts[p].trim();
                if (t && t.length > 3 && t.length < 80 && !phoneRe.test(t) && !/^\\+?\\d/.test(t) && t !== name) {
                    category = t.substring(0,80); break;
                }
            }
            
            var placeUrl = a.getAttribute('href') || '';
            if (placeUrl && !placeUrl.startsWith('http')) placeUrl = 'https://www.google.com' + placeUrl;
            
            results.push({
                name: name.replace(/\\s*[\\(（].*$/,'').trim().substring(0,150),
                phone: phone, category: category, address: text.substring(0,200),
                place_url: placeUrl, email: '', website: '', social_media: ''
            });
        }
        if (results.length > 0) return { mode: 'list', items: results };
    }
    
    var nameEl = document.querySelector('h1');
    var detailName = nameEl ? (nameEl.innerText || '').trim() : '';
    var curUrl = window.location.href;
    if (!detailName) return { mode: 'empty', items: [] };
    
    var detailPhone = '';
    var dtel = document.querySelector('a[href^="tel:"]');
    if (dtel) detailPhone = (dtel.getAttribute('href')||'').replace('tel:','').replace(/[^\\d+]/g,'').substring(0,30);
    
    var website = '';
    // 优先找 "Visit website" / "网站" 按钮
    var btns = document.querySelectorAll('button, a');
    for (var b of btns) {
        var bt = (b.innerText || '').trim().toLowerCase();
        var bh = b.getAttribute('aria-label') || '';
        if ((bt === 'website' || bt === 'visit website' || bt.includes('site web') || 
             bt.includes('网站') || bt.includes('網站') || bh.toLowerCase().includes('website'))) {
            var ba = b.querySelector('a[href*="http"]') || b.closest('a') || b;
            var bhref = ba.getAttribute('href') || '';
            if (bhref && bhref.startsWith('http') && !bhref.includes('google')) {
                website = bhref.substring(0,200); break;
            }
        }
    }
    if (!website) {
        var siteMatch = allText.match(/(https?:\\/\\/(?!.*google)[\\w.-]+\\.(?!google)[a-z]{2,}[\\w\\-._~:/?#\\[\\]@!$&'()*+,;=%]{5,200})/i);
        if (siteMatch) website = siteMatch[1];
    }
    
    var email = '';
    var emMatch = allText.match(/[\\w.+-]+@[\\w-]+\\.[\\w.-]+/);
    if (emMatch) {
        var e = emMatch[0];
        // 过滤 hash 类型假 email (太长的 hex 串)
        if (!/^[0-9a-f]{32,}/i.test(e.split('@')[0]) && e.length < 80) {
            email = e;
        }
    }
    
    var socials = [];
    var sm = allText.match(/(facebook|instagram|linkedin|twitter|x)\\.com\\/[\\w\\-/@]+/gi);
    if (sm) socials = sm.slice(0, 4);
    
    results.push({
        name: detailName.substring(0,150),
        phone: detailPhone, email: email, website: website,
        social_media: socials.join('|'), category: '', address: '', place_url: curUrl
    });
    return { mode: 'detail', items: results };
})()"""

# 统一使用 v7 的 13 列标准结构，每条落盘 + E.164 校验后的 wa.me 链接
CANON_FIELDS = _v7.FIELDS

def save_one(country, city, query, results):
    if not results or not results.get('items'): return 0, 0
    items = results['items']
    safe = re.sub(r'[^\w]', '_', country)
    csv_path = os.path.join(OUT, safe, safe + '_energy.csv')
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    new_file = not os.path.exists(csv_path) or os.path.getsize(csv_path) == 0
    saved = 0; rej = 0
    with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
        if new_file:
            f.write(','.join(CANON_FIELDS) + '\r\n')
        for biz in items:
            if not biz.get('name'): continue
            if not is_relevant(biz['name'], biz.get('category',''), biz.get('address',''), query):
                rej += 1; continue
            saved += 1
            phone = biz.get('phone', '') or ''
            e164 = _v7.to_e164(phone, country)
            wa = f"https://wa.me/{e164}" if e164 else ''
            row = {
                'country': country, 'city': city, 'company': biz['name'], 'phone': phone,
                'email': biz.get('email', '') or '', 'category': biz.get('category', '') or '',
                'website': biz.get('website', '') or '', 'address': biz.get('address', '') or '',
                'query': query, 'source': 'precise_v2',
                'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'place_url': biz.get('place_url', '') or '', 'whatsapp_link': wa
            }
            f.write(_v7._row_to_csv_line(row))
            f.flush()
            try: os.fsync(f.fileno())
            except: pass
    return saved, rej

def append_done(url):
    try:
        with open(DONE_LOG, 'a', encoding='utf-8') as f:
            f.write(url + '\n')
    except: pass

def load_done_urls():
    done = set()
    if os.path.exists(DONE_LOG):
        try:
            with open(DONE_LOG, 'r', encoding='utf-8', errors='replace') as f:
                for line in f:
                    line = line.strip()
                    if line: done.add(line)
        except: pass
    old_json = os.path.join(BASE, '_scraped_urls.json')
    if os.path.exists(old_json):
        try:
            with open(old_json, 'r', encoding='utf-8') as f:
                for url in json.load(f): done.add(url)
        except: pass
    return done

async def run_slice(process_id, total_processes, concurrency, done_set, queue):
    pending = [q for q in queue
               if q.get('country','') not in EXCLUDE_COUNTRIES
               and q['url'] not in done_set]
    
    if not pending:
        print(f"[PID {os.getpid():5d}] queue empty")
        return 0, 0, 0
    
    slice_size = max(100, len(pending) // total_processes)
    start = process_id * slice_size
    end = start + slice_size if process_id < total_processes - 1 else len(pending)
    my_slice = pending[start:end]
    
    print(f"[PID {os.getpid():5d}] pid={process_id}/{total_processes} | slice {start:,}-{end:,} ({len(my_slice):,} URL)")
    
    LAUNCH = ['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled']
    UAS = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
    ]
    
    BROWSER_RESTART = 150
    total_saved = 0; total_rejected = 0; total_err = 0; total_done = 0; total_skip = 0
    consec_err = 0
    t_start = time.time()

    # ===== 城市饱和跳过: 同一城市连续多页"有结果但全重复" => 该城市关键词已抓全, 跳过剩余 =====
    city_seen = {}    # (country, city) -> 返回过结果的页数
    city_streak = {}  # (country, city) -> 连续"全重复"页数
    city_dead = set()
    STREAK_SKIP = 4   # 连续 4 页全重复
    SEEN_MIN = 6      # 且该城市至少看过 6 页结果, 才判定饱和


    async with async_playwright() as p:
        browser = None

        for bi in range(0, len(my_slice), BROWSER_RESTART):
            if browser:
                try: await browser.close()
                except: pass
                browser = None
                gc.collect()  # 释放浏览器内存
                mem_guard(min_gb=2.5)  # 内存不足时等待

            ua = random.choice(UAS)
            browser = await p.chromium.launch(headless=True, args=LAUNCH)
            ctx = await browser.new_context(viewport={'width':1280,'height':900}, user_agent=ua, locale='en-US')
            await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
            # 预设 Google 同意 cookie, 跳过 consent 同意页 (否则无搜索结果, 空等超时)
            await ctx.add_cookies([
                {'name':'SOCS','value':'CAISHAgCEhJnd3NfMjAyMjA5MjgtMF9SQzEaAmVuIAEaBgiA_LyaBg',
                 'domain':'.google.com','path':'/','secure':True,'sameSite':'None'},
                {'name':'SOCS','value':'CAISHAgCEhJnd3NfMjAyMjA5MjgtMF9SQzEaAmVuIAEaBgiA_LyaBg',
                 'domain':'www.google.com','path':'/','secure':True,'sameSite':'None'},
            ])
            await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3,ico,css}', lambda r: r.abort())
            
            sem = asyncio.Semaphore(concurrency)
            chunk = my_slice[bi:bi+BROWSER_RESTART]
            
            async def fetch(item):
                nonlocal total_skip
                key = (item['country'], item['city'])
                if key in city_dead:
                    # 该城市已抓全: 不访问浏览器, 直接标记完成 (省掉无效请求)
                    total_skip += 1
                    return 0, 0, True, 0
                async with sem:
                    url = item['url'] + '?hl=en'
                    # 网络层间歇超时: 最多 3 次尝试, 退避 3s/8s
                    for attempt in range(3):
                        page = None
                        try:
                            page = await ctx.new_page()
                            await page.goto(url, wait_until='domcontentloaded', timeout=40000)
                            # 条件等待: 结果卡片一出现就提取 (快页面不再白等, 慢页面也不丢数据)
                            try:
                                await page.wait_for_selector('a[href*="/place/"]', timeout=6000)
                                await page.wait_for_timeout(100)
                            except Exception:
                                # 详情页/无结果页: 短暂等待 SPA 渲染后照常提取
                                await page.wait_for_timeout(400)
                            result = await page.evaluate(EXTRACT_MAIN)
                            n_items = len(result.get('items', [])) if isinstance(result, dict) else 0
                            saved, rej = save_one(item['country'], item['city'], item['query'], result)
                            await asyncio.sleep(random.uniform(0.2, 0.6))
                            return saved, rej, True, n_items
                        except Exception:
                            if attempt < 2:
                                await asyncio.sleep(3 + attempt * 5)
                        finally:
                            if page:
                                # 用独立超时关闭页面，防止 wait_for 取消后页面泄漏
                                try:
                                    await asyncio.wait_for(asyncio.shield(page.close()), timeout=5)
                                except Exception:
                                    try: await page.close()
                                    except: pass
                    return 0, 0, False, 0

            for ci in range(0, len(chunk), concurrency * 2):
                batch = chunk[ci:ci+concurrency * 2]
                tasks = [asyncio.wait_for(fetch(item), timeout=150) for item in batch]
                results = await asyncio.gather(*tasks, return_exceptions=True)

                for i, r in enumerate(results):
                    item = batch[i]
                    total_done += 1
                    url = item['url']

                    if isinstance(r, Exception):
                        total_err += 1; consec_err += 1
                        # 失败 URL 不写 done, 下轮自动重试
                        continue
                    saved, rej, ok, n_items = r
                    if not ok:
                        total_err += 1; consec_err += 1
                        # 3 次尝试全失败: 不标记完成, 下轮重试
                        continue
                    # 只有成功才记 done (含城市饱和跳过)
                    done_set.add(url)
                    append_done(url)
                    total_saved += saved
                    total_rejected += rej
                    consec_err = 0
                    # 城市饱和判定: 有结果但 0 新增 => 全重复
                    ckey = (item['country'], item['city'])
                    if n_items > 0:
                        city_seen[ckey] = city_seen.get(ckey, 0) + 1
                        if saved > 0:
                            city_streak[ckey] = 0
                        else:
                            city_streak[ckey] = city_streak.get(ckey, 0) + 1
                            if city_streak[ckey] >= STREAK_SKIP and city_seen[ckey] >= SEEN_MIN:
                                city_dead.add(ckey)
                
                if consec_err >= 10:
                    print(f"[PID {os.getpid():5d}] ERR burst ({consec_err}), changing UA + restart")
                    if browser:
                        try: await browser.close()
                        except: pass
                        browser = None
                        gc.collect()
                        mem_guard(min_gb=2.5)
                    ua = random.choice(UAS)
                    browser = await p.chromium.launch(headless=True, args=LAUNCH)
                    ctx = await browser.new_context(viewport={'width':1280,'height':900}, user_agent=ua, locale='en-US')
                    await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
                    # 预设 Google 同意 cookie, 跳过 consent 同意页
                    await ctx.add_cookies([
                        {'name':'SOCS','value':'CAISHAgCEhJnd3NfMjAyMjA5MjgtMF9SQzEaAmVuIAEaBgiA_LyaBg',
                         'domain':'.google.com','path':'/','secure':True,'sameSite':'None'},
                        {'name':'SOCS','value':'CAISHAgCEhJnd3NfMjAyMjA5MjgtMF9SQzEaAmVuIAEaBgiA_LyaBg',
                         'domain':'www.google.com','path':'/','secure':True,'sameSite':'None'},
                    ])
                    await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3,ico,css}', lambda r: r.abort())
                    consec_err = 0

                elapsed = time.time() - t_start
                rate = total_done / max(elapsed, 1)
                err_rate = total_err * 100 // max(total_done, 1)
                eta = (len(my_slice) - total_done) / max(rate, 0.1)
                print(f"[PID {os.getpid():5d}] {total_done:>5}/{len(my_slice):,} +{total_saved:>5,} skip={total_skip:>5} | {rate:.1f}/s | err={total_err}({err_rate}%) | ETA {eta/60:.0f}m | RAM {free_ram_gb():.1f}G | 饱和城市{len(city_dead)}")

            await browser.close()
            browser = None
            gc.collect()

    elapsed = time.time() - t_start
    print(f"[PID {os.getpid():5d}] DONE! +{total_saved:,} rej={total_rejected} err={total_err} | {elapsed:.0f}s")
    return total_saved, total_rejected, total_err

def main():
    global BASE, OUT, QUEUE, DONE_LOG
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--process-id', type=int, required=True)
    parser.add_argument('--total-processes', type=int, default=3)
    parser.add_argument('--concurrency', type=int, default=12)
    parser.add_argument('--base', default=BASE, help='数据目录 (队列/完成记录)')
    parser.add_argument('--out', default='', help='CSV 保存目录 (默认同 base)')
    args = parser.parse_args()

    BASE = os.path.abspath(args.base)
    OUT = os.path.abspath(args.out) if args.out else BASE
    QUEUE = os.path.join(BASE, '_global_queue.json')
    DONE_LOG = os.path.join(BASE, '_done_urls.log')
    os.makedirs(OUT, exist_ok=True)

    done_set = load_done_urls()
    print(f"[PID {os.getpid():5d}] loaded {len(done_set):,} done URLs | RAM {free_ram_gb():.1f}G free")

    # 队列只加载一次 (避免每轮重复占用内存)
    with open(QUEUE, 'r', encoding='utf-8') as f:
        queue = json.load(f)
    print(f"[PID {os.getpid():5d}] queue loaded: {len(queue):,} URLs")

    grand_saved = 0; round_num = 0

    while True:
        round_num += 1
        try:
            saved, rej, err = asyncio.run(run_slice(args.process_id, args.total_processes, args.concurrency, done_set, queue))
            grand_saved += saved
            if saved == 0 and err == 0:
                print(f"[PID {os.getpid():5d}] ALL DONE! total_saved={grand_saved:,}")
                break
            print(f"[PID {os.getpid():5d}] round {round_num}: +{saved:,} | cumulative +{grand_saved:,}")
            gc.collect()
            mem_guard(min_gb=2.5)
        except KeyboardInterrupt:
            print(f"\n[PID {os.getpid():5d}] interrupted")
            break
        except Exception as e:
            print(f"[PID {os.getpid():5d}] crash: {type(e).__name__}: {str(e)[:200]}")
            import traceback; traceback.print_exc()
            mem_guard(min_gb=2.0)
            continue

if __name__ == '__main__':
    main()
