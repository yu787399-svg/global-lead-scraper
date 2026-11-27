"""
Playwright 低并发安全模式 — 俄罗斯邻国 + 中东 + 欧洲
使用 headless + 低内存参数，每批重启浏览器防内存溢出
直接从 _batch_queue.json 队列取 URL，处理完自动回写完成状态
每 URL 导航 → 等3秒 → 滚动10次 → JS提取 → 保存 → 取下一个

⚠️ 默认并发=5，避免 Chromium 爆内存导致电脑卡死
"""
import os, sys, csv, json, re, time, asyncio
from datetime import datetime
from pathlib import Path

# playwright 导入
try:
    from playwright.async_api import async_playwright
except ImportError:
    print("❌ 需要先: pip install playwright && playwright install chromium")
    sys.exit(1)

BASE = r"."
QUEUE_FILE = os.path.join(BASE, '_batch_queue.json')  # 自管队列

# ============ 城市关键词模板 ============
CITY_SEARCH_TEMPLATES = [
    # 英文（全球通用）
    "energy storage {city}",
    "battery warehouse {city}",
    "lithium battery manufacturer {city}",
    "solar battery supplier {city}",
    "EV battery service center {city}",
    "energy storage distributor {city}",
    "battery recycling plant {city}",
    "energy storage company {city}",
    "battery storage factory {city}",
    "lithium battery supplier {city}",
    "energy storage system integrator {city}",
    "battery energy storage BESS {city}",
]

# 俄语关键词（俄罗斯/乌克兰/白俄罗斯/哈萨克斯坦）
RU_TEMPLATES = [
    "аккумулятор энергия {city}",
    "батарея склад {city}",
    "литиевая батарея завод {city}",
    "солнечная батарея поставщик {city}",
    "энергетическое хранилище компания {city}",
    "энергосбережение батарея {city}",
]

# 土耳其语
TR_TEMPLATES = [
    "enerji depolama batarya {city}",
    "lityum batarya üretici {city}",
    "güneş bataryası tedarikçi {city}",
    "enerji depolama şirketi {city}",
]

# 阿拉伯语 (中东)
AR_TEMPLATES = [
    "تخزين طاقة بطارية {city}",
    "بطارية ليثيوم مصنع {city}",
    "شركة تخزين الطاقة {city}",
    "بطارية شمسية مورد {city}",
]

# 波兰语
PL_TEMPLATES = [
    "magazyn energii bateria {city}",
    "producent baterii litowych {city}",
    "dystrybutor baterii {city}",
    "firma magazynowania energii {city}",
]

# ============ 目标国家城市列表 ============
TARGET_CITIES = {
    # 🔴 俄罗斯
    'Russia': {
        'cities': ['Moscow', 'Saint Petersburg', 'Novosibirsk', 'Yekaterinburg', 'Kazan', 
                   'Nizhny Novgorod', 'Chelyabinsk', 'Samara', 'Omsk', 'Rostov-on-Don',
                   'Ufa', 'Krasnoyarsk', 'Voronezh', 'Perm', 'Volgograd',
                   'Krasnodar', 'Saratov', 'Tyumen', 'Tolyatti', 'Izhevsk'],
        'templates': CITY_SEARCH_TEMPLATES + RU_TEMPLATES,
    },
    # 🔴 乌克兰
    'Ukraine': {
        'cities': ['Kyiv', 'Kharkiv', 'Odesa', 'Dnipro', 'Donetsk', 
                   'Zaporizhzhia', 'Lviv', 'Kryvyi Rih', 'Mykolaiv', 'Mariupol'],
        'templates': CITY_SEARCH_TEMPLATES + RU_TEMPLATES,
    },
    # 🔴 白俄罗斯
    'Belarus': {
        'cities': ['Minsk', 'Gomel', 'Mogilev', 'Vitebsk', 'Hrodna', 'Brest'],
        'templates': CITY_SEARCH_TEMPLATES + RU_TEMPLATES,
    },
    # 🔴 哈萨克斯坦
    'Kazakhstan': {
        'cities': ['Almaty', 'Astana', 'Shymkent', 'Karaganda', 'Aktobe', 'Taraz'],
        'templates': CITY_SEARCH_TEMPLATES + RU_TEMPLATES,
    },
    # 🔴 波兰
    'Poland': {
        'cities': ['Warsaw', 'Krakow', 'Wroclaw', 'Poznan', 'Gdansk', 
                   'Szczecin', 'Bydgoszcz', 'Lublin', 'Katowice', 'Bialystok'],
        'templates': CITY_SEARCH_TEMPLATES + PL_TEMPLATES,
    },
    # 🔴 芬兰
    'Finland': {
        'cities': ['Helsinki', 'Espoo', 'Tampere', 'Vantaa', 'Turku', 'Oulu'],
        'templates': CITY_SEARCH_TEMPLATES,
    },
    # 🟠 土耳其
    'Turkey': {
        'cities': ['Istanbul', 'Ankara', 'Izmir', 'Bursa', 'Antalya', 
                   'Konya', 'Adana', 'Gaziantep', 'Diyarbakir', 'Kayseri'],
        'templates': CITY_SEARCH_TEMPLATES + TR_TEMPLATES,
    },
    # 🟠 阿联酋
    'UAE': {
        'cities': ['Dubai', 'Abu Dhabi', 'Sharjah', 'Ajman', 'Ras Al Khaimah', 'Fujairah'],
        'templates': CITY_SEARCH_TEMPLATES + AR_TEMPLATES,
    },
    # 🟠 沙特阿拉伯
    'Saudi_Arabia': {
        'cities': ['Riyadh', 'Jeddah', 'Dammam', 'Mecca', 'Medina', 'Taif'],
        'templates': CITY_SEARCH_TEMPLATES + AR_TEMPLATES,
    },
    # 🟠 埃及
    'Egypt': {
        'cities': ['Cairo', 'Alexandria', 'Giza', 'Port Said', 'Suez', 'Luxor'],
        'templates': CITY_SEARCH_TEMPLATES + AR_TEMPLATES,
    },
    # 🟠 以色列
    'Israel': {
        'cities': ['Tel Aviv', 'Jerusalem', 'Haifa', 'Rishon LeZion', 'Petah Tikva', 'Beer Sheva'],
        'templates': CITY_SEARCH_TEMPLATES,
    },
    # 🟠 罗马尼亚
    'Romania': {
        'cities': ['Bucharest', 'Cluj-Napoca', 'Timisoara', 'Iasi', 'Constanta', 'Brasov'],
        'templates': CITY_SEARCH_TEMPLATES,
    },
    # 🟡 德国
    'Germany': {
        'cities': ['Berlin', 'Hamburg', 'Munich', 'Cologne', 'Frankfurt', 
                   'Stuttgart', 'Dusseldorf', 'Leipzig', 'Dortmund', 'Essen',
                   'Nuremberg', 'Hanover', 'Bremen', 'Dresden', 'Bonn'],
        'templates': CITY_SEARCH_TEMPLATES,
    },
    # 🟡 西班牙
    'Spain': {
        'cities': ['Madrid', 'Barcelona', 'Valencia', 'Seville', 'Zaragoza',
                   'Malaga', 'Murcia', 'Palma', 'Bilbao', 'Alicante'],
        'templates': CITY_SEARCH_TEMPLATES,
    },
    # 🟡 法国
    'France': {
        'cities': ['Paris', 'Marseille', 'Lyon', 'Toulouse', 'Nice',
                   'Nantes', 'Strasbourg', 'Montpellier', 'Bordeaux', 'Lille'],
        'templates': CITY_SEARCH_TEMPLATES,
    },
    # 🟡 意大利
    'Italy': {
        'cities': ['Rome', 'Milan', 'Naples', 'Turin', 'Florence',
                   'Palermo', 'Genoa', 'Bologna', 'Bari', 'Venice'],
        'templates': CITY_SEARCH_TEMPLATES,
    },
}

# ============ Google Maps URL 生成 ============
def build_gmaps_url(query):
    from urllib.parse import quote
    return f"https://www.google.com/maps/search/{quote(query)}"


def build_queue():
    """构建 URL 队列"""
    queue = []
    
    for country, config in TARGET_CITIES.items():
        for city in config['cities']:
            for template in config['templates']:
                q = template.format(city=city)
                queue.append({
                    'country': country,
                    'city': city,
                    'query': q,
                    'url': build_gmaps_url(q),
                    'status': 'pending',
                })
    
    return queue


def save_queue(queue):
    with open(QUEUE_FILE, 'w', encoding='utf-8') as f:
        json.dump(queue, f, ensure_ascii=False, indent=2)


def load_queue():
    if os.path.exists(QUEUE_FILE):
        with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return build_queue()


# ============ 结果保存 ============
RESULTS_DIR = os.path.join(BASE, '_pm_results')
os.makedirs(RESULTS_DIR, exist_ok=True)


def save_result(country, city, query, businesses):
    """保存到国家文件夹 CSV"""
    if not businesses:
        return 0
    
    safe_cc = re.sub(r'[^\w]', '_', country)
    safe_city = re.sub(r'[^\w]', '_', city)
    country_dir = os.path.join(BASE, safe_cc)
    os.makedirs(country_dir, exist_ok=True)
    
    # 国家主 CSV
    csv_path = os.path.join(country_dir, f'{safe_cc}_pm_energy.csv')
    
    FIELDS = ['country','city','company','phone','category','address','rating','reviews','query','source','first_seen']
    
    existing = []
    if os.path.exists(csv_path):
        with open(csv_path, 'r', encoding='utf-8-sig') as f:
            existing = list(csv.DictReader(f))
    
    existing_keys = {(r.get('company','').lower(), (r.get('phone') or '').lower()) for r in existing}
    
    added = 0
    for biz in businesses:
        key = (biz['name'].lower(), biz['phone'].lower())
        if key not in existing_keys and biz['name']:
            existing_keys.add(key)
            existing.append({
                'country': country, 'city': city,
                'company': biz['name'], 'phone': biz['phone'],
                'category': biz['category'], 'address': biz['address'],
                'rating': biz['rating'], 'reviews': biz['reviews'],
                'query': query, 'source': 'playwright_parallel',
                'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            })
            added += 1
    
    with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(existing)
    
    return added


# ============ 提取 JS — 只保留电动车/储能/电池相关 ============
EXTRACT_JS = """
() => {
    var feed = document.querySelector('[role="feed"]');
    if (!feed) return [];
    var seen = new Set();
    var results = [];
    var items = feed.querySelectorAll('a[href*="/place/"]');
    
    // ✅ 电动车/储能/电池相关关键词 (多语言)
    var ENERGY_KW = [
        'battery','lithium','akku','akkumulator','energiespeicher',
        'energy storage','ess','bess','photovoltaik','photovoltaic',
        'solar','solare','solare panel','solaranlage',
        'ev','electric vehicle','elektroauto','elektromobil','ev charging',
        'charging station','charger','ladeinfrastruktur','ladestation',
        'recycling','recyclage','recycling center','recyclage',
        'wholesale','grosshandel','handel','distributor','dealer','supplier','manufacturer','factory',
        'inverter','wechselrichter','power bank','battery bank',
        'grid storage','power storage','energia','energie',
        // 俄语
        'аккумулятор','батарея','литиев','электромобиль','заряд','энерг',
        // 土耳其语
        'batarya','lityum','elektrikli araba','sarj','enerji depolama',
        // 阿拉伯语
        'بطارية','بطارية ليثيوم','تخزين طاقة','محطة شحن','شركة بطارية',
        // 波兰语
        'akumulator','bateria','producent baterii','magazyn energii','ev charging',
        // 储能系统
        'storage system','energy system','power system','battery system',
        'battery module','battery cell','lfp','lifepo4'
    ];
    
    // ❌ 排除不相关 (餐厅/酒店/医院/银行等)
    var EXCLUDE_KW = [
        'restaurant','cafe','coffee','hotel','bar','pub','club',
        'hospital','clinic','doctor','dentist','pharmacy',
        'school','university','college','academy',
        'bank','insurance','real estate','lawyer','attorney',
        'supermarket','grocery','convenience store','clothing store',
        'beauty','spa','salon','hairdresser',
        'pet shop','veterinary','animal clinic',
        'gym','fitness','yoga','sporting goods'
    ];
    
    for (var i = 0; i < items.length && results.length < 50; i++) {
        var a = items[i];
        var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
        if (!name || seen.has(name.substring(0,30).toLowerCase())) continue;
        
        var card = a.closest('article') || a.parentElement || a;
        var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim();
        var lower = (name + ' ' + text).toLowerCase();
        
        // 🔒 必须包含至少一个电动车/储能/电池关键词
        var matchEnergy = false;
        for (var ek = 0; ek < ENERGY_KW.length; ek++) {
            if (lower.indexOf(ENERGY_KW[ek]) >= 0) { matchEnergy = true; break; }
        }
        if (!matchEnergy) continue;
        
        // 🚫 排除明显不相关的
        var exclude = false;
        for (var xk = 0; xk < EXCLUDE_KW.length; xk++) {
            if (lower.indexOf(EXCLUDE_KW[xk]) >= 0) { exclude = true; break; }
        }
        if (exclude) continue;
        
        seen.add(name.substring(0,30).toLowerCase());
        
        // 提取电话
        var phone = '';
        var pm = text.match(/(?:\\+?\\d[\\d\\s.\\-\\(\\)]{6,}\\d)/);
        if (pm) { var pd = pm[0].replace(/[^\\d+]/g,''); if (pd.length>=7 && pd.length<=15) phone = pm[0].trim(); }
        
        // 分类
        var cat = '';
        if (lower.indexOf('battery')>=0||lower.indexOf('lithium')>=0||lower.indexOf('lfp')>=0||lower.indexOf('lifepo4')>=0||
            lower.indexOf('akku')>=0||lower.indexOf('akkumulator')>=0||lower.indexOf('аккумулятор')>=0||lower.indexOf('батаря')>=0||
            lower.indexOf('batarya')>=0||lower.indexOf('بطارية')>=0||lower.indexOf('bateria')>=0||lower.indexOf('akumulator')>=0)
            cat='储能电池';
        else if (lower.indexOf('energy storage')>=0||lower.indexOf('energiespeicher')>=0||lower.indexOf('ess')>=0||lower.indexOf('bess')>=0||
                 lower.indexOf('enerji depolama')>=0||lower.indexOf('تخزين طاقة')>=0||lower.indexOf('magazyn energii')>=0||
                 lower.indexOf('энерг')>=0||lower.indexOf('grid storage')>=0||lower.indexOf('power storage')>=0)
            cat='储能系统';
        else if (lower.indexOf('solar')>=0||lower.indexOf('photovoltaik')>=0||lower.indexOf('photovoltaic')>=0||
                 lower.indexOf('solare')>=0||lower.indexOf('solaranlage')>=0||lower.indexOf('بطارية شمسية')>=0)
            cat='太阳能';
        else if (lower.indexOf('charging')>=0||lower.indexOf('charge station')>=0||lower.indexOf('ladestation')>=0||lower.indexOf('ladeinfrastruktur')>=0||
                 lower.indexOf('şarj')>=0||lower.indexOf('заряд')>=0||lower.indexOf('محطة شحن')>=0||lower.indexOf('ev charging')>=0)
            cat='EV充电';
        else if (lower.indexOf('electric vehicle')>=0||lower.indexOf('ev ')>=0||lower.indexOf('elektroauto')>=0||lower.indexOf('elektromobil')>=0||
                 lower.indexOf('elektrikli araba')>=0||lower.indexOf('электромобиль')>=0)
            cat='电动车';
        else if (lower.indexOf('recycling')>=0||lower.indexOf('recyclage')>=0||lower.indexOf('wiederverwertung')>=0)
            cat='电池回收';
        else if (lower.indexOf('wholesale')>=0||lower.indexOf('grosshandel')>=0||lower.indexOf('handel')>=0||
                 lower.indexOf('distributor')>=0||lower.indexOf('dealer')>=0||lower.indexOf('supplier')>=0||
                 lower.indexOf('producent')>=0||lower.indexOf('factory')>=0||lower.indexOf('manufacturer')>=0)
            cat='批发分销';
        else
            cat='储能相关';
        
        // 地址
        var addr='';
        var lines=(card.innerText||'').split('\\n').filter(function(l){return l.trim();});
        for(var li=0;li<lines.length;li++){var ll=lines[li].toLowerCase(); if(ll.indexOf('·')>=0||ll.indexOf('straße')>=0||ll.indexOf('ave')>=0||(/\\d/.test(ll)&&ll.length>8)){addr=lines[li].trim();break;}}
        
        results.push({name:name.replace(/\\s*[\\(（].*$/,'').trim().substring(0,150),phone:phone,category:cat,address:addr,rating:'',reviews:''});
    }
    return results;
}
"""


async def process_url(context, queue_item, sem, stats):
    """处理单个 URL"""
    url = queue_item['url']
    country = queue_item['country']
    city = queue_item['city']
    query = queue_item['query']
    
    async with sem:
        page = None
        try:
            page = await context.new_page()
            # 缩短超时到10s，失败快速释放
            await page.goto(url, wait_until='domcontentloaded', timeout=10000)
            await page.wait_for_timeout(3000)
            
            # 滚动减到8次，够用就行
            try:
                for _ in range(8):
                    await page.evaluate("var f=document.querySelector('[role=\"feed\"]'); if(f)f.scrollTop=f.scrollHeight;")
                    await page.wait_for_timeout(200)
            except:
                pass
            
            # 提取
            businesses = await page.evaluate(EXTRACT_JS)
            added = save_result(country, city, query, businesses)
            
            stats['done'] += 1
            stats['added'] += added
            stats['total_biz'] += len(businesses)
            
            # 更新队列状态
            queue_item['status'] = 'done'
            
            if stats['done'] % 20 == 0:
                elapsed = time.time() - stats['start']
                rate = stats['done'] / max(elapsed, 1)
                print(f"  ✅ {stats['done']} URL处理 | +{stats['added']}新企业 | {rate:.1f} URL/s | 累计{stats['total_biz']}家")
            
        except Exception as e:
            stats['done'] += 1
            stats['failed'] += 1
            queue_item['status'] = 'failed'
        finally:
            if page:
                try: await page.close()
                except: pass


async def run_batch_concurrent(batch, concurrency=5):
    """低并发安全模式跑一批 URL — 每批独立浏览器进程防内存泄漏"""
    sem = asyncio.Semaphore(concurrency)
    stats = {'done': 0, 'added': 0, 'total_biz': 0, 'failed': 0, 'start': time.time()}
    
    # 内存控制参数: headless + 禁用图片/插件/扩展
    LAUNCH_ARGS = [
        '--no-sandbox',
        '--disable-setuid-sandbox',
        '--disable-dev-shm-usage',
        '--disable-gpu',
        '--disable-extensions',
        '--disable-plugins',
        '--no-first-run',
        '--no-default-browser-check',
        '--disable-background-networking',
        '--disable-sync',
        '--metrics-recording-only',
    ]
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=LAUNCH_ARGS)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
            viewport={'width': 1280, 'height': 800},
            # 禁用图片请求再省点内存
            extra_http_headers={'Accept-Language': 'en-US,en;q=0.9'},
        )
        # 额外拦截图片请求
        await context.route('**/*.{png,jpg,jpeg,gif,webp,svg,ico}', lambda route: route.abort())
        
        tasks = [process_url(context, item, sem, stats) for item in batch]
        await asyncio.gather(*tasks)
        
        # 彻底释放: context + browser
        await context.close()
        await browser.close()
        # 给 GC 一点时间
        await asyncio.sleep(0.5)
    
    return stats


# ============ 主入口 ============
if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument('--concurrency', type=int, default=30, help='并发数(默认30)')
    parser.add_argument('--countries', type=str, default='', help='逗号分隔国家')
    parser.add_argument('--batch-size', type=int, default=100, help='每批URL数')
    args = parser.parse_args()
    
    print("=" * 70)
    print(f"🚀 Playwright 高并发爬取 | 并发={args.concurrency}")
    print(f"   headless=True | 禁用图片 | 严格能源关键词 | 即抓即存")
    print("=" * 70)
    
    # 1. 构建队列 (保存完整队列副本用于回写)
    if not os.path.exists(QUEUE_FILE):
        print("\n📚 第1步: 生成 URL 队列...")
        queue = build_queue()
        save_queue(queue)
    else:
        queue = load_queue()
        print(f"\n📚 加载已有队列: {len(queue)} URL")
    
    # ⚠️ 保留完整队列用于回写进度，queue是待过滤的工作副本
    import copy
    all_queue = queue  # 引用同一个list，修改会同步
    
    # 过滤国家 (过滤仅影响选择哪些URL来跑，不改变状态回写)
    if args.countries:
        target = [c.strip() for c in args.countries.split(',')]
        queue = [q for q in queue if q['country'] in target]
        print(f"   过滤后: {len(queue)} URL ({args.countries})")
    
    # 统计待处理
    pending = [q for q in queue if q['status'] != 'done']
    print(f"\n📊 本次运行: {len(queue)} URL | 待处理 {len(pending)}")
    
    if not pending:
        print("✅ 本次全部完成!")
        # 但需要保存完整队列
        save_queue(all_queue)
        sys.exit(0)
    
    # 2. 分批并发跑
    CONCURRENCY = args.concurrency
    BATCH_SIZE = args.batch_size
    
    grand_total_added = 0
    grand_total_biz = 0
    start_all = time.time()
    
    for batch_start in range(0, len(pending), BATCH_SIZE):
        batch = pending[batch_start:batch_start + BATCH_SIZE]
        
        print(f"\n{'='*70}")
        print(f"🔄 批次 {batch_start//BATCH_SIZE + 1}: {len(batch)} URL | {CONCURRENCY} 并发")
        print(f"   国家: {set(q['country'] for q in batch)}")
        print(f"{'='*70}")
        
        stats = asyncio.run(run_batch_concurrent(batch, concurrency=CONCURRENCY))
        grand_total_added += stats['added']
        grand_total_biz += stats['total_biz']
        
        # 保存完整队列进度 (all_queue 和 queue 是同一个list引用，修改同步)
        save_queue(all_queue)
        
        elapsed = time.time() - start_all
        rate = (batch_start + len(batch)) / max(elapsed, 1)
        print(f"\n📦 批次完成: +{stats['added']}新企业 | {stats['failed']}失败 | 累计 +{grand_total_added}")
        print(f"   总速度: {rate:.1f} URL/s | 总耗时: {elapsed:.0f}s")
        
        # 暂停一下避免被封
        if batch_start + BATCH_SIZE < len(pending):
            print("   ⏳ 休息 10s 避免反爬...")
            time.sleep(10)
    
    # 3. 最终汇总
    elapsed = time.time() - start_all
    
    # 统计各国家
    country_counts = {}
    for fname in os.listdir(BASE):
        if not os.path.isdir(os.path.join(BASE, fname)):
            continue
        for csv_f in os.listdir(os.path.join(BASE, fname)):
            if csv_f.endswith('_pm_energy.csv'):
                fpath = os.path.join(BASE, fname, csv_f)
                with open(fpath, 'r', encoding='utf-8-sig') as f:
                    count = sum(1 for _ in csv.DictReader(f))
                country_counts[fname] = count
    
    print(f"\n{'='*70}")
    print(f"🎯 全部完成!")
    print(f"   总耗时: {elapsed:.0f}s ({elapsed/60:.1f}min)")
    print(f"   新增企业: +{grand_total_added}")
    print(f"   总提取: {grand_total_biz}")
    print(f"{'='*70}")
    print(f"\n📊 各国 PM 抓取数据量:")
    for cc, cnt in sorted(country_counts.items(), key=lambda x: -x[1]):
        print(f"   {cc:20s}: {cnt:6d}")
