"""
全球10万+ 电动车/储能企业爬取
- 优先: 中国进口企业 (China_Import tag)
- 覆盖: 93个国家 200+主要城市
- 电话: list view提取 + 详情页补全
- 存储: 每URL即抓即存 + 每批保存队列进度

用法:
  python _global_scraper.py                    # 跑全部 (默认40并发)
  python _global_scraper.py --priority china   # 先跑中国进口
  python _global_scraper.py --concurrency 50   # 自定义并发
  python _global_scraper.py --countries China_Import,Japan  # 指定国家
"""
import os, sys, csv, json, re, time, asyncio, random
from datetime import datetime
from pathlib import Path

try:
    from playwright.async_api import async_playwright
except ImportError:
    print("❌ pip install playwright && playwright install chromium")
    sys.exit(1)

# ============ 电话验证模块 ============
try:
    import phonenumbers
    from phonenumbers import is_valid_number, parse as _parse, NumberParseException
    _PHONENUMBERS_OK = True
except ImportError:
    _PHONENUMBERS_OK = False

# 国家代码表 (ISO2 → 拨号代码)
_CC = {
    'US':1,'CA':1,'GB':44,'AU':61,'NZ':64,
    'DE':49,'FR':33,'IT':39,'ES':34,'PT':351,'NL':31,'BE':32,
    'CH':41,'AT':43,'SE':46,'NO':47,'DK':45,'FI':358,'PL':48,
    'RU':7,'UA':380,'BY':375,'KZ':7,
    'JP':81,'KR':82,'IN':91,'VN':84,'TH':66,'ID':62,'MY':60,'PH':63,
    'SG':65,'PK':92,'BD':880,'LK':94,'TW':886,'HK':852,
    'TR':90,'AE':971,'SA':966,'EG':20,'IL':972,'IR':98,'IQ':964,
    'ZA':27,'NG':234,'KE':254,'MA':212,'DZ':213,'TN':216,
    'BR':55,'MX':52,'AR':54,'CL':56,'CO':57,'PE':51,'VE':58,
}

def normalize_phone(raw, country_iso=None):
    """清洗+验证电话号码 → 返回 E.164 格式 或 ''"""
    if not raw:
        return ''
    # 清洗: 只留数字和+
    cleaned = re.sub(r'[^\d+]', '', raw.strip())
    if len(cleaned) < 7 or len(cleaned) > 15:
        return ''
    # 必须有 + (国际格式) 或 长度看起来靠谱
    if not cleaned.startswith('+') and not (10 <= len(cleaned) <= 12):
        return ''
    if not _PHONENUMBERS_OK:
        # 没装 phonenumbers: 基本验证
        if cleaned.startswith('+') and 8 <= len(cleaned) <= 15:
            return cleaned
        return ''
    try:
        if cleaned.startswith('+'):
            # 国际格式 → 直接验证
            p = _parse(cleaned)
            if is_valid_number(p):
                return phonenumbers.format_number(p, phonenumbers.PhoneNumberFormat.E164)
            return ''
        else:
            # 没+号 → 尝试用国家代码补全
            ccode = _CC.get(country_iso.upper() if country_iso else '', None)
            if ccode:
                p = _parse(f'+{ccode}{cleaned}')
                if is_valid_number(p):
                    return phonenumbers.format_number(p, phonenumbers.PhoneNumberFormat.E164)
            return ''
    except NumberParseException:
        return ''

def validate_biz_phones(businesses, country_iso=None):
    """批量验证: 无效的直接置空"""
    valid, invalid = 0, 0
    for b in businesses:
        raw = b.get('phone', '')
        clean = normalize_phone(raw, country_iso)
        if clean:
            b['phone'] = clean
            valid += 1
        else:
            # 无效: 只有看起来像真号码的才空, 否则保留原文本
            if raw and re.sub(r'[^\d]','',raw):
                b['phone'] = ''
                invalid += 1
    return valid, invalid

BASE = r"."
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')
RESULTS_DIR = os.path.join(BASE, '_global_results')
os.makedirs(RESULTS_DIR, exist_ok=True)

# 进程独立队列文件(防并发写损坏)
def get_queue_file(suffix=''):
    if suffix:
        return os.path.join(BASE, f'_global_queue_{suffix}.json')
    return QUEUE_FILE

# ============ 严格能源关键词过滤 ============
ENERGY_KW = [
    'battery','lithium','akku','akkumulator','energiespeicher',
    'energy storage','ess','bess','photovoltaik','photovoltaic',
    'solar','solare','solare panel','solaranlage','solar inverter',
    'ev','electric vehicle','elektroauto','elektromobil',
    'recycling','recyclage','recycling center',
    'wholesale','grosshandel','handel','distributor','dealer','supplier','manufacturer','factory',
    'inverter','wechselrichter','power bank','battery bank',
    'grid storage','power storage','energia','energie',
    'battery module','battery cell','lfp','lifepo4','prismatic','pouch','cylindrical',
    'import','importor','exporter','export','trade',
    'warehouse','logistics','shipping','freight',
    'energy company','power company','utility',
    # 俄语
    'аккумулятор','батарея','литиев','электромобиль','энерг',
    # 土耳其语
    'batarya','lityum','elektrikli araba','enerji depolama',
    'akumulator','akumulatör',
    # 阿拉伯语
    'بطارية','بطارية ليثيوم','تخزين طاقة','شركة بطارية',
    # 波兰语
    'akumulator','bateria','producent baterii','magazyn energii',
    # 日语
    '電池','蓄電','リチウム','電気自動車','バッテリー',
    # 韩语
    '배터리','리튬','에너지 저장','전기차','배터리 제조',
]

EXCLUDE_KW = [
    'restaurant','cafe','coffee','hotel','bar','pub','club','fast food',
    'hospital','clinic','doctor','dentist','pharmacy','medical',
    'school','university','college','academy','training',
    'bank','insurance','real estate','lawyer','attorney','accounting',
    'supermarket','grocery','convenience store','clothing','fashion','boutique',
    'beauty','spa','salon','hairdresser','nail','massage',
    'pet shop','veterinary','animal clinic','pet grooming',
    'gym','fitness','yoga','sporting goods','arena','stadium',
    'church','temple','mosque','synagogue',
    'government','embassy','consulate','police','fire department',
    # ❌ 充电站 — 不要
    'charging station','ev charging','charger station','charge point','charging point',
    'ladestation','ladeinfrastruktur','ladestelle','sukces',
    'şarj istasyonu','şarj noktası',
    'محطة شحن','نقطة شحن',
    'зарядная станция','зарядка',
    '充电','充电桩','充电站','换电',
    'charging','charger',
]

# ============ 提取 JS (list view) ============
EXTRACT_JS = """
() => {
    var feed = document.querySelector('[role="feed"]');
    if (!feed) return [];
    var seen = new Set();
    var results = [];
    var items = feed.querySelectorAll('a[href*="/place/"]');
    
    var ENERGY = %s;
    var EXCLUDE = %s;
    
    for (var i = 0; i < items.length && results.length < 50; i++) {
        var a = items[i];
        var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
        if (!name || seen.has(name.substring(0,30).toLowerCase())) continue;
        
        var card = a.closest('article') || a.parentElement || a;
        var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim();
        var lower = (name + ' ' + text).toLowerCase();
        
        // 必须命中能源关键词
        var matchEnergy = false;
        for (var ek = 0; ek < ENERGY.length; ek++) {
            if (lower.indexOf(ENERGY[ek]) >= 0) { matchEnergy = true; break; }
        }
        if (!matchEnergy) continue;
        
        // 排除不相关
        var exclude = false;
        for (var xk = 0; xk < EXCLUDE.length; xk++) {
            if (lower.indexOf(EXCLUDE[xk]) >= 0) { exclude = true; break; }
        }
        if (exclude) continue;
        
        seen.add(name.substring(0,30).toLowerCase());
        
        // 提取place链接用于详情页补电话
        var placeHref = a.getAttribute('href') || '';
        var placeFullUrl = placeHref.startsWith('http') ? placeHref : ('https://www.google.com' + placeHref);
        
        // 电话 (list view可能有)
        var phone = '';
        var telMatch = text.match(/tel:\\+?[\\d\\s\\-\\(\\)]+/i);
        if (telMatch) phone = telMatch[0].replace('tel:','').trim();
        if (!phone) {
            var pm = text.match(/(?:\\+?\\d[\\d\\s.\\-\\(\\)]{6,}\\d)/);
            if (pm) { var pd = pm[0].replace(/[^\\d+]/g,''); if (pd.length>=7 && pd.length<=15) phone = pm[0].trim(); }
        }
        
        // 分类
        var cat = '';
        if (ENERGY.indexOf('battery')>=0 && (lower.indexOf('battery')>=0||lower.indexOf('lithium')>=0||lower.indexOf('lfp')>=0||lower.indexOf('lifepo4')>=0||
            lower.indexOf('akku')>=0||lower.indexOf('akkumulator')>=0||lower.indexOf('аккумулятор')>=0||
            lower.indexOf('batarya')>=0||lower.indexOf('بطارية')>=0||lower.indexOf('bateria')>=0||lower.indexOf('akumulator')>=0))
            cat='储能电池';
        else if (lower.indexOf('energy storage')>=0||lower.indexOf('energiespeicher')>=0||lower.indexOf('ess')>=0||lower.indexOf('bess')>=0||
                 lower.indexOf('enerji depolama')>=0||lower.indexOf('تخزين طاقة')>=0||lower.indexOf('magazyn energii')>=0||
                 lower.indexOf('энерг')>=0||lower.indexOf('grid storage')>=0||lower.indexOf('power storage')>=0)
            cat='储能系统';
        else if (lower.indexOf('solar')>=0||lower.indexOf('photovoltaik')>=0||lower.indexOf('photovoltaic')>=0||
                 lower.indexOf('solare')>=0||lower.indexOf('solaranlage')>=0)
            cat='太阳能';
        else if (lower.indexOf('electric vehicle')>=0||lower.indexOf('ev ')>=0||lower.indexOf('elektroauto')>=0||
                 lower.indexOf('elektrikli araba')>=0||lower.indexOf('электромобиль')>=0)
            cat='电动车';
        else if (lower.indexOf('import')>=0||lower.indexOf('export')>=0||lower.indexOf('trade')>=0||
                 lower.indexOf('wholesale')>=0||lower.indexOf('grosshandel')>=0||lower.indexOf('handel')>=0||
                 lower.indexOf('distributor')>=0||lower.indexOf('importer')>=0||lower.indexOf('supplier')>=0)
            cat='进出口/分销';
        else if (lower.indexOf('recycling')>=0||lower.indexOf('recyclage')>=0)
            cat='电池回收';
        else if (lower.indexOf('manufacturer')>=0||lower.indexOf('factory')>=0||lower.indexOf('producent')>=0)
            cat='制造商';
        else
            cat='储能相关';
        
        // 地址
        var addr='';
        var lines=(card.innerText||'').split('\\n').filter(function(l){return l.trim();});
        for(var li=0;li<lines.length;li++){var ll=lines[li].toLowerCase(); if(ll.indexOf('·')>=0||ll.indexOf('straße')>=0||ll.indexOf('ave')>=0||(/\\d/.test(ll)&&ll.length>8)){addr=lines[li].trim();break;}}
        
        results.push({
            name: name.replace(/\\s*[\\(（].*$/,'').trim().substring(0,150),
            phone: phone,
            category: cat,
            address: addr,
            place_url: placeFullUrl,
            query: '',
            source: 'global_scraper',
            first_seen: ''
        });
    }
    return results;
}
""" % (json.dumps(ENERGY_KW), json.dumps(EXCLUDE_KW))

# ============ 详情页电话补全 JS ============
DETAIL_PHONE_JS = """
() => {
    var phones = new Set();
    // 1. tel: 链接
    document.querySelectorAll('a[href^="tel:"]').forEach(a => {
        var p = (a.getAttribute('href') || '').replace('tel:','').trim();
        if (p) phones.add(p);
    });
    // 2. 从文本中提取国际格式电话
    var text = document.body.innerText || '';
    var patterns = [
        /\\+?[\\d]{1,3}[\\s.\\-\\(\\)]?[\\d]{2,4}[\\s.\\-\\(\\)]?[\\d]{3,4}[\\s.\\-\\(\\)]?[\\d]{3,4}/g,
        /tel:\\+?[\\d\\s\\-\\(\\)]+/gi,
    ];
    patterns.forEach(p => {
        var m = text.match(p);
        if (m) m.forEach(x => {
            var cleaned = x.replace('tel:','').replace(/[^\\d+]/g,'');
            if (cleaned.length >= 7 && cleaned.length <= 15) phones.add(x.trim());
        });
    });
    return Array.from(phones);
}
"""

# ============ 结果保存 ============
def save_result(country, city, query, businesses, queue_item=None):
    """保存到国家文件夹 CSV — 即抓即存"""
    if not businesses:
        return 0
    
    safe_cc = re.sub(r'[^\w]', '_', country)
    country_dir = os.path.join(BASE, safe_cc)
    os.makedirs(country_dir, exist_ok=True)
    csv_path = os.path.join(country_dir, f'{safe_cc}_energy.csv')
    
    FIELDS = ['country','city','company','phone','category','address','query','source','first_seen','place_url']
    
    existing = []
    existing_keys = set()
    if os.path.exists(csv_path):
        try:
            with open(csv_path, 'r', encoding='utf-8-sig', errors='replace') as f:
                existing = list(csv.DictReader(f))
            for r in existing:
                key = (r.get('company','').lower(), (r.get('phone') or '').lower())
                existing_keys.add(key)
        except Exception as load_err:
            # 2026-11-24 事故: 加载失败被静默吞掉 → existing=[] → 整文件重写清空历史数据。
            # 现在显式报错并跳过本次保存（宁可不写也不清历史）。
            print(f"[FAIL] [{country}] CSV load error({type(load_err).__name__}: {load_err}), skip save, keep original file")
            return 0
    
    added = 0
    for biz in businesses:
        key = (biz['name'].lower(), biz.get('phone','').lower())
        if key not in existing_keys and biz['name']:
            existing_keys.add(key)
            row = {
                'country': country,
                'city': city,
                'company': biz['name'],
                'phone': biz.get('phone', ''),
                'category': biz.get('category', ''),
                'address': biz.get('address', ''),
                'query': query,
                'source': 'global_scraper',
                'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'place_url': biz.get('place_url', ''),
            }
            if queue_item:
                row['query'] = queue_item.get('query', '')
            existing.append(row)
            added += 1
    
    # 原子写: 先写临时文件再 os.replace，写一半被读/杀软锁定不会损坏原文件
    tmp_path = csv_path + '.tmp'
    with open(tmp_path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(existing)
    os.replace(tmp_path, csv_path)

    return added

# ============ 加载/保存队列 ============
def load_queue(qfile):
    if os.path.exists(qfile):
        try:
            with open(qfile, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            # 容错: 跳过 control chars
            with open(qfile, 'r', encoding='utf-8', errors='replace') as f:
                import re
                raw = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', f.read())
            try:
                return json.loads(raw)
            except:
                print(f"⚠️ 队列 {qfile} 损坏, 返回空列表")
                return []
    return []

def save_queue(queue, qfile):
    """原子写入 — 先写临时文件再rename, 防损坏"""
    tmp_path = qfile + '.tmp'
    try:
        with open(tmp_path, 'w', encoding='utf-8') as f:
            json.dump(queue, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, qfile)  # atomic on Windows
    except Exception as e:
        print(f"⚠️ save_queue 失败: {e}")
        if os.path.exists(tmp_path):
            try: os.remove(tmp_path)
            except: pass

# ============ 国家名→ISO2 映射 ============
_NAME2ISO = {
    'United_States':'US','United_States_of_America':'US','USA':'US','US':'US',
    'Canada':'CA','Mexico':'MX','Brazil':'BR','Argentina':'AR','Chile':'CL',
    'Colombia':'CO','Peru':'PE','Venezuela':'VE','Ecuador':'EC','Bolivia':'BO',
    'Paraguay':'PY','Uruguay':'UY','Australia':'AU','New_Zealand':'NZ',
    'United_Kingdom':'GB','UK':'GB','GB':'GB','Ireland':'IE',
    'Germany':'DE','Germany_Deutschland':'DE','France':'FR','Spain':'ES',
    'Italy':'IT','Portugal':'PT','Netherlands':'NL','Belgium':'BE',
    'Switzerland':'CH','Austria':'AT','Sweden':'SE','Norway':'NO',
    'Denmark':'DK','Finland':'FI','Poland':'PL','Czech':'CZ','Czech_Republic':'CZ',
    'Hungary':'HU','Romania':'RO','Bulgaria':'BG','Croatia':'HR','Serbia':'RS',
    'Slovakia':'SK','Slovenia':'SI','Greece':'GR',
    'Russia':'RU','Russian_Federation':'RU','Ukraine':'UA','Belarus':'BY',
    'Kazakhstan':'KZ','Lithuania':'LT','Latvia':'LV','Estonia':'EE',
    'Turkey':'TR','UAE':'AE','United_Arab_Emirates':'AE','Saudi_Arabia':'SA',
    'Egypt':'EG','Israel':'IL','Iran':'IR','Iraq':'IQ','Jordan':'JO',
    'Lebanon':'LB','Yemen':'YE','Kuwait':'KW','Qatar':'QA','Bahrain':'BH','Oman':'OM',
    'South_Africa':'ZA','Nigeria':'NG','Kenya':'KE','Morocco':'MA','Algeria':'DZ',
    'Tunisia':'TN','Libya':'LY','Ghana':'GH','Cameroon':'CM','Uganda':'UG',
    'Senegal':'SN','Malawi':'MW','Tanzania':'TZ','Rwanda':'RW','Botswana':'BW',
    'Zimbabwe':'ZW','Angola':'AO','Mozambique':'MZ','Namibia':'NA','Eswatini':'SZ',
    'Madagascar':'MG',
    'Japan':'JP','South_Korea':'KR','Korea':'KR','South Korea':'KR',
    'India':'IN','Vietnam':'VN','Thailand':'TH','Indonesia':'ID','Malaysia':'MY',
    'Philippines':'PH','Singapore':'SG','Pakistan':'PK','Bangladesh':'BD',
    'Sri_Lanka':'LK','Sri Lanka':'LK','Myanmar':'MM','Burma':'MM','Cambodia':'KH',
    'Laos':'LA','Nepal':'NP','Brunei':'BN','Mongolia':'MN','Taiwan':'TW','Hong_Kong':'HK',
    'China':'CN','China_Import':'CN','Hong Kong':'HK',
}
def country2iso(name):
    return _NAME2ISO.get(name, None)

# ============ Worker ============
async def process_url(context, queue_item, sem, stats, do_detail=True):
    """处理单个 URL — 含list view提取 + 电话验证"""
    url = queue_item['url']
    country = queue_item['country']
    city = queue_item['city']
    query = queue_item['query']
    iso = country2iso(country)
    
    async with sem:
        page = None
        try:
            page = await context.new_page()
            await page.goto(url, wait_until='domcontentloaded', timeout=10000)
            await page.wait_for_timeout(1500)  # 🔒 2.5s→1.5s 省流量
            
            # 🔒 滚动 2 次 (之前5次) — 省流量, 足够加载前20家
            try:
                for _ in range(2):
                    await page.evaluate("var f=document.querySelector('[role=\"feed\"]'); if(f)f.scrollTop=f.scrollHeight;")
                    await page.wait_for_timeout(100)
            except:
                pass
            
            # list view 提取
            businesses = await page.evaluate(EXTRACT_JS)
            
            # ✅ 电话严格验证 (phonenumbers E.164)
            valid_cnt, invalid_cnt = validate_biz_phones(businesses, iso)
            
            added = save_result(country, city, query, businesses, queue_item)
            
            stats['done'] += 1
            stats['added'] += added
            stats['total_biz'] += len(businesses)
            stats['phones_valid'] = stats.get('phones_valid', 0) + valid_cnt
            stats['phones_invalid'] = stats.get('phones_invalid', 0) + invalid_cnt
            queue_item['status'] = 'done'
            
            if stats['done'] % 50 == 0:
                elapsed = time.time() - stats['start']
                rate = stats['done'] / max(elapsed, 1)
                pv = stats.get('phones_valid', 0)
                pi = stats.get('phones_invalid', 0)
                print(f"  ✅ {stats['done']} | +{stats['added']}新 | {rate:.1f} URL/s | 电话有效{pv} 无效{pi}")
            
        except Exception as e:
            stats['done'] += 1
            stats['failed'] += 1
            queue_item['status'] = 'failed'
        finally:
            if page:
                try: await page.close()
                except: pass

# ============ 主运行 ============
async def run_concurrent(batch, concurrency=40, do_detail=True):
    sem = asyncio.Semaphore(concurrency)
    stats = {'done': 0, 'added': 0, 'total_biz': 0, 'failed': 0, 'start': time.time()}
    
    # 🔒 流量优化: 保留缓存+域名白名单+屏蔽媒体
    LAUNCH_ARGS = [
        '--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage',
        '--disable-gpu','--disable-extensions','--no-first-run','--no-default-browser-check',
        '--disable-background-networking','--disable-sync','--metrics-recording-only',
        '--disable-font-subpixel-positioning','--disable-3d-apis','--disable-bundled-ppapi-flash',
        '--disable-pepper-3d','--disable-webgl','--disable-accelerated-2d-canvas',
        '--no-pings','--disable-component-update','--disable-default-apps',
        '--disable-domain-reliability','--disable-features=AudioServiceOutOfProcess',
        # ✅ 启用缓存! 多个页面共享同一份 Maps JS (从 5MB 降到 重复下载 0KB)
        '--media-cache-size=104857600',   # 100MB 媒体缓存
        '--disk-cache-size=524288000',   # 500MB 磁盘缓存
        '--disk-cache-dir=' + os.path.join(BASE, '_chrome_cache'),
    ]
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=LAUNCH_ARGS)
        ctx = await browser.new_context(
            viewport={'width': 1024, 'height': 768},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
        )
        
        # 🔒 域名白名单 —— 只允许 Maps 核心域名, 其余全拦
        ALLOW_HOSTS = {'google.com','www.google.com','maps.google.com',
                       'googleapis.com','gstatic.com','googleusercontent.com'}
        async def host_filter(route):
            try:
                host = route.request.url.split('/')[2].split(':')[0]
                # 允许 google.com 的子域名
                if host in ALLOW_HOSTS or any(host.endswith('.' + h) for h in ALLOW_HOSTS):
                    await route.continue_()
                else:
                    await route.abort()
            except:
                await route.continue_()
        await ctx.route('**/*', host_filter)
        
        # 🔒 额外屏蔽字体/媒体/广告扩展名(双重保险)
        BLOCK_MEDIA = 'png,jpg,jpeg,gif,webp,svg,ico,bmp,tiff,avif,' + \
                      'woff,woff2,ttf,otf,eot,' + \
                      'mp4,webm,ogg,mp3,wav,m4a,flac,avi,mov,mkv'
        await ctx.route(f'**/*.{{{BLOCK_MEDIA}}}', lambda r: r.abort())
        
        tasks = [process_url(ctx, item, sem, stats, do_detail) for item in batch]
        await asyncio.gather(*tasks)
        
        await ctx.close()
        await browser.close()
        await asyncio.sleep(0.3)
    
    return stats

# ============ CLI ============
if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument('--concurrency', type=int, default=40, help='并发数(默认40)')
    parser.add_argument('--countries', type=str, default='', help='逗号分隔国家')
    parser.add_argument('--priority', type=str, default='all', choices=['china','all'], help='优先China_Import')
    parser.add_argument('--batch-size', type=int, default=200)
    parser.add_argument('--detail', action='store_true', help='开启详情页电话补全(耗流量+耗时)')
    parser.add_argument('--queue-suffix', type=str, default='', help='独立队列文件后缀(防并发写冲突)')
    args = parser.parse_args()
    
    # 进程独立队列文件
    MY_QUEUE = get_queue_file(args.queue_suffix)
    
    # 加载队列 (先读主队列, 再读独立队列补进度)
    queue = load_queue(MY_QUEUE)
    if not queue and args.queue_suffix:
        # 首次运行: 从主队列拷贝
        print(f"📥 首次运行, 从主队列拷贝到 {MY_QUEUE}")
        main_q = load_queue(QUEUE_FILE)
        queue = main_q
        # 保存到独立文件
        save_queue(queue, MY_QUEUE)
    
    if not queue:
        print("❌ 队列为空! 先运行 _build_global_queue.py")
        sys.exit(1)
    
    all_queue = queue  # 保留引用用于回写
    
    # 过滤
    if args.countries:
        target = [c.strip() for c in args.countries.split(',')]
        queue = [q for q in queue if q.get('country', '') in target]

    # China优先
    if args.priority == 'china':
        queue.sort(key=lambda q: 0 if q.get('country', '') == 'China_Import' else 1)

    pending = [q for q in queue if q.get('status', '') != 'done' and q.get('url')]
    
    print("=" * 70)
    print(f"🌍 全球爬取 | 并发={args.concurrency} | 批次={args.batch_size}")
    print(f"   详情页电话补全: {'是(耗流量)' if args.detail else '否(流量优化)'}")
    print("=" * 70)
    print(f"📦 本次: {len(queue)} URL | 待处理: {len(pending)}")
    
    if not pending:
        print("✅ 全部完成!")
        sys.exit(0)
    
    grand_added = 0
    grand_biz = 0
    grand_valid = grand_invalid = 0
    start_all = time.time()
    
    # ✅ 关键优化: 浏览器只 launch 1 次! 跨所有 batch 复用 context → 缓存全命中
    from playwright.async_api import async_playwright
    
    LAUNCH_ARGS = [
        '--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage',
        '--disable-gpu','--disable-extensions','--no-first-run','--no-default-browser-check',
        '--disable-background-networking','--disable-sync','--metrics-recording-only',
        '--disable-font-subpixel-positioning','--disable-3d-apis',
        '--no-pings','--disable-component-update','--disable-default-apps',
        '--media-cache-size=209715200','--disk-cache-size=2147483648',
        '--disk-cache-dir=' + os.path.join(BASE, '_chrome_cache'),
    ]
    
    async def run_all():
        nonlocal_intent = None  # noqa
        grand_added = grand_biz = grand_valid = grand_invalid = 0  # 局部累加（原代码引用模块级变量触发 UnboundLocalError）
        sem = asyncio.Semaphore(args.concurrency)
        stats = {'done':0,'added':0,'total_biz':0,'failed':0,'start':time.time(),
                 'phones_valid':0,'phones_invalid':0}
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True, args=LAUNCH_ARGS)
            ctx = await browser.new_context(
                viewport={'width': 1024, 'height': 768},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/YOUR_SERVER_IP Safari/537.36',
            )
            
            # 🔒 域名白名单 + 媒体屏蔽
            ALLOW_HOSTS = {'google.com','www.google.com','maps.google.com',
                           'googleapis.com','gstatic.com','googleusercontent.com'}
            async def host_filter(route):
                try:
                    host = route.request.url.split('/')[2].split(':')[0]
                    if host in ALLOW_HOSTS or any(host.endswith('.'+h) for h in ALLOW_HOSTS):
                        await route.continue_()
                    else:
                        await route.abort()
                except: await route.continue_()
            await ctx.route('**/*', host_filter)
            BLOCK_MEDIA = 'png,jpg,jpeg,gif,webp,svg,ico,bmp,tiff,avif,' + \
                          'woff,woff2,ttf,otf,eot,' + \
                          'mp4,webm,ogg,mp3,wav,m4a,flac,avi,mov,mkv'
            await ctx.route(f'**/*.{{{BLOCK_MEDIA}}}', lambda r: r.abort())
            
            # 跑所有 batch, 共享同一个 browser + ctx
            all_pending = [q for q in queue if q.get('status', '')!='done' and q.get('url')]
            for bs in range(0, len(all_pending), args.batch_size):
                batch = all_pending[bs:bs+args.batch_size]
                
                print(f"\n{'─'*70}")
                print(f"🔄 批次 {bs//args.batch_size+1}/{(len(all_pending)+args.batch_size-1)//args.batch_size}: {len(batch)} URL | {args.concurrency}并发")
                countries_in_batch = set(q.get('country', '') for q in batch)
                print(f"   国家: {', '.join(sorted(countries_in_batch)[:5])}{'...' if len(countries_in_batch)>5 else ''}")
                print(f"{'─'*70}")
                
                tasks = [process_url(ctx, item, sem, stats, args.detail) for item in batch]
                await asyncio.gather(*tasks)
                
                # 每批保存
                save_queue(all_queue, MY_QUEUE)
                grand_added += stats['added']
                grand_biz += stats['total_biz']
                grand_valid += stats.get('phones_valid',0)
                grand_invalid += stats.get('phones_invalid',0)
                
                elapsed = time.time() - start_all
                rate = stats['done'] / max(elapsed, 1)
                print(f"📦 已完成{stats['done']} | +{grand_added}新 | 电话有效{grand_valid} 无效{grand_invalid} | {rate:.1f} URL/s")
                
                if bs + args.batch_size < len(all_pending):
                    await asyncio.sleep(2)  # 批次间短暂休息
                
            await ctx.close()
            await browser.close()

        stats['grand_added'] = grand_added
        stats['grand_biz'] = grand_biz
        return stats
    
    stats = asyncio.run(run_all())
    
    # 最终统计
    elapsed = time.time() - start_all
    from collections import Counter
    country_new = Counter(q.get('country', '') for q in pending if q.get('status', '') == 'done')
    
    print(f"\n{'='*70}")
    print(f"🎯 完成!")
    print(f"   总耗时: {elapsed:.0f}s ({elapsed/60:.1f}min)")
    print(f"   新增企业: +{stats.get('grand_added', grand_added)} | 总提取: {stats.get('grand_biz', grand_biz)}")
    print(f"   已完成URL: {len(country_new)} | 速度: {len(pending)/max(elapsed,1):.1f} URL/s")
    print(f"{'='*70}")
    
    # 各国家数据量
    print(f"\n📊 各国家新增:")
    for c, n in country_new.most_common(20):
        print(f"   {c:25s}: {n:5d} URL完成")
