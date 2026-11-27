# -*- coding: utf-8 -*-
"""精准数据清洗 dry-run: 白名单(电池/太阳能/储能/电动车) + 黑名单(无关行业)
在 21.2万总表上试跑, 输出三类统计和样本
"""
import csv, re, os
from collections import Counter

BASE2 = r'.\whatsapp-chatgpt-master\客户数据'
MASTER = os.path.join(BASE2, '总表_精准客户_去重.csv')

# ===== 白名单: 强相关行业 (多语言) =====
WHITE = [
    # 英语
    r'batter(y|ies|ie)', r'lithium', r'li[-\s]?ion', r'lifepo', r'liFePO4',
    r'solar', r'photovoltaic', r'\bpv\b', r'energy storage', r'power\s?wall',
    r'inverter', r'e[-\s]?bike', r'e[-\s]?scooter', r'electric (bike|bicycle|scooter|vehicle|motor)',
    r'ev (battery|charger|dealer|vehicle)', r'charging station', r'off[-\s]?grid',
    r'accumulator', r'ups (system|power|battery)', r'power supply', r'new energy',
    r'golf cart', r'forklift battery', r'marine battery', r'generator',
    r'electric motor', r'alternative energy', r'renewable',
    # 中文
    r'电池', r'電池', r'太阳能', r'太陽能', r'储能', r'儲能', r'光伏', r'锂电', r'鋰電',
    r'电动车', r'電動車', r'电动自行车', r'電動自行車', r'电动滑板', r'電動滑板',
    r'电瓶车', r'電瓶車', r'逆变器', r'逆變器', r'新能源', r'蓄电池', r'蓄電池',
    r'充電樁', r'充电桩', r'光電', r'光电', r'發電機', r'发电机', r'電單車',
    # 日韩泰越阿俄欧
    r'バッテリー', r'太陽光', r'蓄電', r'リチウム', r'電動', r'太陽電池',
    r'배터리', r'태양광', r'리튬', r'전기자전거', r'전기스쿠터', r'에너지저장',
    r'แบตเตอรี่', r'โซล่า', r'เซลล์แสงอาทิตย์', r'ลิเธียม', r'รถไฟฟ้า', r'อินเวอร์เตอร์',
    r'pin lithium', r'pin năng lượng', r'năng lượng mặt trời', r'điện mặt trời', r'inverter',
    r'بطارية', r'بطاريات', r'طاقة شمسية', r'شمسية', r'ليثيوم', r'انفرتر',
    r'аккумулятор', r'батаре', r'солнечн', r'литиев', r'инвертор', r'электровелосипед',
    r'batterie', r'solar ?speicher', r'e[-\s]?bike', r'photovoltaik', r'wechselrichter',
    r'bater[ií]a', r'panel(es)? solar', r'placa solar', r'painel solar',
    r'energia solar', r'energía solar', r'bicicleta el[eé]ctrica', r'velo electrique',
    r'v[eé]lo [eé]lectrique', r'panneau(x)? solaire', r'ak[uü]', r'güneş',
    r'lityum', r'pile ',
]
WHITE_RE = re.compile('|'.join(WHITE), re.I)

# ===== 黑名单: 明确无关行业 (用户点名 + 其他噪音) =====
BLACK = [
    # 餐饮咖啡
    r'coffee', r'caf[eé]', r'starbucks', r'restaurant', r'pizza', r'burger', r'bakery',
    r'pastr(y|ies)', r'grill\b', r'kebab', r'sushi', r'cafeteria', r'tea house', r'\bbar\b',
    r'咖啡', r'餐廳', r'餐厅', r'餐飲', r'餐饮', r'酒吧', r'茶飲', r'茶饮', r'麵包', r'面包',
    r'美食', r'小喫', r'小吃',
    # 汽车品牌经销商 (非新能源; Tesla/BYD/蔚来/小鹏/理想 不在此列)
    r'\bbmw\b', r'toyota', r'\bhonda\b', r'hyundai', r'\bford\b', r'mercedes', r'\bbenz\b',
    r'nissan', r'\baudi\b', r'volkswagen', r'\bvw\b', r'\bkia\b', r'mazda', r'subaru',
    r'lexus', r'\bjeep\b', r'dodge', r'chevrolet', r'chevy', r'\bopel\b', r'peugeot',
    r'renault', r'\bfiat\b', r'suzuki', r'isuzu', r'ssangyong', r'perodua', r'proton',
    r'daihatsu', r'mahindra', r'tata motors', r'mitsubishi motor',
    r'寶馬', r'宝马', r'奔馳', r'奔驰', r'豐田', r'丰田', r'本田', r'現代', r'现代',
    r'日產', r'日产', r'大眾', r'大众', r'奧迪', r'起亞', r'馬自達',
    # 搬家/废物/拖车
    r'moving (company|service)', r'\bmovers\b', r'removal(s)? (company|service)',
    r'junk removal', r'waste management', r'dumpster', r'rubbish removal', r'garbage',
    r'towing', r'tow truck', r'roadside assistance', r'wrecker',
    r'搬家', r'搬屋', r'搬運', r'廢物', r'废物', r'垃圾', r'拖車', r'拖车', r'道路救援',
    # 手机店/相机/电脑/家电维修 (不经销电池的)
    r'phone repair', r'cellphone repair', r'mobile phone (shop|store|repair)',
    r'cell phone store', r'手機維修', r'手機專門', r'手机维修', r'手机专卖',
    r'camera (shop|store)', r'相機店', r'相机店',
    # 冷气/暖通 (纯HVAC, 名字带solar的由白名单救回)
    r'air conditioning', r'\bhvac\b', r'heating and air', r'冷氣工程', r'冷气工程',
    r'空調工程', r'空调工程',
    # 五金/超市/杂货
    r'hardware store', r'hardware shop', r'五金店', r'五金行',
    r'supermarket', r'grocery', r'超級市場', r'超市', r'便利店', r'雜貨',
    # 租车/轮胎/汽修
    r'car rental', r'rent a car', r'租車', r'輪胎', r'轮胎', r'\btire (shop|store)',
    r'tyre (shop|store|centre|center)', r'auto repair', r'car wash', r'汽修', r'汽車修理',
    # 物流/货运/运输
    r'\blogistics\b', r'freight forward', r'courier', r'trucking', r'shipping company',
    r'物流', r'貨運', r'货运', r'快遞', r'快递',
    # 美业/酒店/服装/医疗/教育/宗教
    r'salon', r'barber', r'hair (styl|cut|dress)', r'nail', r'spa\b', r'massage',
    r'hotel', r'hostel', r'motel', r'clothing', r'boutique', r'fashion', r'tailor',
    r'pharmacy', r'drugstore', r'dental', r'clinic', r'hospital', r'醫生', r'医生',
    r'診所', r'诊所', r'藥局', r'药店', r'school', r'kindergarten', r'university',
    r'church', r'mosque', r'temple(?! of)',
    r'美容院', r'美髮', r'理发', r'美甲', r'按摩', r'酒店', r'賓館', r'服裝', r'服装',
    r'學校', r'学校', r'教堂',
    # 房地产/保险/银行/建筑承包商
    r'real estate', r'insurance (company|agent|agency)', r'\bbank\b', r'construction company',
    r'房地產', r'保险', r'銀行',
]
BLACK_RE = re.compile('|'.join(BLACK), re.I)

# Google页面噪音category (不参与判断, 但统计)
NOISE_CAT = re.compile(r'評論|评论|規劃路線|规划路线|贊助|赞助|門市|门市|送貨|送货|外送|瀏覽|浏览|'
                       r'商店購物|商店购物|店內取貨|店内取货|路線|路线|網站|网站|營業|营业')

n = white_n = black_n = gray_n = 0
black_samples = []
gray_samples = []
white_cats = Counter()
black_cats = Counter()

with open(MASTER, 'r', encoding='utf-8-sig', errors='replace') as f:
    for r in csv.DictReader(f):
        n += 1
        co = (r.get('company') or '')
        cat = (r.get('category') or '')
        q = (r.get('query') or '')
        text = f"{co} || {cat}"
        is_white = bool(WHITE_RE.search(text))
        is_black = bool(BLACK_RE.search(text))
        if is_white and not is_black:
            white_n += 1
            white_cats[cat if cat and not NOISE_CAT.search(cat) else '(噪音/空)'] += 1
        elif is_black and not is_white:
            black_n += 1
            black_cats[cat[:30]] += 1
            if len(black_samples) < 40:
                black_samples.append((co[:35], cat[:25]))
        elif is_white and is_black:
            # 双命中: 白名单优先 (如 "BMW solar battery")
            white_n += 1
        else:
            gray_n += 1
            if len(gray_samples) < 40:
                gray_samples.append((co[:35], cat[:25]))

print(f"总客户: {n:,}")
print(f"  [保留] 白名单命中: {white_n:,} ({white_n/n*100:.1f}%)")
print(f"  [剔除] 黑名单命中: {black_n:,} ({black_n/n*100:.1f}%)")
print(f"  [灰色] 都未命中: {gray_n:,} ({gray_n/n*100:.1f}%)")

print(f"\n=== 被剔除样本(前40) ===")
for co, cat in black_samples:
    print(f"  {co:37s} | {cat}")

print(f"\n=== 灰色样本(前40, 需进一步判断) ===")
for co, cat in gray_samples:
    print(f"  {co:37s} | {cat}")
