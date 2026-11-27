"""
精准爬虫 v7 — 多进程并行版
2 进程各 25 并发 = 50 总并发（24GB RAM 安全）
源头白名单+黑名单过滤，排除电池回收和充电站
"""
import os, sys, json, csv, re, asyncio, random, time, argparse
from datetime import datetime
from playwright.async_api import async_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
QUEUE = os.path.join(BASE, '_global_queue.json')
DONE = os.path.join(BASE, '_scraped_urls.json')
EXCLUDE_COUNTRIES = {'China', 'China_Import'}
FIELDS = ['country','city','company','phone','email','category','website','address','query','source','first_seen','place_url','whatsapp_link']

# ==================== 白名单 ====================
INCLUDE_KEYWORDS = [
    # 电动车（❌ 已删: electric car, 电动汽车, 电动車, 新能源汽车, 新能源車）
    'electric vehicle', 'ev car', 'bev', 'phev',
    '电动车',  # 保留：可能是电动自行车/电摩的统称
    # 电摩/电驴/滑板车
    'electric motorcycle', 'e-bike', 'ebike', 'e bike', 'e-scooter', 'escooter', 'e scooter',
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
    # 能源设备（Google Maps 行业分类 "Energy equipment and solutions"）
    'energy equipment', 'energy solution', 'energy solutions',
    '能源設備', '能源设备', '能源解決方案', '能源解决方案',
    # ❌ 已删除通用贸易/仓储词（warehouse/importer/distributor/wholesaler/經銷/倉庫/批發 等）：
    #   这些词会放行汽车经销商、摩托车行、冷库、普通进出口公司。
    #   真目标（电池/储能/电动车批发商）名称或分类里必有行业锚点词（battery/储能/electric...）。
    #   保留下面"批发/贸易 + 行业词"的组合短语（自带行业锚点）。
    # 🆕 批发市场电动车（用户要求）
    'wholesale electric', 'wholesale ev', 'electric vehicle market',
    '电动车批发市场', '电动车批發市場', '电摩批发市场', '电摩批發市場',
    '电动自行车批发市场', '电动滑板车批发市场',
    # 🆕 贸易城市+电动车/储能（用户要求）— 只保留带行业锚点的组合短语
    'electric vehicle trade', 'ev trade', 'energy storage trade',
    '电动车贸易', '電動車貿易', '储能贸易', '儲能貿易',
    # 🌍 多语言精准词（德/西/葡/法/意/俄/土/阿/印尼）
    # 德语
    'energiespeicher', 'batteriespeicher', 'stromspeicher', 'photovoltaik',
    'solaranlage', 'lithiumbatterie', 'lithium ionen', 'batterien',
    # 西语 / 葡语
    'almacenamiento de energia', 'almacenamiento de energía',
    'bateria de litio', 'batería de litio', 'bateria de litio', 'bateria de lítio',
    'bateria', 'batería',  # 西/葡语"电池"（自动补 baterias 复数）
    'panel solar', 'painel solar', 'energia solar', 'energía solar',
    'vehiculo electrico', 'vehículo eléctrico', 'veiculo eletrico', 'veículo elétrico',
    'bicicleta electrica', 'bicicleta eléctrica', 'bicicleta eletrica', 'bicicleta elétrica',
    'patinete electrico', 'patinete eléctrico', 'patinete eletrico',
    'scooter electrico', 'scooter eléctrico', 'moto electrica', 'moto elétrica',
    # 法语 / 意语
    "stockage d'energie", "stockage d'énergie", 'batterie au lithium', 'batterie',
    'vehicule electrique', 'véhicule électrique', 'velo electrique', 'vélo électrique',
    "panneau solaire",
    'accumulo di energia', 'batteria al litio', 'batteria', 'veicolo elettrico',
    'bici elettrica', 'pannello solare',
    # 俄语
    'накопитель энергии', 'литиевая батарея', 'литиевый аккумулятор',
    'солнечная панель', 'электромобиль', 'электровелосипед', 'электросамокат',
    # 土耳其语
    'enerji depolama', 'lityum pil', 'gunes paneli', 'güneş paneli',
    'elektrikli scooter', 'elektrikli bisiklet',
    # 阿拉伯语
    'تخزين الطاقة', 'بطارية ليثيوم', 'بطارية', 'بطاريات', 'الطاقة الشمسية',
    # 印尼语
    'penyimpanan energi', 'baterai lithium', 'baterai', 'panel surya',
    # 🆕 独立行业锚点词 (v6: 很多公司只叫 XX Solar / XX Lithium / XX Inverter)
    'solar', 'lithium', 'lifepo4', 'li ion', 'inverter', 'powerwall',
    'renewable energy', 'new energy', 'clean energy', 'green energy',
    'electric mobility', 'e-mobility', 'e mobility', 'off-grid', 'off grid',
    'golf car', 'golf cart', 'accumulator', 'energy company',
    '電動', '光电', '光電', '發電機', '发电机', '電單車', '逆变器', '逆變器',
    '蓄电池', '蓄電池', '新能源', '锂电', '鋰電',
    # 日韩泰越阿
    'バッテリー', '太陽光', '蓄電', 'リチウム', 'ソーラー',
    '배터리', '태양광', '리튬', '전기자전거', '전기스쿠터', '에너지저장',
    'แบตเตอรี่', 'โซล่า', 'เซลล์แสงอาทิตย์', 'ลิเธียม', 'รถไฟฟ้า', 'อินเวอร์เตอร์',
    'nang luong mat troi', 'dien mat troi', 'pin lithium', 'pin nang luong',
    'طاقة شمسية', 'شمسية', 'ليثيوم', 'انفرتر', 'طاقة جديدة',
    'аккумулятор', 'батаре', 'солнечн', 'литиев', 'инвертор', 'зарядн',
    'solar speicher', 'solarmodul', 'wechselrichter',
    # 🆕 进出口/贸易/批发/分销/供应商 (用户明确: 进出口公司全部保留)
    'import', 'export', 'importer', 'exporter', 'importing', 'exporting',
    'trading', 'trader', 'wholesale', 'wholesaler',
    'distributor', 'distribution', 'supplier', 'import export',
    'mayorista', 'importador', 'exportador', 'distribuidora', 'atacadista',
    'grossiste', 'importateur', 'exportateur', 'toptan', 'ithalat', 'ihracat', 'ticaret',
    'импорт', 'экспорт', 'оптов', 'поставщик', 'торгов',
    '卸売', '卸問屋', '問屋', '수입', '수출', '무역', '도매', '유통',
    'นำเข้า', 'ส่งออก', 'ขายส่ง', 'ตัวแทนจำหน่าย',
    'nhap khau', 'xuat khau', 'ban buon', 'nha phan phoi', 'thuong mai',
    'استيراد', 'تصدير', 'تجار', 'بالجملة', 'موزع', 'توريد',
    '进出口', '進出口', '进口', '進口', '出口',
    '贸易', '貿易', '商贸', '商貿', '国际贸易', '國際貿易',
    '批发', '批發', '分销', '分銷', '供应商', '供應商', '供货',
    '经销商', '經銷商', '貿易商', '能源設備',
]

# ==================== 黑名单 (v6扩充: 品牌经销/生活服务/搬家/物流等) ====================
EXCLUDE_KEYWORDS = [
    # 充电站
    'charging station', 'ev charging', 'supercharger', 'charger', 'chargepoint',
    '充电桩', '充電站', '充電樁', '充电站', '加電站', 'hydrogen station',
    # 餐饮
    'restaurant', 'coffee shop', 'coffee', 'cafe', 'starbucks', 'pizza', 'burger',
    'bakery', 'sushi', 'kebab', 'donut', 'cafeteria', 'ice cream', 'pastry',
    'grill', 'tea house',
    '咖啡', '餐廳', '餐厅', '餐飲', '餐饮', '酒吧', '茶飲', '茶饮', '麵包', '面包',
    '美食', '烤肉',
    # 燃油车品牌 (命中即弃, 用户明确不要)
    'bmw', 'toyota', 'honda', 'hyundai', 'ford', 'mercedes', 'benz', 'nissan',
    'audi', 'volkswagen', 'kia', 'mazda', 'subaru', 'lexus', 'jeep', 'dodge',
    'chevrolet', 'chevy', 'opel', 'peugeot', 'renault', 'fiat', 'suzuki', 'isuzu',
    'ssangyong', 'perodua', 'proton', 'daihatsu',
    '寶馬', '宝马', '奔馳', '奔驰', '豐田', '丰田', '本田', '現代', '现代',
    '日產', '日产', '大眾', '大众', '奧迪', '起亞', '馬自達', '凌志', '雷諾', '福士',
    # 汽车经销/租赁/轮胎/汽修/零件/拖车
    'car dealer', 'auto dealer', 'used car', 'car rental', 'rent a car',
    'car dealership', 'auto dealership', 'tire shop', 'tyre shop',
    'auto parts', 'truck dealer', 'towing', 'wrecker', 'roadside assistance',
    'car wash', 'auto repair', 'car repair', 'auto body shop',
    'gas station', 'fuel station', 'petrol', 'filling station',
    '汽車經銷', '汽车经销', '汽車銷售', '汽車租賃', '汽车租赁', '租車',
    '輪胎', '轮胎', '汽修', '汽車修理', '汽車維修', '汽车维修',
    '汽車零件', '汽车零件', '貨車經銷', '货车经销',
    '拖車', '拖车', '道路救援', '汽車報銷', '汽车报废', '車行', '二手車', '加油站',
    '汽車美容', 'oil change', '更換機油', '更换机油',
    # 搬家/废物/垃圾
    'moving company', 'moving service', 'movers', 'removal', 'junk',
    'waste management', 'dumpster', 'rubbish', 'garbage', 'scrap',
    '搬家', '搬屋', '搬運', '廢物', '废物', '垃圾',
    # 手机/电脑/相机/电子维修
    'phone store', 'phone repair', 'mobile phone', 'cellphone',
    'computer store', 'computer shop', 'computer repair', 'laptop repair',
    'electronics repair', 'camera shop', 'camera store',
    '電腦店', '手機店', '手機維修', '手机维修', '手機專門', '手机专卖',
    '相機店', '相机店', '相機專賣', '電器維修', '电器维修',
    # 超市/百货/杂货/五金/便利
    'supermarket', 'grocery store', 'grocery', 'hypermarket', 'walmart', 'costco',
    'department store', 'convenience store', 'shopping mall', 'shopping center',
    'retail store', 'hardware store', 'hardware shop',
    '超級市場', '超市', '便利店', '百貨公司', '百货公司', '特賣場', '雜貨',
    '五金店', '五金行', '五金舖', '商場', '商场', '購物中心', '购物中心',
    # 服装/美业/酒店/医疗/教育/宗教/宠物
    'boutique', 'fashion store', 'clothing store', 'tailor',
    'beauty salon', 'barber', 'hair styl', 'nail salon', 'spa', 'massage',
    'hotel', 'motel', 'hostel',
    'hospital', 'clinic', 'pharmacy', 'drugstore', 'dental', 'dentist',
    'school', 'kindergarten', 'university', 'college', 'church', 'mosque',
    'pet store', 'florist',
    '美容院', '美髮', '理发', '美甲', '按摩', '酒店', '賓館',
    '服裝店', '时装店', '時裝店', '診所', '诊所', '藥局', '药店',
    '醫生', '医生', '學校', '学校', '教堂',
    # 物流/货代/仓储(非储能)/报关
    'logistics', 'freight', 'courier', 'trucking', 'customs broker',
    'shipping company', 'cold store', 'self storage',
    '物流', '貨運', '货运', '快遞', '快递', '報關', '冷凍倉', '冷库', '迷你自存倉',
    # 暖通/电工/家电安装
    'air conditioning', 'air conditioner', 'hvac', 'heating and air',
    '冷氣工程', '冷气工程', '空調工程', '空调工程', '暖通', '電匠', 'electrician',
    '電器安裝', '电器安装', 'home appliance', 'appliance store', '電器舖',
    # 其他无关零售/服务
    'sporting goods', 'sports store', 'fitness equipment store', 'toy store', 'toys',
    'furniture store', 'gift shop', 'watch store', 'clock store', 'lighting store',
    'jewelry', 'jewellery', 'music store', 'vape', 'electronics store',
    'office supply', 'office supplies', 'building material', 'tool shop', 'tool store',
    'travel agency', 'event management', 'cleaning service', 'family automation',
    'toy store', 'boat dealer', 'marine supply', 'railway equipment',
    'bank', 'atm', 'lawyer', 'law firm', 'real estate', 'realtor', 'gym',
    'fitness center', 'postal service',
    '運動用品', '玩具', '禮品', '礼品', '鐘錶', '钟表', '燈飾店', '灯饰店',
    '珠寶', '樂器店', '電子煙', '电子烟', '辦公用品', '办公用品', '建材',
    '工具店', '旅行社', '活動管理', '家庭清潔', '家庭清洁', '家庭自動化', '家庭自动化',
    '船隻經銷', '船只经销', '海事用品', '鐵路設備', '磅秤', '郵寄', '邮寄', '夜冷',
    # 自行车(非电动; is_relevant会先保护 e-bike/electric bike 文本)
    'bike shop', 'bike store', 'bike rental', 'bike repair',
    'bicycle shop', 'bicycle store', 'bicycle rental', 'bicicleter',
    '單車舖', '单车铺', '單車店', '自行车店', '單車租借', '單車維修', '自行车维修',
    # 回收
    'recycling', 'recycler', '回收',
    # 防 distributor/wholesale/trade 误放行的其他行业防护词
    'self-storage', 'mini storage', 'mini-storage',
    '迷你仓储', '迷你倉儲', '冷冻仓', '冷藏', '貨櫃場', '货柜场',
    'cold storage', 'cold chain', 'coldstore', 'container depot', 'freight forwarder',
    'beverage', 'food', 'catering', 'butcher',
    'apparel', 'garment', 'textile', 'clothing', 'fabric',
    'cosmetic', 'perfume',
    'shoe store', 'shoes store', 'footwear',
    'bookstore', 'book shop', 'flower shop',
    'agriculture', 'farm supply', 'fertilizer', 'pesticide',
]

# ==================== 精准关键词匹配（词边界 + 中英文分别处理） ====================
def _is_ascii(s):
    try:
        return all(ord(c) < 128 for c in s)
    except:
        return False

def _kw_variants(kw):
    """英文关键词自动补复数形式；中文原样返回"""
    vars = {kw}
    if not _is_ascii(kw):
        return vars
    if kw.endswith('y') and len(kw) > 2 and kw[-2] not in 'aeiou':
        vars.add(kw[:-1] + 'ies')   # battery -> batteries
    else:
        vars.add(kw + 's')          # scooter -> scooters
    vars.add(kw + 'es')
    return vars

def _build_kw_regex(keywords):
    pats, cjk = [], []
    for kw in keywords:
        kw = kw.lower().strip()
        if not kw:
            continue
        if _is_ascii(kw):
            for v in _kw_variants(kw):
                pats.append(re.escape(v))
        else:
            cjk.append(kw)
    rx = None
    if pats:
        # 前后必须是 非字母数字边界（防止 bev 命中 beverage、spa 命中 space）
        rx = re.compile(r'(?<![a-z0-9])(?:' + '|'.join(pats) + r')(?![a-z0-9])')
    return rx, cjk

_INC_RX, _INC_CJK = _build_kw_regex(INCLUDE_KEYWORDS)
_EXC_RX, _EXC_CJK = _build_kw_regex(EXCLUDE_KEYWORDS)

def _kw_hit(rx, cjk_list, text):
    if rx:
        m = rx.search(text)
        if m:
            return m.group(0)
    for kw in cjk_list:
        if kw in text:
            return kw
    return None

_EVBIKE_RX = re.compile(
    r"e[\s\-]?bike|e[\s\-]?bicycle|electric[\s\-]+(?:bike|bicycle)|"
    "電動自行車|电动自行车|電動單車|电动单车|電動腳踏車|电动脚踏车|ebike"
)

def is_relevant(company, category, address='', query=''):
    # ⚠️ 精准匹配：只看【公司名 + 分类】
    #   不含 query（搜索词本身全是关键词，会导致 100% 误放行）
    #   不含 address（路名如 Solar Ave / Battery Park 会误匹配）
    text = ((company or '') + ' ' + (category or '')).lower()
    # 保护: 黑名单用"替换后文本"(e-bike不被bike shop误杀), 白名单用原文(仍可命中e-bike)
    safe_text = _EVBIKE_RX.sub(' zevbike ', text)
    hit = _kw_hit(_EXC_RX, _EXC_CJK, safe_text)
    if hit:
        return False, f'BLACKLIST:{hit}'
    hit = _kw_hit(_INC_RX, _INC_CJK, text)
    if hit:
        return True, hit
    return False, 'no_match'

# ==================== 国家电话代码（E.164 归一化，用于生成有效 wa.me 链接） ====================
COUNTRY_CODE = {
    'Algeria':'213','Angola':'244','Austria':'43','Bahrain':'973','Belarus':'375',
    'Belgium':'32','Bolivia':'591','Brazil':'55','Bulgaria':'359','Cambodia':'855',
    'Cameroon':'237','Canada':'1','Chile':'56','Colombia':'57','Croatia':'385',
    'Czech':'420','Czech_Republic':'420','Denmark':'45','Ecuador':'593','Egypt':'20',
    'Ethiopia':'251','Fiji':'679','Finland':'358','France':'33','Germany':'49',
    'Ghana':'233','Greece':'30','Hungary':'36','India':'91','Iran':'98','Iraq':'964',
    'Ireland':'353','Israel':'972','Italy':'39','Japan':'81','Jordan':'962',
    'Kenya':'254','Kuwait':'965','Laos':'856','Lebanon':'961','Libya':'218',
    'Malaysia':'60','Mali':'223','Mexico':'52','Morocco':'212','Myanmar':'95',
    'Nepal':'977','Nigeria':'234','North_Korea':'850','Norway':'47','Oman':'968',
    'Pakistan':'92','Paraguay':'595','Peru':'51','Poland':'48','Portugal':'351',
    'Qatar':'974','Romania':'40','Russia':'7','Senegal':'221','Serbia':'381',
    'Slovakia':'421','Slovenia':'386','South_Africa':'27','Spain':'34','Sudan':'249',
    'Sweden':'46','Taiwan':'886','Tanzania':'255','Thailand':'66','Tunisia':'216',
    'Turkey':'90','UAE':'971','Uganda':'256','Ukraine':'380','Uruguay':'598',
    'Vietnam':'84','Yemen':'967','Zimbabwe':'263',
    'United_States':'1','United_Kingdom':'44','UK':'44','Australia':'61',
    'New_Zealand':'64','Singapore':'65','Indonesia':'62','Philippines':'63',
    'Bangladesh':'880','Saudi_Arabia':'966','Netherlands':'31','Switzerland':'41',
    'South_Korea':'82','Korea':'82','Hong_Kong':'852','China':'86','Kazakhstan':'7',
}

def to_e164(raw_phone, country):
    """把任意格式号码归一化为 E.164 纯数字（无 +），无法可靠归一化返回 ''"""
    if not raw_phone:
        return ''
    s = re.sub(r'[^\d+]', '', str(raw_phone))
    if s.startswith('+'):
        digits = s[1:]
        return digits if digits.isdigit() and 8 <= len(digits) <= 15 else ''
    digits = re.sub(r'\D', '', s)
    if len(digits) < 7:
        return ''
    code = COUNTRY_CODE.get(country, '')
    if code:
        if digits.startswith(code) and 8 <= len(digits) <= 15:
            return digits
        cand = code + digits.lstrip('0')
        if 8 <= len(cand) <= 15:
            return cand
    return digits if 8 <= len(digits) <= 15 else ''

# ==================== 商家去重（跨查询/跨进程，防同一商家重复入库） ====================
SEEN = os.path.join(BASE, '_seen_biz.json')
_SEEN_KEYS = set()

def _biz_key(country, company, e164):
    """有电话用 E.164 号码去重；没电话用 国家+归一化公司名 去重"""
    if e164:
        return 'p:' + e164
    norm = re.sub(r'[^a-z0-9\u4e00-\u9fff]+', '', (company or '').lower())[:50]
    return 'n:' + (country or '').lower() + '|' + norm

def seed_seen_keys():
    """启动时：读 _seen_biz.json + 从所有国家主 CSV 回填历史 key"""
    keys = set()
    if os.path.exists(SEEN):
        try:
            with open(SEEN, 'r', encoding='utf-8') as f:
                keys = set(json.load(f))
        except: pass
    n_csv = 0
    import glob as _glob
    for f in _glob.glob(os.path.join(BASE, '*', '*_energy.csv')):
        bn = os.path.basename(f)
        if '_pm_' in bn or '_ebike_' in bn:
            continue  # 只看主文件
        country = os.path.basename(os.path.dirname(f))
        try:
            with open(f, 'r', encoding='utf-8-sig', newline='') as fh:
                for r in csv.reader(fh):
                    if len(r) < 13 or r[2] == 'company':
                        continue
                    keys.add(_biz_key(country, r[2], to_e164(r[3], country)))
                    n_csv += 1
        except: pass
    print(f"[PID {os.getpid():5d}] 去重库加载 {len(keys):,} 个商家（CSV 回填 {n_csv:,} 行）")
    return keys

def save_seen_keys():
    """多进程合并写（先读盘并集再落盘）"""
    try:
        existing = set()
        if os.path.exists(SEEN):
            try:
                with open(SEEN, 'r', encoding='utf-8') as f:
                    existing = set(json.load(f))
            except: pass
        merged = existing | _SEEN_KEYS
        tmp = SEEN + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(list(merged), f)
        os.replace(tmp, SEEN)
    except: pass

# ==================== 提取 JS（号码升级版 v2） ====================
EXTRACT = """(async () => {
    // 先找 feed，找不到就用整个页面（Google 改版）
    var feed = document.querySelector('[role="feed"]');
    if (!feed) feed = document.querySelector('div[aria-label*="Results"], div[aria-label*="result"], #pane');
    if (!feed) feed = document.body;
    var seen = new Set(); var results = [];
    // 自适应深度滚动：结果不再新增就提前结束（单页最多榨取100个商家）
    var lastN = 0, stale = 0;
    for (var i = 0; i < 10; i++) {
        feed.scrollTop = feed.scrollHeight;
        await new Promise(r => setTimeout(r, 350));
        var n = document.querySelectorAll('a[href*="/place/"]').length;
        if (n <= lastN) { stale++; if (stale >= 2) break; } else { stale = 0; lastN = n; }
    }
    var items = feed.querySelectorAll('a[href*="/place/"]');
    if (items.length === 0) items = document.querySelectorAll('a[href*="/place/"]');
    var phoneRe = /(?:\\+?\\d{1,3}[\\s\\-]?)?\\(?\\d{2,4}\\)?[\\s\\-]?\\d{3,4}[\\s\\-]?\\d{3,4}/;
    for (var i = 0; i < items.length && results.length < 100; i++) {
        var a = items[i];
        var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
        if (!name || seen.has(name.substring(0,30).toLowerCase())) continue;
        var card = a.closest('article') || a.closest('[data-review-id]') || a.parentElement || a;
        var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim();
        
        // ===== 号码提取（5 层策略，一层比一层宽松） =====
        var phone = '';
        // 1. 找 tel: 链接（最可靠！）
        var telA = card.querySelector('a[href^="tel:"]');
        if (telA) {
            var h = telA.getAttribute('href') || '';
            phone = h.replace('tel:','').replace(/[^\\d+]/g,'').substring(0,30);
        }
        // 2. 找 data-item-id="phone" 按钮
        if (!phone) {
            var phoneBtn = card.querySelector('[data-item-id="phone"]');
            if (phoneBtn) {
                var pText = phoneBtn.innerText || phoneBtn.getAttribute('aria-label') || '';
                var pm2 = pText.match(phoneRe);
                if (pm2) phone = pm2[0].replace(/[^\\d+\\s\\-()]/g,'').trim().substring(0,30);
            }
        }
        // 3. 找 aria-label 包含 phone/电话 的元素
        if (!phone) {
            var ariaPhone = card.querySelector('[aria-label*="hone"], [aria-label*="电话"], [aria-label*="電話"]');
            if (ariaPhone) {
                var aText = ariaPhone.getAttribute('aria-label') || ariaPhone.innerText || '';
                var pm3 = aText.match(phoneRe);
                if (pm3) phone = pm3[0].replace(/[^\\d+\\s\\-()]/g,'').trim().substring(0,30);
            }
        }
        // 4. 在文本里正则匹配
        if (!phone) {
            var pm4 = text.match(phoneRe);
            if (pm4) phone = pm4[0].replace(/[^\\d+\\s\\-()]/g,'').trim().substring(0,30);
        }
        // 5. 更宽松的正则（含国际号）
        if (!phone) {
            var looseRe = /\\+[\\d\\s\\-()]{8,20}/;
            var pm5 = text.match(looseRe);
            if (pm5) phone = pm5[0].replace(/\\s+/g,' ').trim().substring(0,30);
        }
        
        // 号码清理
        phone = phone.replace(/\\s+/g,' ').trim();
        
        // ===== 分类提取 =====
        var category = '';
        var parts = text.split(' | ');
        for (var p of parts) {
            var t = p.trim();
            if (t && t.length > 2 && t.length < 80 && !phoneRe.test(t) && !/^\\+?\\d/.test(t) && t !== name) {
                category = t.substring(0,100); break;
            }
        }
        
        // ===== 地址 =====
        var address = text.substring(0,300);
        
        // ===== place URL =====
        var placeUrl = a.getAttribute('href') || '';
        if (placeUrl && !placeUrl.startsWith('http')) placeUrl = 'https://www.google.com' + placeUrl;
        
        seen.add(name.substring(0,30).toLowerCase());
        results.push({name: name.replace(/\\s*[\\(（].*$/,'').trim().substring(0,200), address: address, phone: phone, category: category, place_url: placeUrl});
    }
    return results;
})()"""

def _row_to_csv_line(row_dict):
    """把一行拼成单条字符串，保证每条记录只发一次 write（多进程追加不串行）"""
    buf = __import__('io').StringIO()
    csv.writer(buf).writerow([row_dict.get(k, '') for k in FIELDS])
    return buf.getvalue()

def save_one(country, city, query, businesses):
    """每跑出一条 → 立刻写盘 + flush + fsync（崩溃零丢失）"""
    if not businesses: return 0, 0
    safe = re.sub(r'[^\w]', '_', country)
    csv_path = os.path.join(BASE, safe, safe + '_energy.csv')
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    matched = 0; rejected = 0
    new_file = not os.path.exists(csv_path) or os.path.getsize(csv_path) == 0
    with open(csv_path, 'a', encoding='utf-8-sig', newline='') as f:
        if new_file:
            f.write(','.join(FIELDS) + '\r\n')  # 表头一次 write
        for biz in businesses:
            ok, kw = is_relevant(biz.get('name',''), biz.get('category',''), biz.get('address',''), query)
            if not ok:
                rejected += 1
                continue
            phone = biz.get('phone', '')
            # 只有能归一化成 E.164 的号码才生成 WhatsApp 链接
            e164 = to_e164(phone, country)
            wa_link = f"https://wa.me/{e164}" if e164 else ''
            # 商家去重：同一电话/同一公司名 只保存一次
            key = _biz_key(country, biz.get('name',''), e164)
            if key in _SEEN_KEYS:
                rejected += 1
                continue
            _SEEN_KEYS.add(key)
            matched += 1
            row = {'country':country,'city':city,'company':biz['name'],'phone':phone,'email':'','category':biz.get('category',''),'website':'','address':biz.get('address',''),'query':query,'source':'precise_v7','first_seen':datetime.now().strftime('%Y-%m-%d %H:%M:%S'),'place_url':biz.get('place_url',''),'whatsapp_link':wa_link}
            f.write(_row_to_csv_line(row))   # 每条记录 = 单次 write（原子追加）
            f.flush()                        # 立即落盘
            try: os.fsync(f.fileno())
            except: pass
    return matched, rejected

def save_done_urls(done_set, pid_suffix=None):
    """保存已完成 URL —— 多进程合并写（先读盘上现有集合再并集，防互相覆盖）
    pid_suffix用来生成独立临时文件避免并发覆盖"""
    try:
        existing = set()
        if os.path.exists(DONE):
            try:
                with open(DONE, 'r', encoding='utf-8') as f:
                    existing = set(json.load(f))
            except: pass
        merged = existing | set(done_set)
        tmp = DONE + (f'.tmp.{pid_suffix}' if pid_suffix else '.tmp')
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(list(merged), f)
        os.replace(tmp, DONE)
    except: pass

async def run_slice(process_id, total_processes, concurrency, done_urls):
    """一个进程跑自己的 slice — 带实时断点保存 + 错误冷却"""
    
    # 每次调用重新加载 queue（可能新增了 URL）
    with open(QUEUE, 'r', encoding='utf-8') as f:
        queue = json.load(f)
    
    # 过滤：排除中国 + 排除已完成 + 排除无数据的
    pending = [q for q in queue 
               if q.get('country','') not in EXCLUDE_COUNTRIES 
               and q['url'] not in done_urls]
    
    if not pending:
        print(f"[PID {os.getpid():5d}] 队列空了，退出")
        return 0, 0, 0

    # ===== 按查询产出率排序（稳定排序，4 进程结果一致，切片不乱）=====
    #   2 = 命中行业词（电池/储能/车/光伏）先抓 | 1 = 普通词 | 0 = 垃圾词（回收/充电站等，必被过滤器拒绝）垫底
    Q_BAD = ('recycl', 'charging', 'charger', 'cold storage', 'cold chain',
             'supermarket', 'restaurant', 'hotel', 'self storage', 'freight')
    Q_GOOD = ('battery', 'lithium', 'lfp', 'storage', 'ebike', 'e-bike', 'escooter',
              'e-scooter', 'scooter', 'solar', 'photovoltaik', 'energiespeicher',
              'bateria', 'batterie', 'batterai', 'baterai', 'electric', 'ev ')
    Q_BIZ = ('wholesaler', 'supplier', 'installer', 'dealer', 'shop', 'store',
             'distributor', 'manufacturer', 'export', 'venda', 'venta', 'jual',
             'toko', 'negozio', 'magasin', 'handel', 'grossist', 'toptanci', 'thok')
    # 已抓过的 (国家,城市) → 这些城市大概率已被去重榨干，新城市优先
    seen_cities = {(q.get('country',''), q.get('city','')) for q in queue if q['url'] in done_urls}
    def _q_score(q):
        t = (q.get('query','') or '').lower()
        if any(b in t for b in Q_BAD): return 0
        biz = any(b in t for b in Q_BIZ)
        virgin = (q.get('country',''), q.get('city','')) not in seen_cities
        if virgin and biz: return 4
        if virgin: return 3
        if biz: return 2
        return 1
    pending.sort(key=_q_score, reverse=True)
    
    slice_size = max(100, len(pending) // total_processes)
    start = process_id * slice_size
    end = start + slice_size if process_id < total_processes - 1 else len(pending)
    my_slice = pending[start:end]
    
    print(f"[PID {os.getpid():5d}] 进程 {process_id}/{total_processes} | slice {start:,}-{end:,} ({len(my_slice):,} URL) | queue剩 {len(pending):,}")
    
    BROWSER_RESTART = 150
    LAUNCH = ['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled','--disable-infobars','--window-size=1280,900']
    UAS = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
    ]
    
    total_saved = 0; total_rejected = 0; total_err = 0; total_done = 0
    consec_err = 0  # 连续错误计数
    saved_batch = 0  # 批量保存计数
    t_start = time.time()
    batch_done_urls = []  # 批量暂存
    
    async with async_playwright() as p:
        # 工作线程池计数器（asyncio 单线程，直接 dict 修改是安全的）
        st = {'done':0,'saved':0,'rej':0,'err':0,'consec':0,'batch':0,'cooldown_until':0.0,'printed':0}
        batch_done_urls = []  # 批量暂存已完成 URL

        for bi in range(0, len(my_slice), BROWSER_RESTART):
            ua = random.choice(UAS)
            browser = await p.chromium.launch(headless=True, args=LAUNCH)
            ctx = await browser.new_context(viewport={'width':1280,'height':900}, user_agent=ua, locale='en-US')
            await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
            await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3}', lambda r: r.abort())

            chunk = my_slice[bi:bi+BROWSER_RESTART]
            fetch_err_stats = [0]  # [总错误数] 用于日志采样
            holder = {'browser': browser, 'ctx': ctx}  # 允许 worker 崩溃后重建浏览器

            async def fetch(item):
                # 网络层间歇超时: 最多 3 次尝试 (退避 3s/8s), 只有成功才返回 True
                url = item['url'] + ('&hl=en' if '?' in item['url'] else '?hl=en')
                last_err = ''
                for attempt in range(3):
                    page = None
                    try:
                        page = await holder['ctx'].new_page()
                        await page.goto(url, wait_until='domcontentloaded', timeout=45000)
                        await page.wait_for_timeout(500 + random.randint(0, 500))
                        biz = await page.evaluate(EXTRACT)
                        saved, rej = save_one(item['country'], item['city'], item['query'], biz)
                        await asyncio.sleep(random.uniform(0.3, 0.8))
                        return saved, rej, True
                    except Exception as e:
                        last_err = f'{type(e).__name__}: {str(e)[:100]}'
                        fetch_err_stats[0] += 1
                        if attempt < 2:
                            await asyncio.sleep(3 + attempt * 5)
                    finally:
                        if page:
                            try: await page.close()
                            except: pass
                # 3 次全失败: 采样打印 (不计入 done, 下轮重试)
                if fetch_err_stats[0] <= 8 or fetch_err_stats[0] % 200 == 0:
                    print(f"[PID {os.getpid():5d}] ❌ ERR#{fetch_err_stats[0]} {last_err} | {item['url'][:80]}", flush=True)
                return 0, 0, False

            # ===== 工作线程池：每个 worker 独立拉取 URL，单个慢 URL 不阻塞其他 worker =====
            tq = asyncio.Queue()
            for it in chunk:
                tq.put_nowait(it)

            async def worker():
                while True:
                    if time.time() < st['cooldown_until']:
                        await asyncio.sleep(max(0.1, st['cooldown_until'] - time.time()))
                    try:
                        item = tq.get_nowait()
                    except asyncio.QueueEmpty:
                        return
                    try:
                        r = await asyncio.wait_for(fetch(item), timeout=180)
                    except Exception:
                        r = None
                    st['done'] += 1
                    if r is None or not r[2]:
                        st['err'] += 1
                        st['consec'] += 1
                        # 失败 URL 不写 done, 下轮自动重试 (避免限流失败被永久跳过)
                    else:
                        st['saved'] += r[0]
                        st['rej'] += r[1]
                        st['consec'] = 0
                        st['batch'] += 1
                        batch_done_urls.append(item['url'])
                        done_urls.add(item['url'])
                    # 每 200 个成功 URL 保存一次断点
                    if st['batch'] >= 200:
                        save_done_urls(done_urls, pid_suffix=str(process_id))
                        save_seen_keys()
                        st['batch'] = 0
                    # 错误冷却 + 浏览器崩溃自恢复
                    if st['consec'] >= 20:
                        st['consec'] = 0
                        # 探测浏览器是否已崩
                        try:
                            probe = await holder['ctx'].new_page()
                            await probe.close()
                            st['cooldown_until'] = time.time() + 15
                            print(f"[PID {os.getpid():5d}] ⚠️ 连续错误！冷却 15s...")
                        except Exception:
                            try: await holder['browser'].close()
                            except: pass
                            holder['browser'] = await p.chromium.launch(headless=True, args=LAUNCH)
                            nctx = await holder['browser'].new_context(viewport={'width':1280,'height':900}, user_agent=random.choice(UAS), locale='en-US')
                            await nctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
                            await nctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3}', lambda r: r.abort())
                            holder['ctx'] = nctx
                            print(f"[PID {os.getpid():5d}] 🔄 浏览器崩溃！已自动重建，继续...")
                    # 每 25 个 URL 打印一次进度
                    if st['done'] - st['printed'] >= 25:
                        st['printed'] = st['done']
                        elapsed = time.time() - t_start
                        rate = st['done'] / max(elapsed, 1)
                        err_rate = st['err'] * 100 // max(st['done'], 1)
                        print(f"[PID {os.getpid():5d}] {st['done']:>5}/{len(my_slice):,} ✅{st['saved']:>6,} ❌{st['rej']:>5,} | {rate:.1f}/s | err={st['err']}({err_rate}%)")

            workers = [asyncio.create_task(worker()) for _ in range(concurrency)]
            await asyncio.gather(*workers)
            try: await holder['browser'].close()
            except: pass
            await asyncio.sleep(random.uniform(1, 2))  # 换浏览器前小憩（换指纹节奏保持 150 URL/浏览器）
    
    # 最终保存
    save_done_urls(done_urls, pid_suffix=str(process_id))
    save_seen_keys()
    elapsed = time.time() - t_start
    print(f"[PID {os.getpid():5d}] slice 完成! +{total_saved:,} | rej={total_rejected:,} | err={total_err} | {elapsed:.0f}s | done={len(done_urls):,}")
    return total_saved, total_rejected, total_err

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--process-id', type=int, required=True)
    parser.add_argument('--total-processes', type=int, default=2)
    parser.add_argument('--concurrency', type=int, default=20)
    args = parser.parse_args()
    
    # 加载已完成 URL（断点续传）
    done_urls = set()
    if os.path.exists(DONE):
        try:
            with open(DONE, 'r', encoding='utf-8') as f:
                done_urls = set(json.load(f))
        except: pass
    # 同时吸收老爬虫写入 _done_urls.log 的进度（避免重复抓取）
    done_log = os.path.join(BASE, '_done_urls.log')
    if os.path.exists(done_log):
        try:
            with open(done_log, 'r', encoding='utf-8', errors='replace') as f:
                before = len(done_urls)
                for line in f:
                    u = line.strip()
                    if u:
                        done_urls.add(u)
            print(f"[PID {os.getpid():5d}] 合并 _done_urls.log 新增 {len(done_urls)-before:,} 个已完成 URL")
        except: pass
    print(f"[PID {os.getpid():5d}] 加载已完成 {len(done_urls):,} 个 URL")
    save_done_urls(done_urls)  # 合并持久化，多进程共享

    # 商家去重库（历史数据回填 + 本进程新增）
    global _SEEN_KEYS
    _SEEN_KEYS = seed_seen_keys()
    
    grand_total = 0
    grand_saved = 0
    grand_err = 0
    
    # 外层无限循环：跑完就重新加载 queue 继续（永不掉线）
    round_num = 0
    while True:
        round_num += 1
        print(f"\n{'='*50}")
        print(f"[PID {os.getpid():5d}] === 第 {round_num} 轮 ===")
        print(f"{'='*50}")
        
        try:
            saved, rej, err = asyncio.run(run_slice(args.process_id, args.total_processes, args.concurrency, done_urls))
            grand_saved += saved
            grand_err += err
            
            if saved == 0 and err == 0:
                # 队列真的空了
                print(f"[PID {os.getpid():5d}] 🎉 全部完成！grand_total_saved={grand_saved:,}")
                break
            
            print(f"[PID {os.getpid():5d}] 本轮 +{saved:,} | 累计 +{grand_saved:,} | 累计 err={grand_err}")
            print(f"[PID {os.getpid():5d}] 歇 5s 后继续下一轮...")
            time.sleep(5)
            
        except Exception as e:
            print(f"[PID {os.getpid():5d}] 💥 异常: {type(e).__name__}: {str(e)[:100]}")
            import traceback
            traceback.print_exc()
            print(f"[PID {os.getpid():5d}] 歇 10s 后重试...")
            time.sleep(10)
            continue

if __name__ == '__main__':
    main()
