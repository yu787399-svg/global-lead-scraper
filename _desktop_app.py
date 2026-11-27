# -*- coding: utf-8 -*-
"""
全球客户爬虫 — 桌面控制台 (EXE)
================================
双击运行: 打开图形界面
内部模式: --worker ...  (爬虫工作进程, 由界面自动拉起, 勿手动调用)

功能:
  - 三档速度: 低速(小批量) / 中速(批量) / 高速(全速)
  - 数据保存目录自选 (企业 CSV 存到你指定的文件夹)
  - 产品目录切换 + 关键词自定义 (生成新队列)
  - WhatsApp 号码验证集成 (wa.me 检测, 输出有效号码 CSV)
  - 实时统计: 企业数/电话数/速度/ETA/内存/队列进度
"""
import sys, os, gc, json, csv, re, time, ctypes, threading, subprocess, asyncio, random
from collections import deque
from datetime import datetime
from urllib.parse import quote

# ================= 路径 =================
def _app_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

APP = _app_dir()                       # 数据目录: 队列/完成记录/设置/日志

# 打包 EXE 后 Playwright 会找错浏览器目录, 强制指向系统浏览器缓存
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright'))
SETTINGS_FILE = os.path.join(APP, '_console_settings.json')
PID_FILE = os.path.join(APP, '_worker_pids.json')
ENRICH_PID_FILE = os.path.join(APP, '_enricher_pids.json')
WORKER_LOG = os.path.join(APP, '_worker_{i}.log')
ENRICH_LOG = os.path.join(APP, '_enricher.log')
DEFAULT_OUT = os.path.join(APP, '爬取数据')  # 默认保存目录 (可改)

# ================= 三档速度 =================
SPEED_TIERS = {
    'low':  {'label': '低速 (小批量爬取)', 'procs': 1, 'conc': 4,  'ram': '~1.5 GB', 'desc': '1 进程 × 4 并发 = 4 标签页, 适合测试/小批量'},
    'mid':  {'label': '中速 (批量爬取)',   'procs': 2, 'conc': 8,  'ram': '~4 GB',   'desc': '2 进程 × 8 并发 = 16 标签页, 稳定批量'},
    'high': {'label': '高速 (全速爬取)',   'procs': 3, 'conc': 12, 'ram': '~7 GB',   'desc': '3 进程 × 12 并发 = 36 标签页, 全速'},
}

# ================= 设置读写 =================
def load_settings():
    d = {'out_dir': DEFAULT_OUT, 'speed': 'high', 'wa_conc': 20, 'wa_limit': 5000, 'target': 1000000}
    try:
        with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
            d.update(json.load(f))
    except Exception:
        pass
    return d

def save_settings(s):
    try:
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(s, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

# ================= 工具 =================
def free_ram_gb():
    try:
        class M(ctypes.Structure):
            _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                        ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                        ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                        ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                        ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]
        m = M(); m.dwLength = ctypes.sizeof(m)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.ullAvailPhys / (1024**3), m.ullTotalPhys / (1024**3)
    except Exception:
        return 99.0, 99.0

def pid_alive(pid):
    try:
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, int(pid))
        if not h: return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259
    except Exception:
        return False

def read_pids(path=PID_FILE):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return [int(p) for p in json.load(f).get('pids', [])]
    except Exception:
        return []

def write_pids(pids, path=PID_FILE):
    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump({'pids': pids, 'ts': time.time()}, f)
    except Exception:
        pass

def worker_pids():
    return [p for p in read_pids() if pid_alive(p)]

def enricher_pids():
    return [p for p in read_pids(ENRICH_PID_FILE) if pid_alive(p)]

# ================= 内嵌全球城市表 =================
GLOBAL_CITIES = {
    "China": ["Shanghai","Shenzhen","Guangzhou","Beijing","Tianjin","Ningbo","Qingdao","Xiamen","Yiwu","Hangzhou","Chengdu","Chongqing"],
    "Japan": ["Tokyo","Osaka","Nagoya","Yokohama","Kyoto","Fukuoka","Hiroshima"],
    "South_Korea": ["Seoul","Busan","Incheon","Daegu","Gwangju"],
    "Taiwan": ["Taipei","Taoyuan","Kaohsiung","Taichung"],
    "India": ["Mumbai","Delhi","Bangalore","Chennai","Hyderabad","Kolkata","Pune","Ahmedabad"],
    "Thailand": ["Bangkok","Chiang Mai","Phuket","Hat Yai"],
    "Vietnam": ["Hanoi","Ho Chi Minh City","Da Nang","Hai Phong"],
    "Indonesia": ["Jakarta","Surabaya","Bandung","Medan"],
    "Malaysia": ["Kuala Lumpur","Penang","Johor Bahru","Kota Kinabalu"],
    "Philippines": ["Manila","Cebu","Davao","Quezon City"],
    "Singapore": ["Singapore"],
    "Pakistan": ["Karachi","Lahore","Islamabad","Faisalabad"],
    "Bangladesh": ["Dhaka","Chittagong","Sylhet"],
    "Sri_Lanka": ["Colombo","Kandy"],
    "Myanmar": ["Yangon","Mandalay"],
    "Cambodia": ["Phnom Penh","Siem Reap"],
    "Laos": ["Vientiane","Luang Prabang"],
    "Nepal": ["Kathmandu","Pokhara"],
    "UAE": ["Dubai","Abu Dhabi","Sharjah","Al Ain"],
    "Saudi_Arabia": ["Riyadh","Jeddah","Dammam","Khobar","Makkah"],
    "Israel": ["Tel Aviv","Jerusalem","Haifa","Beer Sheva"],
    "Turkey": ["Istanbul","Ankara","Izmir","Bursa","Antalya"],
    "Iran": ["Tehran","Mashhad","Isfahan","Shiraz"],
    "Iraq": ["Baghdad","Basra","Erbil"],
    "Kuwait": ["Kuwait City"],
    "Qatar": ["Doha"],
    "Bahrain": ["Manama"],
    "Oman": ["Muscat","Salalah"],
    "Jordan": ["Amman","Aqaba"],
    "Lebanon": ["Beirut","Tripoli"],
    "Yemen": ["Sana'a","Aden"],
    "Egypt": ["Cairo","Alexandria","Giza","Port Said"],
    "South_Africa": ["Johannesburg","Cape Town","Durban","Pretoria"],
    "Nigeria": ["Lagos","Abuja","Kano","Port Harcourt"],
    "Kenya": ["Nairobi","Mombasa"],
    "Ghana": ["Accra","Kumasi"],
    "Tanzania": ["Dar es Salaam","Arusha"],
    "Ethiopia": ["Addis Ababa"],
    "Morocco": ["Casablanca","Rabat","Marrakech","Tangier"],
    "Algeria": ["Algiers","Oran","Constantine"],
    "Tunisia": ["Tunis","Sousse"],
    "Libya": ["Tripoli","Benghazi"],
    "Zimbabwe": ["Harare","Bulawayo"],
    "Angola": ["Luanda"],
    "Mozambique": ["Maputo","Beira"],
    "Senegal": ["Dakar"],
    "Cameroon": ["Douala","Yaounde"],
    "Uganda": ["Kampala"],
    "Mali": ["Bamako"],
    "Germany": ["Berlin","Hamburg","Munich","Cologne","Frankfurt","Stuttgart","Dusseldorf","Leipzig","Dortmund","Essen","Bremen","Dresden","Nuremberg"],
    "France": ["Paris","Marseille","Lyon","Toulouse","Nice","Nantes","Strasbourg","Montpellier","Bordeaux","Lille"],
    "United_Kingdom": ["London","Manchester","Birmingham","Liverpool","Edinburgh","Glasgow","Leeds","Bristol","Cardiff"],
    "Spain": ["Madrid","Barcelona","Valencia","Seville","Zaragoza","Malaga","Murcia","Palma","Bilbao","Alicante"],
    "Italy": ["Rome","Milan","Naples","Turin","Florence","Palermo","Genoa","Bologna","Bari","Venice"],
    "Netherlands": ["Amsterdam","Rotterdam","The Hague","Utrecht","Eindhoven"],
    "Belgium": ["Brussels","Antwerp","Ghent","Charleroi"],
    "Switzerland": ["Zurich","Geneva","Basel","Lausanne","Bern"],
    "Austria": ["Vienna","Graz","Linz","Innsbruck"],
    "Sweden": ["Stockholm","Gothenburg","Malmo","Uppsala"],
    "Norway": ["Oslo","Bergen","Trondheim","Stavanger"],
    "Denmark": ["Copenhagen","Aarhus","Odense","Aalborg"],
    "Finland": ["Helsinki","Espoo","Tampere","Vantaa","Turku","Oulu"],
    "Poland": ["Warsaw","Krakow","Wroclaw","Poznan","Gdansk","Szczecin","Lublin","Katowice"],
    "Portugal": ["Lisbon","Porto","Braga","Coimbra"],
    "Greece": ["Athens","Thessaloniki","Patras","Heraklion"],
    "Ireland": ["Dublin","Cork","Limerick","Galway"],
    "Czech": ["Prague","Brno","Ostrava","Plzen"],
    "Hungary": ["Budapest","Debrecen","Szeged","Miskolc"],
    "Romania": ["Bucharest","Cluj-Napoca","Timisoara","Iasi","Constanta","Brasov"],
    "Bulgaria": ["Sofia","Plovdiv","Varna","Burgas"],
    "Croatia": ["Zagreb","Split","Dubrovnik","Rijeka"],
    "Serbia": ["Belgrade","Nis","Novi Sad"],
    "Slovakia": ["Bratislava","Kosice"],
    "Slovenia": ["Ljubljana","Maribor"],
    "Ukraine": ["Kyiv","Kharkiv","Odesa","Dnipro","Lviv","Zaporizhzhia"],
    "Belarus": ["Minsk","Gomel","Mogilev","Vitebsk"],
    "Russia": ["Moscow","Saint Petersburg","Novosibirsk","Yekaterinburg","Kazan","Nizhny Novgorod","Chelyabinsk","Samara","Omsk","Rostov-on-Don","Ufa","Krasnoyarsk","Voronezh","Perm","Volgograd","Krasnodar","Tyumen"],
    "United_States": ["New York","Los Angeles","Chicago","Houston","Phoenix","Philadelphia","San Antonio","San Diego","Dallas","San Francisco","Seattle","Boston","Atlanta","Miami","Denver","Portland","Austin","Minneapolis"],
    "Canada": ["Toronto","Vancouver","Montreal","Calgary","Ottawa","Edmonton","Winnipeg","Quebec City"],
    "Mexico": ["Mexico City","Guadalajara","Monterrey","Puebla","Tijuana"],
    "Brazil": ["Sao Paulo","Rio de Janeiro","Belo Horizonte","Salvador","Fortaleza","Curitiba","Recife","Porto Alegre","Manaus"],
    "Argentina": ["Buenos Aires","Cordoba","Rosario","Mendoza"],
    "Chile": ["Santiago","Valparaiso","Concepcion"],
    "Colombia": ["Bogota","Medellin","Cali","Barranquilla"],
    "Peru": ["Lima","Arequipa","Trujillo"],
    "Venezuela": ["Caracas","Maracaibo","Valencia"],
    "Ecuador": ["Quito","Guayaquil"],
    "Bolivia": ["La Paz","Santa Cruz"],
    "Paraguay": ["Asuncion"],
    "Uruguay": ["Montevideo"],
    "Australia": ["Sydney","Melbourne","Brisbane","Perth","Adelaide","Gold Coast","Canberra","Newcastle"],
    "New_Zealand": ["Auckland","Wellington","Christchurch","Hamilton"],
}

DEFAULT_CATEGORIES = [
    {"id": "battery_ev", "name": "电池/电动车/储能",
     "keywords": ["energy storage {city}","battery supplier {city}","lithium battery manufacturer {city}",
                  "battery warehouse {city}","solar battery supplier {city}","EV battery service {city}",
                  "battery distributor {city}","energy storage BESS {city}","electric vehicle supplier {city}",
                  "electric bike battery {city}","EV battery repair {city}","battery wholesale {city}",
                  "battery importer {city}","battery export {city}","energy storage dealer {city}",
                  "battery logistics {city}","battery company {city}","battery factory {city}",
                  "lithium iron phosphate {city}","LFP battery {city}","battery cell {city}",
                  "battery module {city}","inverter supplier {city}","grid energy storage {city}",
                  "power storage system {city}","battery bank {city}","battery shop {city}",
                  "battery store {city}","battery plant {city}","car battery {city}",
                  "electric motorcycle {city}","e-bike dealer {city}","electric scooter {city}",
                  "battery importer China {city}","EV battery export China {city}",
                  "electric vehicle importer China {city}"]},
    {"id": "solar_pv", "name": "光伏/太阳能",
     "keywords": ["solar panel supplier {city}","solar panel manufacturer {city}","photovoltaic system {city}",
                  "solar power company {city}","solar energy installer {city}","PV module supplier {city}",
                  "solar inverter {city}","solar wholesale distributor {city}","solar farm {city}",
                  "rooftop solar {city}","solar EPC {city}","solar panel importer {city}",
                  "solar battery storage {city}","solar equipment {city}","renewable energy company {city}",
                  "solar panel wholesale {city}","off grid solar {city}","solar water heater {city}"]},
    {"id": "charging", "name": "充电桩/充电设备",
     "keywords": ["EV charging station manufacturer {city}","EV charger supplier {city}",
                  "charging station operator {city}","DC fast charger {city}","charging pile {city}",
                  "EV charging equipment {city}","charging station installer {city}",
                  "electric car charging company {city}","charging module {city}",
                  "EV charging distributor {city}","charging station wholesale {city}",
                  "charging infrastructure {city}","supercharger network {city}"]},
    {"id": "battery_recycling", "name": "电池回收/再生",
     "keywords": ["battery recycling {city}","lithium battery recycler {city}","used battery buyer {city}",
                  "battery disposal {city}","battery waste management {city}","lead acid recycling {city}",
                  "EV battery recycling {city}","battery scrap {city}","cobalt recycling {city}",
                  "lithium recovery {city}","battery collection point {city}",
                  "recycling plant battery {city}","spent battery exporter {city}"]},
    {"id": "power_equipment", "name": "电力设备/配电",
     "keywords": ["transformer manufacturer {city}","switchgear supplier {city}","UPS supplier {city}",
                  "power distribution equipment {city}","generator supplier {city}",
                  "electrical equipment wholesale {city}","power cabinet {city}",
                  "low voltage switchgear {city}","electrical panel builder {city}",
                  "diesel generator {city}","voltage regulator {city}","power equipment company {city}"]},
]

CATS_FILE = os.path.join(APP, 'categories.json')

def load_categories():
    try:
        with open(CATS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)['categories']
    except Exception:
        return [dict(c) for c in DEFAULT_CATEGORIES]

def save_categories(cats):
    try:
        with open(CATS_FILE, 'w', encoding='utf-8') as f:
            json.dump({'categories': cats}, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False

def build_queue(keywords, exclude_china=True):
    """按关键词×城市生成新队列, 备份旧队列"""
    seen = set(); n = 0
    out = []
    for country, cities in GLOBAL_CITIES.items():
        if exclude_china and country == 'China':
            continue
        for city in cities:
            for kw in keywords:
                kw = kw.strip()
                if not kw: continue
                q = kw.format(city=city)
                url = f'https://www.google.com/maps/search/{quote(q)}'
                if url in seen: continue
                seen.add(url)
                out.append({'country': country, 'city': city, 'query': q, 'url': url, 'status': 'pending'})
                n += 1
    if os.path.exists(os.path.join(APP, '_global_queue.json')):
        try: os.replace(os.path.join(APP, '_global_queue.json'), os.path.join(APP, '_global_queue.json.bak'))
        except Exception: pass
    with open(os.path.join(APP, '_global_queue.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False)
    return n

# ================= WhatsApp 验证 =================
def _to_e164(raw_phone, country):
    try:
        import _v7
        return _v7.to_e164(raw_phone, country)
    except Exception:
        return ''

class WhatsAppChecker(threading.Thread):
    """wa.me 号码有效性验证 (有效=有 WhatsApp)"""
    def __init__(self, out_dir, conc, limit, on_progress):
        super().__init__(daemon=True)
        self.out_dir = out_dir
        self.conc = max(5, int(conc))
        self.limit = int(limit)
        self.on_progress = on_progress
        self.stop_flag = False
        self.checked = 0; self.valid = 0; self.invalid = 0; self.unknown = 0
        self.total = 0

    def _collect_tasks(self):
        tasks = []; seen = set()
        # 已验证集合
        done_set = set()
        vf = os.path.join(self.out_dir, '_whatsapp_validated.csv')
        try:
            with open(vf, 'r', encoding='utf-8-sig', errors='replace') as f:
                for r in csv.DictReader(f):
                    e = (r.get('e164') or '').strip()
                    if e: done_set.add(e)
        except Exception:
            pass
        for d in sorted(os.listdir(self.out_dir)):
            dp = os.path.join(self.out_dir, d)
            if not os.path.isdir(dp) or d.startswith('_'): continue
            csvp = os.path.join(dp, d + '_energy.csv')
            if not os.path.isfile(csvp): continue
            try:
                with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
                    for row in csv.DictReader(f):
                        phone = (row.get('phone') or '').strip()
                        if not phone: continue
                        e164 = _to_e164(phone, row.get('country', d))
                        if not e164 or e164 in seen or e164 in done_set: continue
                        seen.add(e164)
                        tasks.append({'country': row.get('country', d), 'city': row.get('city', ''),
                                      'company': row.get('company', ''), 'phone': phone, 'e164': e164})
                        if len(tasks) >= self.limit:
                            return tasks
            except Exception:
                pass
        return tasks

    @staticmethod
    def _judge(content):
        cl = content.lower()
        invalid_markers = ['not on whatsapp', "doesn't have whatsapp", 'does not have whatsapp',
                           'no whatsapp', 'invalid phone', 'phone number is not',
                           '此号码未', '不在 whatsapp', '没有使用 whatsapp']
        valid_markers = ['continue to chat', 'messaging', 'chat with', 'profile', 'photo', 'on whatsapp']
        if any(m in cl for m in invalid_markers): return False, 'not_on_whatsapp'
        if any(m in cl for m in valid_markers): return True, 'has_whatsapp'
        if 'login' in cl or 'scan' in cl: return None, 'need_login'
        return False, 'unknown'

    async def _amain(self, tasks):
        from playwright.async_api import async_playwright
        vf = os.path.join(self.out_dir, '_whatsapp_validated.csv')
        sf = os.path.join(self.out_dir, '_whatsapp_valid_only.csv')
        new_valid = not os.path.exists(sf) or os.path.getsize(sf) == 0
        f_v = open(vf, 'a', encoding='utf-8-sig', newline='')
        f_s = open(sf, 'a', encoding='utf-8-sig', newline='')
        w_v = csv.DictWriter(f_v, fieldnames=['country','city','company','phone','e164','valid','status'])
        if os.path.getsize(vf) == 0: w_v.writeheader()
        w_s = csv.writer(f_s)
        if new_valid:
            w_s.writerow(['国家','城市','公司','电话','E.164','WhatsApp链接'])
        self.total = len(tasks)
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu'])
                ctx = await browser.new_context(viewport={'width': 900, 'height': 700})
                sem = asyncio.Semaphore(self.conc)

                async def check(t):
                    async with sem:
                        page = None
                        try:
                            page = await ctx.new_page()
                            await page.goto(f"https://wa.me/{t['e164']}", wait_until='domcontentloaded', timeout=10000)
                            await page.wait_for_timeout(1200)
                            content = await page.content()
                            ok, status = self._judge(content)
                            return ok, status
                        except Exception as ex:
                            return False, f'error_{type(ex).__name__}'
                        finally:
                            if page:
                                try: await asyncio.wait_for(asyncio.shield(page.close()), timeout=5)
                                except Exception:
                                    try: await page.close()
                                    except Exception: pass

                for i in range(0, len(tasks), self.conc):
                    if self.stop_flag: break
                    batch = tasks[i:i+self.conc]
                    results = await asyncio.gather(*[check(t) for t in batch])
                    for t, (ok, status) in zip(batch, results):
                        w_v.writerow({**t, 'valid': '' if ok is None else int(bool(ok)), 'status': status})
                        if ok is True:
                            self.valid += 1
                            url = f"https://wa.me/{t['e164']}?text={quote('你好，我从 Google Maps 找到贵公司')}"
                            w_s.writerow([t['country'], t['city'], t['company'], t['phone'], t['e164'], url])
                        elif ok is None: self.unknown += 1
                        else: self.invalid += 1
                        self.checked += 1
                    f_v.flush(); f_s.flush()
                    self.on_progress(self)
                await browser.close()
        finally:
            f_v.close(); f_s.close()

    def run(self):
        try:
            self.on_progress(self)  # 状态: 准备中
            tasks = self._collect_tasks()
            if not tasks:
                self.on_progress(self); return
            asyncio.run(self._amain(tasks))
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'
        finally:
            self.on_progress(self)

# ================= 实时统计引擎 =================
class StatsEngine(threading.Thread):
    def __init__(self, get_out, on_stats):
        super().__init__(daemon=True)
        self.get_out = get_out
        self.on_stats = on_stats
        self.cache = {}          # csv path -> (mtime, size, rows, phones)
        self.history = deque(maxlen=150)
        self.stop_flag = False

    def _scan_out(self, out_dir):
        rows = phones = 0
        by_country = {}
        if not os.path.isdir(out_dir):
            return 0, 0, {}
        for d in os.listdir(out_dir):
            csvp = os.path.join(out_dir, d, d + '_energy.csv')
            if not os.path.isfile(csvp): continue
            try:
                st = os.stat(csvp)
                key = (st.st_mtime, st.st_size)
                c = self.cache.get(csvp)
                if c and c[0] == key[0] and c[1] == key[1]:
                    r, p = c[2], c[3]
                else:
                    r = p = 0
                    with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
                        reader = csv.DictReader(f)
                        for row in reader:
                            r += 1
                            if (row.get('phone') or '').strip(): p += 1
                    self.cache[csvp] = (key[0], key[1], r, p)
                rows += r; phones += p
                by_country[d] = (r, p)
            except Exception:
                pass
        return rows, phones, by_country

    def _count_done(self):
        p = os.path.join(APP, '_done_urls.log')
        n = 0
        try:
            with open(p, 'rb') as f:
                for _ in f: n += 1
        except Exception:
            pass
        return n

    def run(self):
        while not self.stop_flag:
            try:
                out = self.get_out()
                rows, phones, by_country = self._scan_out(out)
                done = self._count_done()
                free, total_ram = free_ram_gb()
                now = time.time()
                self.history.append((now, rows, phones, done))
                # 5 分钟窗口速率
                base = self.history[0]
                dt = max(now - base[0], 1)
                url_rate = max(0.0, (done - base[3]) / dt)
                co_rate = max(0.0, (rows - base[1]) / dt)
                ph_rate = max(0.0, (phones - base[2]) / dt)
                # 队列
                q_total = q_left = 0
                try:
                    with open(os.path.join(APP, '_global_queue.json'), 'r', encoding='utf-8') as f:
                        q_total = len(json.load(f))
                    q_left = max(0, q_total - done)
                except Exception:
                    pass
                top = sorted(by_country.items(), key=lambda kv: -kv[1][1])[:10]
                self.on_stats({
                    'ts': datetime.now().strftime('%H:%M:%S'),
                    'total': rows, 'phone': phones, 'done': done,
                    'queue_total': q_total, 'queue_left': q_left,
                    'url_rate': url_rate, 'co_rate': co_rate, 'ph_rate': ph_rate,
                    'free_ram': free, 'total_ram': total_ram,
                    'workers': len(worker_pids()),
                    'top': top,
                })
            except Exception:
                pass
            time.sleep(5)

def export_broadcast_numbers(out_dir, only_validated=True):
    """导出可直接粘贴到 WhatsApp Bot 群发框的号码列表。
    Bot 群发框 (public/index.html #manualNumbers) 接受换行/逗号/空格分隔的号码。
    返回 (号码数, 纯号码txt路径, 对照表csv路径)。"""
    entries = []
    seen = set()

    def add(num, company, country, city):
        num = str(num or '').replace('wa.me/', '').strip()
        digits = re.sub(r'[^\d+]', '', num)
        if not digits:
            return
        if not digits.startswith('+'):
            digits = '+' + digits
        if len(digits) < 9 or len(digits) > 16:
            return
        if digits in seen:
            return
        seen.add(digits)
        entries.append((digits, company or '', country or '', city or ''))

    # 1) 优先: 已通过 wa.me 验证的有效号码
    vf = os.path.join(out_dir, '_whatsapp_valid_only.csv')
    used_validated = False
    if only_validated and os.path.isfile(vf):
        with open(vf, 'r', encoding='utf-8-sig', errors='replace') as f:
            for r in csv.DictReader(f):
                e = (r.get('E.164') or r.get('e164') or '').strip()
                add(e, r.get('公司') or r.get('company', ''),
                    r.get('国家') or r.get('country', ''),
                    r.get('城市') or r.get('city', ''))
        used_validated = len(entries) > 0

    # 2) 回退/补充: 各国 CSV 的 whatsapp_link / phone 列
    if not used_validated:
        for d in sorted(os.listdir(out_dir)):
            dp = os.path.join(out_dir, d)
            if not os.path.isdir(dp) or d.startswith('_'):
                continue
            csvp = os.path.join(dp, d + '_energy.csv')
            if not os.path.isfile(csvp):
                continue
            try:
                with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
                    for r in csv.DictReader(f):
                        wa = (r.get('whatsapp_link') or '').strip()
                        ph = (r.get('phone') or '').strip()
                        num = ''
                        if 'wa.me/' in wa:
                            num = wa.split('wa.me/')[1].split('?')[0]
                        elif ph:
                            num = _to_e164(ph, r.get('country', d))
                        if num:
                            add(num, r.get('company', ''), r.get('country', d), r.get('city', ''))
            except Exception:
                pass

    if not entries:
        return 0, None, None
    stamp = datetime.now().strftime('%Y%m%d_%H%M')
    txt = os.path.join(out_dir, f'群发号码_粘贴用_{stamp}.txt')
    csvf = os.path.join(out_dir, f'群发号码_含公司对照_{stamp}.csv')
    with open(txt, 'w', encoding='utf-8') as f:
        f.write('\n'.join(e[0] for e in entries))
    with open(csvf, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['号码(粘贴用)', '公司', '国家', '城市'])
        for e in entries:
            w.writerow(e)
    return len(entries), txt, csvf

def merge_details_into_master(out_dir):
    """把 _details_enriched_p*.csv (多进程分片) 的网站/邮箱/社交/官网电话/评分合并进去重总表。
    生成 总表_精准客户_含详情.csv, 返回(总行, 有网站行, 有邮箱行)。"""
    import glob
    master = os.path.join(out_dir, '总表_精准客户_去重.csv')
    if not os.path.isfile(master):
        return -1, 0, 0
    enr_files = sorted(glob.glob(os.path.join(out_dir, '_details_enriched_p*.csv')))
    enr_files += [os.path.join(out_dir, '_details_enriched.csv')]  # 兼容旧单文件
    emap = {}
    for enr in enr_files:
        if not os.path.isfile(enr):
            continue
        with open(enr, 'r', encoding='utf-8-sig', errors='replace') as f:
            for r in csv.DictReader(f):
                ph = (r.get('phone') or '').strip()
                if ph:
                    emap[ph] = r
    outp = os.path.join(out_dir, '总表_精准客户_含详情.csv')
    n = web = email = 0
    with open(master, 'r', encoding='utf-8-sig', errors='replace') as fin, \
         open(outp, 'w', encoding='utf-8-sig', newline='') as fout:
        reader = csv.DictReader(fin)
        fields = list(reader.fieldnames or [])
        for extra in ('social_media', 'web_phone', 'rating'):
            if extra not in fields:
                fields.append(extra)
        w = csv.DictWriter(fout, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        for row in reader:
            n += 1
            e = emap.get((row.get('phone') or '').strip())
            if e:
                if not (row.get('website') or '').startswith('http') and (e.get('website') or '').startswith('http'):
                    row['website'] = e['website']
                if not (row.get('email') or '').strip() and e.get('email'):
                    row['email'] = e['email']
                if e.get('social_media'):
                    row['social_media'] = e['social_media']
                if e.get('web_phone') and 'web_phone' in fields:
                    row['web_phone'] = e['web_phone']
                if e.get('rating') and 'rating' in fields:
                    row['rating'] = e['rating']
            if (row.get('website') or '').startswith('http'):
                web += 1
            if (row.get('email') or '').strip():
                email += 1
            w.writerow(row)
    return n, web, email

# ================= 工作进程模式 =================
def worker_mode(argv):
    i = argv.index('--worker')
    rest = argv[i+1:]
    if '--enricher' in argv:
        import _enrich_details as en
        rest = [a for a in rest if a != '--enricher']
        sys.argv = ['_enrich_details.py'] + rest
        en.main()
        return
    import _crawl_fast as cf
    sys.argv = ['_crawl_fast.py'] + rest
    cf.main()

# ================= WhatsApp 自检 =================
def wa_smoke_test():
    """1 个号码冒烟测试 (dev 用)"""
    async def _t():
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            b = await p.chromium.launch(headless=True)
            ctx = await b.new_context()
            pg = await ctx.new_page()
            await pg.goto('https://wa.me/8613800138000', wait_until='domcontentloaded', timeout=15000)
            await pg.wait_for_timeout(1500)
            ok, status = WhatsAppChecker._judge(await pg.content())
            print('smoke result:', ok, status)
            await b.close()
    asyncio.run(_t())

# ================= GUI =================
def gui_mode():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox

    S = load_settings()

    root = tk.Tk()
    root.title('全球客户爬虫控制台')
    root.geometry('860x920')
    root.configure(bg='#0f141b')
    root.minsize(780, 780)

    C_BG='#0f141b'; C_PANEL='#171e29'; C_LINE='#2a3547'; C_TXT='#e6ecf5'; C_MUT='#8a97ab'
    C_GRN='#22c55e'; C_RED='#ef4444'; C_CYA='#06b6d4'; C_AMB='#f59e0b'; C_ACC='#3b82f6'

    style = ttk.Style(root)
    try: style.theme_use('clam')
    except Exception: pass
    style.configure('.', background=C_BG, foreground=C_TXT, fieldbackground=C_PANEL)
    style.configure('TFrame', background=C_BG)
    style.configure('Panel.TLabelframe', background=C_PANEL, bordercolor=C_LINE, borderwidth=1)
    style.configure('Panel.TLabelframe.Label', background=C_PANEL, foreground=C_TXT, font=('Microsoft YaHei', 10, 'bold'))
    style.configure('TLabel', background=C_PANEL, foreground=C_TXT, font=('Microsoft YaHei', 9))
    style.configure('TNotebook', background=C_BG, bordercolor=C_LINE)
    style.configure('TNotebook.Tab', background=C_PANEL, foreground=C_TXT, padding=(14, 6))
    style.map('TNotebook.Tab', background=[('selected', C_ACC)])
    style.configure('TButton', background=C_PANEL, foreground=C_TXT, padding=6)
    style.map('TButton', background=[('active', C_ACC)])
    style.configure('TEntry', fieldbackground=C_PANEL, foreground=C_TXT, insertcolor=C_TXT)
    style.configure('TCombobox', fieldbackground=C_PANEL, foreground=C_TXT)
    style.configure('TRadiobutton', background=C_PANEL, foreground=C_TXT)
    style.map('TRadiobutton', background=[('active', C_PANEL)])
    style.configure('Horizontal.TProgressbar', background=C_ACC, troughcolor=C_PANEL, bordercolor=C_PANEL)

    # ---------- 状态栏 ----------
    top = tk.Frame(root, bg=C_BG); top.pack(fill='x', padx=10, pady=(8, 4))
    lbl_state = tk.Label(top, text='● 已停止', bg=C_BG, fg=C_RED, font=('Microsoft YaHei', 12, 'bold'))
    lbl_state.pack(side='left')
    lbl_workers = tk.Label(top, text='', bg=C_BG, fg=C_MUT); lbl_workers.pack(side='left', padx=8)
    lbl_ram = tk.Label(top, text='', bg=C_BG, fg=C_MUT); lbl_ram.pack(side='right')

    def panel(title, pady=4):
        f = ttk.Labelframe(root, text=' ' + title + ' ', style='Panel.TLabelframe')
        f.pack(fill='x', padx=10, pady=pady)
        return f

    # ---------- 速度档位 ----------
    fp = panel('爬取速度')
    speed_var = tk.StringVar(value=S.get('speed', 'high'))
    tier_rows = {}
    for k in ('low', 'mid', 'high'):
        t = SPEED_TIERS[k]
        rb = ttk.Radiobutton(fp, text=f"{t['label']}  —  {t['desc']}  (内存{t['ram']})",
                             value=k, variable=speed_var)
        rb.pack(anchor='w', padx=12, pady=2)
        tier_rows[k] = rb
    brow = tk.Frame(fp, bg=C_PANEL); brow.pack(fill='x', padx=12, pady=6)
    btn_start = tk.Button(brow, text='▶ 启动爬虫', bg=C_ACC, fg='white', relief='flat',
                          font=('Microsoft YaHei', 10, 'bold'), padx=18, pady=4, cursor='hand2')
    btn_start.pack(side='left')
    btn_stop = tk.Button(brow, text='■ 停止爬虫', bg=C_PANEL, fg=C_RED, relief='flat',
                         font=('Microsoft YaHei', 10, 'bold'), padx=18, pady=4, cursor='hand2')
    btn_stop.pack(side='left', padx=8)
    btn_open = tk.Button(brow, text='📂 打开保存目录', bg=C_PANEL, fg=C_TXT, relief='flat', padx=12, cursor='hand2')
    btn_open.pack(side='right')

    # ---------- 保存目录 ----------
    fo = panel('数据保存目录 (企业 CSV 存放位置)')
    orow = tk.Frame(fo, bg=C_PANEL); orow.pack(fill='x', padx=12, pady=6)
    out_var = tk.StringVar(value=S.get('out_dir', DEFAULT_OUT))
    ent_out = ttk.Entry(orow, textvariable=out_var)
    ent_out.pack(side='left', fill='x', expand=True, ipady=3)
    def browse_out():
        d = filedialog.askdirectory(title='选择企业数据保存目录', initialdir=out_var.get() or APP)
        if d:
            out_var.set(os.path.normpath(d)); save_out()
    def save_out(*_):
        S['out_dir'] = out_var.get(); save_settings(S)
        os.makedirs(S['out_dir'], exist_ok=True)
    btn_browse = tk.Button(orow, text='浏览...', bg=C_PANEL, fg=C_TXT, relief='flat', padx=10, command=browse_out, cursor='hand2')
    btn_browse.pack(side='left', padx=(6, 0))
    tk.Label(fo, text='爬取的企业将按 国家/企业CSV 保存到上面目录; WhatsApp 验证结果也存到这里。',
             bg=C_PANEL, fg=C_MUT).pack(anchor='w', padx=12, pady=(0, 6))

    # ---------- 产品目录 ----------
    fc = panel('产品目录 (关键词)')
    cats = load_categories()
    crow = tk.Frame(fc, bg=C_PANEL); crow.pack(fill='x', padx=12, pady=(6, 2))
    cat_names = [c['name'] for c in cats]
    cat_var = tk.StringVar(value=cat_names[0] if cat_names else '')
    cmb = ttk.Combobox(crow, textvariable=cat_var, values=cat_names, state='readonly', width=30)
    cmb.pack(side='left')
    kw_box = tk.Text(fc, height=7, bg='#0b1017', fg=C_TXT, insertbackground=C_TXT,
                     relief='flat', font=('Consolas', 9), wrap='word')
    kw_box.pack(fill='x', padx=12, pady=4)
    def on_cat(*_):
        i = cat_names.index(cat_var.get())
        kw_box.delete('1.0', 'end'); kw_box.insert('1.0', '\n'.join(cats[i]['keywords']))
    cmb.bind('<<ComboboxSelected>>', on_cat)
    on_cat()
    cbtns = tk.Frame(fc, bg=C_PANEL); cbtns.pack(fill='x', padx=12, pady=(2, 8))
    def save_cats():
        i = cat_names.index(cat_var.get())
        cats[i]['keywords'] = [s.strip() for s in kw_box.get('1.0', 'end').splitlines() if s.strip()]
        save_categories(cats)
        log('✅ 目录已保存: ' + cats[i]['name'])
    def do_build():
        if worker_pids():
            messagebox.showwarning('提示', '请先停止爬虫再切换目录'); return
        if not messagebox.askyesno('生成新队列', '将用当前目录关键词生成全新队列\n(旧队列自动备份为 _global_queue.json.bak)\n\n已完成的 URL 不会重复爬。继续?'):
            return
        kws = [s.strip() for s in kw_box.get('1.0', 'end').splitlines() if s.strip()]
        if not kws:
            messagebox.showwarning('提示', '关键词为空'); return
        n = build_queue(kws)
        log(f'✅ 队列已生成: {n:,} URL (产品: {cat_var.get()})')
    tk.Button(cbtns, text='💾 保存关键词', bg=C_PANEL, fg=C_TXT, relief='flat', padx=10, command=save_cats, cursor='hand2').pack(side='left')
    tk.Button(cbtns, text='🔄 生成队列并切换', bg=C_ACC, fg='white', relief='flat', padx=10, command=do_build, cursor='hand2').pack(side='left', padx=8)

    # ---------- 实时统计 ----------
    fs = panel('实时统计')
    srow1 = tk.Frame(fs, bg=C_PANEL); srow1.pack(fill='x', padx=12, pady=(8, 0))
    lbl_total = tk.Label(srow1, text='企业: –', bg=C_PANEL, fg=C_CYA, font=('Microsoft YaHei', 12, 'bold'))
    lbl_total.pack(side='left', padx=(0, 16))
    lbl_phone = tk.Label(srow1, text='电话精准: –', bg=C_PANEL, fg=C_GRN, font=('Microsoft YaHei', 12, 'bold'))
    lbl_phone.pack(side='left', padx=(0, 16))
    lbl_target = tk.Label(srow1, text='目标: 1,000,000', bg=C_PANEL, fg=C_MUT)
    lbl_target.pack(side='left', padx=(0, 16))
    ent_target = ttk.Entry(srow1, width=10)
    ent_target.insert(0, str(S.get('target', 1000000)))
    ent_target.pack(side='left')
    def save_target(*_):
        try: S['target'] = int(ent_target.get())
        except Exception: pass
        save_settings(S)
    ent_target.bind('<FocusOut>', save_target)
    srow2 = tk.Frame(fs, bg=C_PANEL); srow2.pack(fill='x', padx=12, pady=4)
    lbl_rate = tk.Label(srow2, text='速度: –', bg=C_PANEL, fg=C_AMB); lbl_rate.pack(side='left', padx=(0, 14))
    lbl_eta = tk.Label(srow2, text='ETA: –', bg=C_PANEL, fg=C_TXT); lbl_eta.pack(side='left', padx=(0, 14))
    lbl_queue = tk.Label(srow2, text='队列: –', bg=C_PANEL, fg=C_MUT); lbl_queue.pack(side='left')
    prog = ttk.Progressbar(fs, mode='determinate'); prog.pack(fill='x', padx=12, pady=(0, 4))
    lbl_pct = tk.Label(fs, text='', bg=C_PANEL, fg=C_MUT); lbl_pct.pack(anchor='w', padx=12, pady=(0, 6))

    # ---------- WhatsApp 验证 ----------
    fw = panel('WhatsApp 号码验证 (wa.me 检测)')
    wrow1 = tk.Frame(fw, bg=C_PANEL); wrow1.pack(fill='x', padx=12, pady=(8, 2))
    tk.Label(wrow1, text='并发:', bg=C_PANEL, fg=C_MUT).pack(side='left')
    wa_conc_var = tk.StringVar(value=str(S.get('wa_conc', 20)))
    ttk.Spinbox(wrow1, from_=5, to=60, textvariable=wa_conc_var, width=5).pack(side='left', padx=(4, 12))
    tk.Label(wrow1, text='本次上限:', bg=C_PANEL, fg=C_MUT).pack(side='left')
    wa_limit_var = tk.StringVar(value=str(S.get('wa_limit', 5000)))
    ttk.Spinbox(wrow1, from_=100, to=1000000, increment=500, textvariable=wa_limit_var, width=8).pack(side='left', padx=4)
    wa_btn_start = tk.Button(wrow1, text='📱 开始验证', bg=C_GRN, fg='white', relief='flat', padx=12, cursor='hand2')
    wa_btn_start.pack(side='left', padx=(14, 6))
    wa_btn_stop = tk.Button(wrow1, text='停止验证', bg=C_PANEL, fg=C_RED, relief='flat', padx=10, cursor='hand2', state='disabled')
    wa_btn_stop.pack(side='left')
    btn_export = tk.Button(wrow1, text='📤 导出群发号码 (给WhatsApp Bot)', bg=C_ACC, fg='white', relief='flat', padx=12, cursor='hand2')
    btn_export.pack(side='left', padx=(14, 0))
    lbl_wa = tk.Label(fw, text='未运行', bg=C_PANEL, fg=C_MUT, font=('Microsoft YaHei', 10))
    lbl_wa.pack(anchor='w', padx=12, pady=(2, 4))
    wa_prog = ttk.Progressbar(fw, mode='determinate'); wa_prog.pack(fill='x', padx=12, pady=(0, 2))
    tk.Label(fw, text='结果: <保存目录>/_whatsapp_validated.csv (全部) · _whatsapp_valid_only.csv (有效号码+链接)',
             bg=C_PANEL, fg=C_MUT).pack(anchor='w', padx=12, pady=(0, 8))

    checker = [None]
    def wa_progress(c):
        def upd():
            if c.total:
                wa_prog['maximum'] = c.total; wa_prog['value'] = c.checked
                pct = c.checked * 100 // c.total
                lbl_wa.config(text=f"已检 {c.checked:,}/{c.total:,} ({pct}%)  ✅有WhatsApp: {c.valid:,}  ❌无: {c.invalid:,}  ⚪不确定: {c.unknown:,}",
                              fg=C_TXT)
            else:
                lbl_wa.config(text='正在收集号码...', fg=C_AMB)
            if not c.is_alive():
                wa_btn_start.config(state='normal'); wa_btn_stop.config(state='disabled')
                lbl_wa.config(text=lbl_wa.cget('text') + '   ✅ 完成', fg=C_GRN)
                log('📱 WhatsApp 验证完成: 有效 ' + str(c.valid))
        try: root.after(0, upd)
        except Exception: pass
    def wa_start():
        if checker[0] and checker[0].is_alive(): return
        save_out()
        c = WhatsAppChecker(out_var.get(), wa_conc_var.get(), wa_limit_var.get(), wa_progress)
        S['wa_conc'] = int(wa_conc_var.get()); S['wa_limit'] = int(wa_limit_var.get()); save_settings(S)
        checker[0] = c; c.start()
        wa_btn_start.config(state='disabled'); wa_btn_stop.config(state='normal')
        lbl_wa.config(text='启动中...', fg=C_AMB)
    def wa_stop():
        if checker[0]: checker[0].stop_flag = True
        wa_btn_stop.config(state='disabled')
    wa_btn_start.config(command=wa_start); wa_btn_stop.config(command=wa_stop)

    def do_export():
        save_out()
        out = out_var.get()
        n, txt, csvf = export_broadcast_numbers(out, only_validated=True)
        if n == 0:
            messagebox.showinfo('提示', '保存目录里还没有可用号码。\n\n请先: 1) 启动爬虫采集客户  2) 点「开始验证」筛选有效 WhatsApp 号码\n(未验证时也会直接导出全部有电话的客户)')
            return
        msg = f'已导出 {n:,} 个号码到:\n\n{txt}\n\n用法: 打开 WhatsApp Bot → 群发界面 → 把 txt 里的号码整段粘贴到号码输入框 → 写消息 → 发送。'
        log(f'📤 导出群发号码 {n:,} 个 -> {os.path.basename(txt)}')
        if messagebox.askyesno('导出完成', msg + '\n\n是否现在打开保存目录?'):
            try: os.startfile(out)
            except Exception: pass
    btn_export.config(command=do_export)

    # ---------- 日志 ----------
    fl = panel('运行日志')
    log_box = tk.Text(fl, height=8, bg='#0b1017', fg=C_TXT, relief='flat', font=('Consolas', 8))
    log_box.pack(fill='both', expand=True, padx=12, pady=(4, 8))
    def log(msg):
        try:
            log_box.insert('end', f"[{datetime.now().strftime('%H:%M:%S')}] {msg}\n")
            log_box.see('end')
            if float(log_box.index('end-1c').split('.')[0]) > 800:
                log_box.delete('1.0', '200.0')
        except Exception:
            pass

    # ---------- 详情补全 (网站/邮箱/社交) ----------
    fe = panel('详情补全 (点进商家详情页 → 抓 网站/邮箱/社媒/评分)')
    erow1 = tk.Frame(fe, bg=C_PANEL); erow1.pack(fill='x', padx=12, pady=(8, 2))
    tk.Label(erow1, text='并发:', bg=C_PANEL, fg=C_MUT).pack(side='left')
    en_conc_var = tk.StringVar(value='8')
    ttk.Spinbox(erow1, from_=2, to=16, textvariable=en_conc_var, width=5).pack(side='left', padx=(4, 12))
    tk.Label(erow1, text='本次上限(0=全部):', bg=C_PANEL, fg=C_MUT).pack(side='left')
    en_limit_var = tk.StringVar(value='0')
    ttk.Spinbox(erow1, from_=0, to=200000, increment=500, textvariable=en_limit_var, width=8).pack(side='left', padx=4)
    en_btn_start = tk.Button(erow1, text='🔎 开始补全详情', bg=C_AMB, fg='#1a1205', relief='flat', padx=12, cursor='hand2')
    en_btn_start.pack(side='left', padx=(14, 6))
    en_btn_stop = tk.Button(erow1, text='停止', bg=C_PANEL, fg=C_RED, relief='flat', padx=10, cursor='hand2', state='disabled')
    en_btn_stop.pack(side='left')
    en_btn_merge = tk.Button(erow1, text='📊 合并详情到总表', bg=C_ACC, fg='white', relief='flat', padx=12, cursor='hand2')
    en_btn_merge.pack(side='left', padx=(14, 0))
    lbl_en = tk.Label(fe, text='需先有「总表_精准客户_去重.csv」于保存目录', bg=C_PANEL, fg=C_MUT)
    lbl_en.pack(anchor='w', padx=12, pady=(2, 2))
    en_prog = ttk.Progressbar(fe, mode='determinate'); en_prog.pack(fill='x', padx=12, pady=(0, 8))

    def _enrich_paths():
        out = out_var.get()
        return os.path.join(out, '_details_enriched.csv'), out

    def start_enricher():
        if enricher_pids():
            messagebox.showinfo('提示', '详情补全已在运行'); return
        save_out()
        out = out_var.get()
        if not os.path.isfile(os.path.join(out, '总表_精准客户_去重.csv')):
            messagebox.showwarning('提示', '保存目录里没有「总表_精准客户_去重.csv」。\n请先运行爬虫采集并生成去重总表后再补全详情。')
            return
        exe = sys.executable
        frozen = getattr(sys, 'frozen', False)
        self_script = os.path.abspath(__file__) if not frozen else exe
        conc = en_conc_var.get(); limit = en_limit_var.get()
        if frozen:
            cmd = [exe, '--worker', '--enricher', '--concurrency', conc, '--limit', limit,
                   '--base', out, '--out', out]
        else:
            cmd = [exe, self_script, '--worker', '--enricher', '--concurrency', conc, '--limit', limit,
                   '--base', out, '--out', out]
        lf = open(ENRICH_LOG, 'a', encoding='utf-8', errors='replace')
        p = subprocess.Popen(cmd, cwd=APP, stdout=lf, stderr=subprocess.STDOUT,
                             creationflags=0x00000008 | 0x00000200)
        write_pids([p.pid], ENRICH_PID_FILE)
        log(f'🔎 详情补全已启动 (并发 {conc}, PID {p.pid}) → 输出 {out}\\_details_enriched.csv')
        en_btn_start.config(state='disabled'); en_btn_stop.config(state='normal')
        lbl_en.config(text='补全中... 输出 _details_enriched.csv', fg=C_AMB)

    def stop_enricher():
        for pid in enricher_pids():
            try: subprocess.run(['taskkill', '/f', '/t', '/pid', str(pid)], capture_output=True, timeout=20)
            except Exception: pass
        write_pids([], ENRICH_PID_FILE)
        log('⏹ 详情补全已停止')
        en_btn_stop.config(state='disabled')

    def do_merge():
        save_out()
        n, web, em = merge_details_into_master(out_var.get())
        if n < 0:
            messagebox.showwarning('提示', '保存目录里没有去重总表'); return
        log(f'📊 合并完成: 总 {n:,} | 有网站 {web:,} | 有邮箱 {em:,} → 总表_精准客户_含详情.csv')
        messagebox.showinfo('合并完成', f'已生成 总表_精准客户_含详情.csv\n\n总客户 {n:,}\n有网站 {web:,}\n有邮箱 {em:,}')

    en_btn_start.config(command=start_enricher)
    en_btn_stop.config(command=stop_enricher)
    en_btn_merge.config(command=do_merge)

    def poll_enricher():
        running = bool(enricher_pids())
        en_btn_start.config(state='disabled' if running else 'normal')
        en_btn_stop.config(state='normal' if running else 'disabled')
        csvp, _ = _enrich_paths()
        done = 0
        if os.path.isfile(csvp):
            try:
                with open(csvp, 'rb') as f:
                    done = sum(1 for _ in f) - 1
            except Exception:
                done = 0
        if running:
            lbl_en.config(text=f'● 补全中… 已处理 {done:,} 条 (实时写入 _details_enriched.csv)', fg=C_GRN)
        root.after(5000, poll_enricher)
    poll_enricher()

    # ---------- 爬虫启停 ----------
    def refresh_state_buttons():
        running = bool(worker_pids())
        btn_start.config(state='disabled' if running else 'normal')
        btn_stop.config(state='normal' if running else 'disabled')
        lbl_state.config(text='● 运行中' if running else '● 已停止', fg=C_GRN if running else C_RED)
        return running

    def start_crawler():
        if refresh_state_buttons():
            messagebox.showinfo('提示', '爬虫已在运行'); return
        save_out(); save_target()
        tier = SPEED_TIERS[speed_var.get()]
        S['speed'] = speed_var.get(); save_settings(S)
        exe = sys.executable
        frozen = getattr(sys, 'frozen', False)
        self_script = os.path.abspath(__file__) if not frozen else exe
        pids = list(worker_pids())
        logs = []
        for i in range(tier['procs']):
            if frozen:
                cmd = [exe, '--worker', '--process-id', str(i), '--total-processes', str(tier['procs']),
                       '--concurrency', str(tier['conc']), '--base', APP, '--out', out_var.get()]
            else:
                cmd = [exe, self_script, '--worker', '--process-id', str(i), '--total-processes', str(tier['procs']),
                       '--concurrency', str(tier['conc']), '--base', APP, '--out', out_var.get()]
            lf = open(WORKER_LOG.format(i=i), 'a', encoding='utf-8', errors='replace')
            logs.append(lf)
            p = subprocess.Popen(cmd, cwd=APP, stdout=lf, stderr=subprocess.STDOUT,
                                 creationflags=0x00000008 | 0x00000200)
            pids.append(p.pid)
            time.sleep(4)
        write_pids(pids)
        log(f"🚀 已启动 {tier['procs']} 进程 × {tier['conc']} 并发 (PID: {', '.join(map(str, pids))})")
        for lf in logs:
            try: lf.close()
            except Exception: pass
        refresh_state_buttons()

    def stop_crawler():
        pids = worker_pids()
        for pid in pids:
            try: subprocess.run(['taskkill', '/f', '/t', '/pid', str(pid)], capture_output=True, timeout=20)
            except Exception: pass
        write_pids([])
        log(f'⏹ 已停止 {len(pids)} 个爬虫进程')
        root.after(2500, refresh_state_buttons)

    btn_start.config(command=start_crawler)
    btn_stop.config(command=stop_crawler)
    def open_out():
        save_out()
        try: os.startfile(out_var.get())
        except Exception: log('❌ 无法打开目录: ' + out_var.get())
    btn_open.config(command=open_out)
    out_var.trace_add('write', lambda *_: None)

    # ---------- 统计轮询 ----------
    engine = StatsEngine(lambda: out_var.get(), None)
    def on_stats(d):
        def upd():
            try:
                lbl_total.config(text=f"企业: {d['total']:,}")
                lbl_phone.config(text=f"电话精准: {d['phone']:,}")
                lbl_rate.config(text=f"速度: {d['url_rate']:.1f} URL/s · {d['co_rate']:.1f} 企业/s · {d['ph_rate']:.1f} 电话/s")
                lbl_ram.config(text=f"🧠 内存 {d['total_ram']-d['free_ram']:.1f}/{d['total_ram']:.0f} GB")
                lbl_queue.config(text=f"队列: 已爬 {d['done']:,} / 共 {d['queue_total']:,} (剩 {d['queue_left']:,})")
                target = S.get('target', 1000000)
                pct = min(100.0, d['phone'] / target * 100) if target else 0
                prog['value'] = pct
                lbl_pct.config(text=f"电话精准达成率: {pct:.1f}%")
                if d['phone'] >= target:
                    lbl_eta.config(text='ETA: 🎉 已达标')
                elif d['ph_rate'] > 0.01:
                    h = (target - d['phone']) / (d['ph_rate'] * 3600)
                    lbl_eta.config(text=f"ETA: {h:.1f} 小时")
                else:
                    lbl_eta.config(text='ETA: –')
                lbl_workers.config(text=f"{d['workers']} 个爬虫进程")
            except Exception:
                pass
        try: root.after(0, upd)
        except Exception: pass
    engine.on_stats = on_stats
    engine.start()

    # ---------- 工作日志轮显 ----------
    def tail_logs():
        try:
            parts = []
            for i in range(3):
                p = WORKER_LOG.format(i=i)
                if os.path.exists(p):
                    try:
                        with open(p, 'rb') as f:
                            f.seek(0, 2); size = f.tell()
                            f.seek(max(0, size - 1500))
                            txt = f.read().decode('utf-8', 'replace')
                            lines = [l for l in txt.splitlines() if l.strip()][-3:]
                            if lines: parts.append(f"[W{i}] " + lines[-1].strip()[:150])
                    except Exception: pass
            if parts:
                log_box.tag_configure('w', foreground=C_MUT)
                log_box.insert('end', '\n'.join(parts) + '\n', 'w')
                log_box.see('end')
        except Exception: pass
        root.after(5000, tail_logs)

    log('👋 欢迎使用爬虫控制台')
    log(f"数据目录: {APP}")
    log(f"保存目录: {out_var.get()}")
    refresh_state_buttons()
    tail_logs()
    root.mainloop()

# ================= 入口 =================
if __name__ == '__main__':
    if '--worker' in sys.argv:
        worker_mode(sys.argv)
    elif '--wa-smoke' in sys.argv:
        wa_smoke_test()
    else:
        gui_mode()
