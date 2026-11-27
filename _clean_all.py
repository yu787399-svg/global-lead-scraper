# -*- coding: utf-8 -*-
"""全量144万行业筛选 + 企业去重
白名单: 电池/太阳能/储能/电动车/新能源 + 进出口/贸易/批发/分销/供应商
黑名单: 餐饮/燃油车/搬家/超市等明确无关 (命中黑名单即剔除, 即使含进出口词)
输出: 客户数据\全量_相关企业.csv (按 place_url/电话/公司 去重)
"""
import csv, re, os, time

ROOT = r'.'
BASE2 = r'.\whatsapp-chatgpt-master\客户数据'
SRC = os.path.join(ROOT, '_master_all.csv')
OUT = os.path.join(BASE2, '全量_相关企业.csv')
FIELDS = ['country','city','company','phone','email','category','website','address',
          'query','source','first_seen','place_url','whatsapp_link']

# ===== 白名单 =====
WHITE = [
    r'batter(y|ies|ie)', r'lithium', r'li[-\s]?ion', r'lifepo',
    r'solar', r'photovoltaic', r'\bpv\b(?!c)', r'energy storage', r'power\s?wall',
    r'inverter', r'e[-\s]?bike', r'e[-\s]?scooter', r'electric (bike|bicycle|scooter|vehicle|motor|mobil)',
    r'electricidad (movil|auto)', r'movilidad el[eé]ctric', r'mobilidade el[eé]tric',
    r'mobilit[eé] [eé]lectrique',
    r'\bev\b', r'\bevs\b', r'charging station', r'charge ?point', r'off[-\s]?grid',
    r'accumulator', r'energy (company|solution|equipment|system|technology|tech|power|group|services?)',
    r'new energy', r'golf car', r'forklift battery', r'marine battery',
    r'\benergy\b', r'\belektro\b', r'e[-\s]?mobility',
    r'高爾夫球車', r'高尔夫球车',
    r'alternative energy', r'renewable energy', r'clean energy', r'green energy',
    # === 进出口/贸易/批发/分销/供应商 (用户明确全要) ===
    r'\bimport(?:er|ing)?\b', r'\bexport(?:er|ing)?\b', r'importadora', r'exportadora',
    r'importaci[oó]n', r'exportaci[oó]n',
    r'trading', r'trade (company|co|corp|group|international)',
    r'wholesale', r'wholesaler',
    r'distribut(?:or|ion|ors)', r'distribuidor',
    r'\bsuppl(?:ier|y|iers)\b',
    r'进出口', r'進出口', r'进口', r'進口', r'出口',
    r'贸易', r'貿易', r'商贸', r'商貿', r'国际贸易', r'國際貿易',
    r'批发', r'批發', r'经销', r'經銷', r'分销', r'分銷',
    r'供应商', r'供應商', r'供货', r'貿易商',
    r'com[ée]rcio (importa|exporta|atacad)', r'atacadista', r'distribuidora',
    r'mayorista', r'grossiste', r'importateur', r'exportateur',
    r'toptan', r'ithalat', r'ihracat', r'ticaret',
    r'импорт', r'экспорт', r'оптов', r'дистрибьютор', r'поставщик', r'торгов',
    r'輸出入', r'輸入', r'輸出', r'卸売', r'卸問屋', r'問屋',
    r'수입', r'수출', r'무역', r'도매', r'유통',
    r'นำเข้า', r'ส่งออก', r'ขายส่ง', r'ตัวแทนจำหน่าย',
    r'nhập khẩu', r'xuất khẩu', r'bán buôn', r'nhà phân phối', r'thương mại',
    r'استيراد', r'تصدير', r'تجار', r'بالجملة', r'موزع', r'توريد',
    # 中文行业
    r'电池', r'電池', r'太阳能', r'太陽能', r'储能', r'儲能', r'光伏', r'锂电', r'鋰電',
    r'电动车', r'電動車', r'电动自行车', r'電動自行車', r'电动滑板', r'電動滑板',
    r'电瓶车', r'電瓶車', r'逆变器', r'逆變器', r'新能源', r'蓄电池', r'蓄電池',
    r'充電樁', r'充电桩', r'光電', r'光电', r'發電機', r'发电机', r'電單車',
    r'能源設備', r'能源设备',
    # 日韩泰越阿俄欧
    r'バッテリー', r'太陽光', r'蓄電', r'リチウム', r'電動', r'太陽電池', r'ソーラー',
    r'배터리', r'태양광', r'리튬', r'전기자전거', r'전기스쿠터', r'에너지저장',
    r'แบตเตอรี่', r'โซล่า', r'เซลล์แสงอาทิตย์', r'ลิเธียม', r'รถไฟฟ้า', r'อินเวอร์เตอร์',
    r'พลังงานแสงอาทิตย์',
    r'năng lượng mặt trời', r'điện mặt trời', r'pin lithium', r'pin năng lượng',
    r'بطارية', r'بطاريات', r'طاقة شمسية', r'شمسية', r'ليثيوم', r'انفرتر', r'طاقة جديدة',
    r'аккумулятор', r'батаре', r'солнечн', r'литиев', r'инвертор', r'электровелосипед',
    r'зарядн',
    r'batterie', r'solar ?speicher', r'photovoltaik', r'wechselrichter', r'solarmodul',
    r'bater[ií]a', r'panel(es)? solar', r'placa solar', r'painel solar', r'energia solar',
    r'energía solar', r'bicicleta el[eé]ctrica', r'v[eé]lo [eé]lectrique',
    r'panneau(x)? solaire', r'güneş', r'lityum', r'gunes pili', r'enerji depolama',
]
WHITE_RE = re.compile('|'.join(WHITE), re.I)

# ===== 黑名单 (命中即剔除, 优先级最高) =====
BLACK = [
    r'coffee', r'caf[eé](?!.*electric)', r'starbucks', r'restaurant', r'pizza', r'burger',
    r'bakery', r'pastr(y|ies)', r'grill\b', r'kebab', r'sushi', r'cafeteria',
    r' tea (room|house)', r'\bbar\b(?!.*batter)', r'donut', r'ice cream',
    r'咖啡', r'餐廳', r'餐厅', r'餐飲', r'餐饮', r'酒吧', r'茶飲', r'茶饮', r'麵包', r'面包',
    r'美食', r'小喫', r'小吃', r'烤肉',
    r'\bbmw\b', r'toyota', r'\bhonda\b', r'hyundai', r'\bford\b', r'mercedes', r'\bbenz\b',
    r'nissan', r'\baudi\b', r'volkswagen', r'\bvw\b', r'\bkia\b', r'mazda', r'subaru',
    r'lexus', r'\bjeep\b', r'dodge', r'chevrolet', r'chevy', r'\bopel\b', r'peugeot',
    r'renault', r'\bfiat\b', r'\bsuzuki\b', r'isuzu', r'ssangyong', r'perodua', r'proton',
    r'daihatsu', r'mahindra', r'tata motors', r'mitsubishi motor',
    r'寶馬', r'宝马', r'奔馳', r'奔驰', r'豐田', r'丰田', r'本田', r'現代', r'现代',
    r'日產', r'日产', r'大眾', r'大众', r'奧迪', r'起亞', r'馬自達', r'淩志', r'凌志',
    r'雷諾', r'福士',
    r'car dealer', r'auto dealer', r'automotor(?!.*batter)', r'automotive dealer', r'汽車經銷',
    r'汽车经销', r'汽車銷售', r'car sales', r'used car', r'汽車經紀',
    r'汽車租賃', r'汽车租赁', r'car rental', r'rent a car', r'租車',
    r'輪胎', r'轮胎', r'\btire (shop|store)', r'tyre (shop|store|centre|center)',
    r'auto repair', r'car repair', r'car wash', r'汽修', r'汽車修理', r'汽車維修',
    r'汽车维修', r'汽車零件', r'汽车零件', r'auto parts', r'auto spare',
    r'貨車經銷', r'货车经销', r'truck dealer',
    r'moving (company|service)', r'\bmovers\b', r'removal(s)? (company|service)',
    r'junk (removal|yard)', r'waste management', r'dumpster', r'rubbish removal',
    r'garbage', r'scrap (yard|metal|car)', r'wrecker', r'汽車報銷',
    r'報廢車', r'towing', r'tow truck', r'roadside assistance',
    r'搬家', r'搬屋', r'搬運', r'廢物', r'废物', r'垃圾', r'拖車', r'拖车', r'道路救援',
    r'phone repair', r'cellphone repair', r'mobile phone (shop|store|repair)',
    r'cell phone (store|repair)', r'手機維修', r'手機專門', r'手机维修', r'手机专卖',
    r'camera (shop|store)', r'相機店', r'相机店', r'相機專賣',
    r'computer (shop|store|repair)', r'電腦(舖|店|維修)', r'电脑(店|维修)',
    r'electronics repair', r'電子產品維修', r'laptop repair',
    r'air conditioning', r'\bhvac\b', r'heating and air', r'冷氣工程', r'冷气工程',
    r'空調工程', r'空调工程', r'air conditioner',
    r'暖通空調承辦', r'暖通空调承办', r'heating, air',
    r'hardware (store|shop)', r'五金店', r'五金行', r'五金舖',
    r'supermarket', r'grocery', r'hypermarket', r'超級市場', r'大型超級市場', r'超市',
    r'便利店', r'雜貨', r'home goods', r'home store', r'家品店', r'bazar(?!.*batter)',
    r'walmart', r'costco', r'百貨公司', r'百货公司', r'department store', r'特賣場',
    r'tool (shop|store)', r'工具店', r'building material', r'建材',
    r'office (supply|supplies|equipment)', r'辦公用品', r'办公用品', r'辦公室設備',
    r'lighting store', r'lamp(?!.*batter)', r'燈飾店', r'灯饰店',
    r'toy (shop|store)', r'玩具', r'video game', r'遊戲機', r'游戏机', r'eb games',
    r'vape', r'電子煙', r'电子烟', r'watch (store|shop)', r'鐘錶', r'钟表',
    r'petrol', r'gas station', r'filling station', r'石油產品', r'石油产品',
    r'家庭清潔', r'cleaning service',
    r'mini(?:\s|-)storage', r'self[-\s]?storage', r'迷你自存倉', r'冷凍倉', r'冷库',
    r'cold store', r'postal service', r'郵寄', r'ups curier',
    r'scale(s)? supplier', r'磅秤', r'rail(?:way)? equipment', r'鐵路設備',
    r'boat dealer', r'船隻經銷', r'marine supply(?!.*batter)', r'海事用品',
    r'car body', r'汽車車身', r'auto electric', r'汽車電子',
    r'電器維修', r'电器维修', r'電器安裝', r'电器安装',
    r'event management', r'活動管理',
    r'family automation', r'家庭自動化',
    r'electrician', r'電匠', r'oil change', r'更換機油',
    r'bike shop', r'bicycle shop', r'bicycle store', r'bicicleter', r'單車舖', r'单车铺',
    r'單車店', r'自行车店', r'bike rental', r'bicycle rental', r'單車租借',
    r'單車維修', r'自行车维修', r'cycling (tour|club|rental)',
    r'clothing (store|shop)', r'fashion (store|shop|boutique)', r'boutique', r'tailor',
    r'salon', r'barber', r'hair (styl|cut|dress)', r'nail (salon|spa)', r'\bspa\b',
    r'massage', r'hotel', r'hostel', r'motel',
    r'pharmacy', r'drugstore', r'dental', r'clinic', r'hospital',
    r'醫生', r'診所', r'药',
    r'school', r'kindergarten', r'university', r'college(?!.*solar)',
    r'美容院', r'美髮', r'理发', r'美甲', r'按摩', r'酒店', r'賓館',
    r'服裝店', r'時裝店',
    r'travel agency', r'旅行社',
    r'sports (goods|store|shop)', r'運動用品',
    r'music (store|shop|instrument)', r'樂器店', r'jewelry', r'jeweller', r'珠寶',
    r'furniture (store|shop)', r'家具', r'gift (shop|store)', r'pet (shop|store)',
    r'florist', r'花店',
    r'freight forward', r'courier(?!.*batter)', r'trucking',
    r'shipping (company|line|agent)', r'customs broker', r'報關',
    r'warehous(?!.*storage battery)',
    r'物流', r'貨運代理', r'货运代理', r'快遞', r'快递',
    r'倉庫(?!.*儲能)', r'仓库(?!.*储能)',
    r'real estate', r'insurance (company|agent|agency)', r'\bbank\b(?!.*batter)',
    r'房地產', r'保险', r'銀行',
    r'mechanical workshop', r'機械工廠',
]
BLACK_RE = re.compile('|'.join(BLACK), re.I)

def norm(p):
    return re.sub(r'[^\d]', '', p or '').lstrip('0')

def score(r):
    s = 0
    if (r.get('place_url') or '').startswith('http'): s += 4
    if (r.get('website') or '').startswith('http'): s += 3
    if (r.get('email') or '').strip(): s += 2
    if (r.get('whatsapp_link') or '').strip(): s += 1
    if (r.get('address') or '').strip(): s += 1
    return s

t0 = time.time()
best = {}
n_raw = n_drop = 0
with open(SRC, 'r', encoding='utf-8-sig', errors='replace') as f:
    for r in csv.DictReader(f):
        n_raw += 1
        text = f"{r.get('company','')} || {r.get('category','')}"
        if BLACK_RE.search(text) or not WHITE_RE.search(text):
            n_drop += 1
            continue
        pu = (r.get('place_url') or '').strip()
        ph = norm(r.get('phone'))
        key = ('u:' + pu) if pu.startswith('http') else (('p:' + ph) if ph and len(ph) >= 6 else
              ('c:' + (r.get('company','').strip().lower() + '|' + r.get('city','').strip().lower())))
        if key not in best or score(r) > score(best[key]):
            best[key] = r

with open(OUT, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction='ignore')
    w.writeheader()
    for r in best.values():
        w.writerow(r)

dt = time.time() - t0
sz = os.path.getsize(OUT)/1048576
n_phone = sum(1 for r in best.values() if (r.get('phone') or '').strip())
n_url = sum(1 for r in best.values() if (r.get('place_url') or '').startswith('http'))
print(f"扫描 {n_raw:,} 条 ({dt:.0f}秒)")
print(f"剔除无关/不命中: {n_drop:,} ({n_drop/n_raw*100:.1f}%)")
print(f"相关企业去重后: {len(best):,} (有电话 {n_phone:,}, 有place_url {n_url:,})")
print(f"输出: {OUT} ({sz:.1f} MB)")
