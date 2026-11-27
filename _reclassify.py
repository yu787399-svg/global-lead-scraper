"""
后处理脚本：重分类现有CSV中的'综合'数据 + 剔除无关商家
基于extract_v2.js的分类和排除规则
"""
import csv, glob, os, re

# 排除关键词：遇到这些词且不包含EV相关词的记录将被删除
EXCLUDE_WORDS = [
    'supermarket','grocery','bakery','restaurant','cafe','coffee','bar','pub',
    'furniture','clothing','apparel','shoes','jewelry','cosmetics','pharmacy','drug',
    'bookstore','library','school','university','college','hospital','clinic','dentist',
    'bank','atm','insurance','real estate','travel agency','hotel','motel','hostel',
    'gym','fitness','spa','salon','barber','tattoo','music','instrument','record',
    'toy','game','video','movie','cinema','theater','art','gallery','museum',
    'pet','vet','florist','garden','laundry','dry clean','tailor','shoe repair',
    'key','locksmith','notary','lawyer','accountant','consultant',
    'church','mosque','temple','cemetery','parking','playground','stadium',
    'airport','train station','bus stop','taxi','gas station','car wash',
    'paint','plumbing','heating','roofing','flooring','carpet',
    'cleaning','moving','storage unit','self storage',
    'digital','computer','phone shop','mobile shop',
    'mall','plaza','centre','market','hypermarket','department store',
    'walmart','costco','ikea','amazon','target','walgreens','cvs',
]

# EV相关核心词：只有包含这些词才保留
EV_CORE_WORDS = [
    'bike','bicycle','ebike','e-bike','scooter','motorcycle','moped','atv','quad',
    'vehicle','ev ','charging','charger','battery','solar','lithium','inverter',
    'energy storage','photovoltaic','wholesale','distributor','importer','supplier',
    'dealer','rental','repair','workshop','manufacturer','conversion','retrofit',
    '电动','电单车','电摩','充电','电池','储能','太阳能',
    'fahrrad','velo','bicicleta','motorbike','moto',
    'электро','электро','电動','電動'
]

# 增强分类规则
def classify(text):
    lower = text.lower()
    if any(w in lower for w in ['battery','storage','solar','lithium','photovoltaic','inverter','charger','charging','能量','电池','储能','太阳能']):
        return '储能/太阳能'
    if any(w in lower for w in ['wholesale','distributor','importer','supplier','grosshandel','mayorista','grossiste','批发','分销']):
        return '批发/分销'
    if any(w in lower for w in ['scooter','escooter','e-scooter']):
        return '电动滑板车'
    if any(w in lower for w in ['motorcycle','moto','motorbike','moped','电动摩托']):
        return '电动车/摩托'
    if any(w in lower for w in ['bike','bicycle','ebike','e-bike','fahrrad','velo','bicicleta','biciclette','电动自行车','电单车']):
        return '电动自行车'
    if any(w in lower for w in ['vehicle','electric vehicle','ev ','auto','car','电动车']):
        return '电动车'
    return '综合'

def is_relevant(name, addr, category):
    """判断是否与EV/储能相关，不相关的将被删除"""
    text = (name + ' ' + addr + ' ' + category).lower()
    # 必须包含至少一个EV核心词
    if not any(w in text for w in EV_CORE_WORDS):
        return False
    # 排除规则：包含排除词且不含EV核心词的删除
    if any(w in text for w in EXCLUDE_WORDS) and not any(w in text for w in ['bike','scooter','motorcycle','ev ','battery','solar','charging','electric vehicle','ebike','e-bike']):
        return False
    return True

total_records = 0
reclassified = 0
deleted = 0

for f in sorted(glob.glob('*/*.csv')):
    rows = list(csv.reader(open(f, encoding='utf-8-sig')))
    if not rows:
        continue
    header = rows[0]
    data = rows[1:]
    new_data = []
    for r in data:
        if len(r) < 7:
            new_data.append(r)
            continue
        total_records += 1
        name = r[2] if len(r) > 2 else ''
        category = r[6] if len(r) > 6 else ''
        addr = r[8] if len(r) > 8 else ''
        
        # 重分类"综合"数据
        if category == '综合':
            new_cat = classify(name + ' ' + addr)
            if new_cat != '综合':
                r[6] = new_cat
                reclassified += 1
        
        # 检查相关性
        if not is_relevant(name, addr, r[6] if len(r) > 6 else ''):
            deleted += 1
            continue  # 删除无关记录
        
        new_data.append(r)
    
    # 写回
    with open(f, 'w', newline='', encoding='utf-8-sig') as out:
        w = csv.writer(out)
        w.writerow(header)
        w.writerows(new_data)
    
    if len(new_data) != len(data):
        print(f'  {f}: {len(data)} → {len(new_data)} (删除{len(data)-len(new_data)}条无关)')

print(f'\n=== 后处理完成 ===')
print(f'总处理记录: {total_records}')
print(f'重分类(综合→具体): {reclassified}')
print(f'删除无关记录: {deleted}')
print(f'保留记录: {total_records - deleted}')
