# -*- coding: utf-8 -*-
"""精准数据最终清洗:
输出 总表_精准客户_清洗后.csv (高置信, 直接用于开发)
     _待确认_灰色客户.csv (行业不明, 数据不丢, 可人工翻)
"""
import csv, re, os

BASE2 = r'.\whatsapp-chatgpt-master\客户数据'
MASTER = os.path.join(BASE2, '总表_精准客户_去重.csv')
OUT_KEEP = os.path.join(BASE2, '总表_精准客户_清洗后.csv')
OUT_GRAY = os.path.join(BASE2, '_待确认_灰色客户.csv')

# ===== 白名单: 电池/太阳能/储能/电动车/新能源 (多语言) =====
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
    r'electro & bike', r'electrobike', r'electrobikes',
    # 中文
    r'电池', r'電池', r'太阳能', r'太陽能', r'储能', r'儲能', r'光伏', r'锂电', r'鋰電',
    r'电动车', r'電動車', r'电动自行车', r'電動自行車', r'电动滑板', r'電動滑板',
    r'电瓶车', r'電瓶車', r'逆变器', r'逆變器', r'新能源', r'蓄电池', r'蓄電池',
    r'充電樁', r'充电桩', r'光電', r'光电', r'發電機', r'发电机', r'電單車',
    r'能源設備', r'能源设备', r'電動(自行|滑板|單車|单车)',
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

# ===== 黑名单: 明确无关行业 =====
BLACK = [
    # 餐饮
    r'coffee', r'caf[eé](?!.*electric)', r'starbucks', r'restaurant', r'pizza', r'burger',
    r'bakery', r'pastr(y|ies)', r'grill\b', r'kebab', r'sushi', r'cafeteria',
    r' tea (room|house)', r'\bbar\b(?!.*batter)', r'donut', r'ice cream',
    r'咖啡', r'餐廳', r'餐厅', r'餐飲', r'餐饮', r'酒吧', r'茶飲', r'茶饮', r'麵包', r'面包',
    r'美食', r'小喫', r'小吃', r'烤肉',
    # 燃油车品牌/经销商
    r'\bbmw\b', r'toyota', r'\bhonda\b', r'hyundai', r'\bford\b', r'mercedes', r'\bbenz\b',
    r'nissan', r'\baudi\b', r'volkswagen', r'\bvw\b', r'\bkia\b', r'mazda', r'subaru',
    r'lexus', r'\bjeep\b', r'dodge', r'chevrolet', r'chevy', r'\bopel\b', r'peugeot',
    r'renault', r'\bfiat\b', r'\bsuzuki\b', r'isuzu', r'ssangyong', r'perodua', r'proton',
    r'daihatsu', r'mahindra', r'tata motors', r'mitsubishi motor',
    r'寶馬', r'宝马', r'奔馳', r'奔驰', r'豐田', r'丰田', r'本田', r'現代', r'现代',
    r'日產', r'日产', r'大眾', r'大众', r'奧迪', r'起亞', r'馬自達', r'淩志', r'凌志',
    r'雷諾', r'雷諾', r'福士',
    # 汽车经销/经纪/租赁/轮胎/汽修/零件 (无电动字样)
    r'car dealer', r'auto dealer', r'automotor', r'automotive dealer', r'汽車經銷',
    r'汽车经销', r'汽車銷售', r'car sales', r'used car', r'汽車經紀', r'汽车经纪',
    r'汽車租賃', r'汽车租赁', r'car rental', r'rent a car', r'租車',
    r'輪胎', r'轮胎', r'\btire (shop|store)', r'tyre (shop|store|centre|center)',
    r'auto repair', r'car repair', r'car wash', r'汽修', r'汽車修理', r'汽車維修',
    r'汽车维修', r'汽車零件', r'汽车零件', r'auto parts', r'auto spare',
    r'貨車經銷', r'货车经销', r'truck dealer',
    # 搬家/废物/拖车/报废
    r'moving (company|service)', r'\bmovers\b', r'removal(s)? (company|service)',
    r'junk (removal|yard)', r'waste management', r'dumpster', r'rubbish removal',
    r'garbage', r'scrap (yard|metal|car)', r'wrecker', r'汽車報銷', r'汽车报废',
    r'報廢車', r'towing', r'tow truck', r'roadside assistance',
    r'搬家', r'搬屋', r'搬運', r'廢物', r'废物', r'垃圾', r'拖車', r'拖车', r'道路救援',
    # 手机/相机/电脑/家电维修
    r'phone repair', r'cellphone repair', r'mobile phone (shop|store|repair)',
    r'cell phone (store|repair)', r'手機維修', r'手機專門', r'手机维修', r'手机专卖',
    r'camera (shop|store)', r'相機店', r'相机店',
    r'computer (shop|store|repair)', r'電腦(舖|店|維修)', r'电脑(店|维修)',
    r'electronics repair', r'電子產品維修', r'laptop repair',
    # 冷气暖通
    r'air conditioning', r'\bhvac\b', r'heating and air', r'冷氣工程', r'冷气工程',
    r'空調工程', r'空调工程', r'air conditioner',
    r'暖通空調承辦', r'暖通空调承办', r'heating, air',
    # 五金/超市/百货/杂货/家品
    r'hardware (store|shop)', r'五金店', r'五金行', r'五金舖',
    r'supermarket', r'grocery', r'hypermarket', r'超級市場', r'大型超級市場', r'超市',
    r'便利店', r'雜貨', r'home goods', r'home store', r'家品店', r'bazar(?!.*batter)',
    r'walmart', r'costco', r'百貨公司', r'百货公司', r'批發店(?!.*batter)', r'wholesale club',
    r'department store', r'特賣場', r'otto',
    # 工具/建材/办公/灯具/玩具/游戏/电子烟/钟表/相机/通讯
    r'tool (shop|store)', r'工具店', r'building material', r'建材',
    r'office (supply|supplies|equipment)', r'辦公用品', r'办公用品', r'辦公室設備',
    r'lighting store', r'lamp', r'燈飾店', r'灯饰店',
    r'toy (shop|store)', r'玩具', r'video game', r'遊戲機', r'游戏机', r'eb games',
    r'vape', r'電子煙', r'电子烟', r'watch (store|shop)', r'鐘錶', r'钟表',
    r'camera (store|shop)', r'相機專賣', r'相机专卖',
    r'petrol', r'gas station', r'filling station', r'石油產品', r'石油产品',
    r'家庭清潔', r'家庭清洁', r'cleaning service',
    r'mini(?:\s|-)storage', r'self[-\s]?storage', r'迷你自存倉', r'冷凍倉', r'冷库',
    r'cold store', r'postal', r'郵寄', r'邮寄', r'ups curier',
    r'scale(s)? supplier', r'磅秤', r'rail(?:way)? equipment', r'鐵路設備',
    r'boat dealer', r'船隻經銷', r'船只经销', r'marine supply', r'海事用品',
    r'car body', r'汽車車身', r'汽车车身', r'auto electric', r'汽車電子', r'汽车电子',
    r'電器維修', r'电器维修', r'電器安裝', r'电器安装',
    r'event management', r'活動管理', r'活动管理',
    r'family automation', r'家庭自動化', r'家庭自动化',
    r'electrician', r'電匠', r'oil change', r'更換機油', r'更换机油',
    # 自行车(非电动) 先判白名单, 电动的由白名单救回
    r'bike shop', r'bicycle shop', r'bicycle store', r'bicicleter', r'單車舖', r'单车铺',
    r'單車店', r'自行车店', r'bike rental', r'bicycle rental', r'單車租借',
    r'單車維修', r'自行车维修', r'cycling (tour|club|rental)', r'觀光旅行社',
    # 服装/美业/酒店/医疗/教育/宗教/旅游/运动
    r'clothing (store|shop)', r'fashion (store|shop|boutique)', r'boutique', r'tailor',
    r'salon', r'barber', r'hair (styl|cut|dress)', r'nail (salon|spa)', r'\bspa\b',
    r'massage', r'hotel', r'hostel', r'motel',
    r'pharmacy', r'drugstore', r'dental', r'clinic', r'hospital',
    r'醫生', r'医生', r'診所', r'诊所', r'藥局', r'药店',
    r'school', r'kindergarten', r'university', r'college(?!.*solar)',
    r'church', r'mosque',
    r'美容院', r'美髮', r'理发', r'美甲', r'按摩', r'酒店', r'賓館', r'賓馆',
    r'服裝店', r'服装店', r'時裝店', r'时装店', r'學校', r'学校', r'教堂',
    r'travel agency', r'tour(?!.*battery) agency', r'旅行社',
    r'sports (goods|store|shop)', r'運動用品', r'运动用品',
    # 乐器/珠宝/家具/礼品/宠物/花店
    r'music (store|shop|instrument)', r'樂器店', r'jewelry', r'jeweller', r'珠寶',
    r'furniture (store|shop)', r'家具', r'gift (shop|store)', r'pet (shop|store)',
    r'florist', r'花店',
    # 物流/仓储/报关
    r'\blogistics\b', r'freight forward', r'courier(?!.*batter)', r'trucking',
    r'shipping (company|line|agent)', r'customs broker', r'報關', r'warehous',
    r'物流', r'貨運', r'货运', r'快遞', r'快递', r'倉庫(?!.*儲能)', r'仓库(?!.*储能)',
    # 房地产/金融/杂项服务
    r'real estate', r'insurance (company|agent|agency)', r'\bbank\b(?!.*batter)',
    r'房地產', r'房地产', r'保险', r'銀行',
    r'mechanical workshop', r'機械工廠', r'机械工厂', r'機械技師',
    r'music show',
]
BLACK_RE = re.compile('|'.join(BLACK), re.I)

n = keep_n = gray_n = 0
with open(MASTER, 'r', encoding='utf-8-sig', errors='replace') as fin, \
     open(OUT_KEEP, 'w', encoding='utf-8-sig', newline='') as fk, \
     open(OUT_GRAY, 'w', encoding='utf-8-sig', newline='') as fg:
    reader = csv.DictReader(fin)
    fields = list(reader.fieldnames or [])
    wk = csv.DictWriter(fk, fieldnames=fields, extrasaction='ignore')
    wg = csv.DictWriter(fg, fieldnames=fields, extrasaction='ignore')
    wk.writeheader(); wg.writeheader()
    for r in reader:
        n += 1
        text = f"{r.get('company','')} || {r.get('category','')}"
        w = bool(WHITE_RE.search(text))
        b = bool(BLACK_RE.search(text))
        if w:
            wk.writerow(r); keep_n += 1
        elif b:
            continue  # 明确无关, 直接剔除
        else:
            wg.writerow(r); gray_n += 1

print(f"清洗完成:")
print(f"  总客户: {n:,}")
print(f"  [保留] 精准客户: {keep_n:,} ({keep_n/n*100:.1f}%) -> 总表_精准客户_清洗后.csv")
print(f"  [剔除] 明确无关: {n-keep_n-gray_n:,} ({(n-keep_n-gray_n)/n*100:.1f}%)")
print(f"  [待确认] 灰色: {gray_n:,} ({gray_n/n*100:.1f}%) -> _待确认_灰色客户.csv")
print(f"\n清洗后文件: {os.path.getsize(OUT_KEEP)/1048576:.1f} MB")
print(f"灰色文件: {os.path.getsize(OUT_GRAY)/1048576:.1f} MB (数据保留, 可人工筛选)")
