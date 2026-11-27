"""
数据恢复 + 精准清洗 v3
先恢复（从原始 queue 重爬不行了... 但被删的数据有很多是 category 噪音不是真无关）
策略：只删【明确】的充电站/商场/电器铺等，保留噪音数据
"""
import os, csv, re, time, json

BASE = r"."
FIELDS = ['country','city','company','phone','email','category','website','address','query','source','first_seen','place_url']

# ===== 只排除【明确】无关的行业关键词 =====
EXCLUDE_STRICT = [
    # === EV 充电站（明确）===
    'charging station', 'ev charging', 'charger', 'supercharger',
    'chargepoint', 'blink charging', 'porsche destination charging',
    'ev充电', '充电桩',
    
    # === 商场/购物中心（明确）===
    'shopping mall', 'shopping center', 'shopping centre',
    'department store', 'boutique',
    '商場', '商場', '購物中心',
    
    # === 电脑店/电器铺（消费电子，明确）===
    'computer store', 'computer shop', 'pc store', 'laptop store',
    'electronics store', 'electronics shop', 'consumer electronics',
    'phone store', 'mobile phone shop', 'cell phone store',
    'phone repair', 'computer repair',
    '電腦店', '電器舖', '手機店',
    
    # === 传统汽车维修/销售（明确）===
    'car wash', 'auto repair', 'car repair', 'auto body',
    'car dealership', 'auto dealership', 'car dealer',
    'gas station', 'fuel station', 'petrol station',
    'used car', 'new car dealer',
    '汽車維修', '汽車美容', '加油站', '車行', '二手車',
    
    # === 消费器材店（明确）===
    'sporting goods', 'sports equipment store',
    'furniture store', 'home appliance store',
    'toy store', 'game store', 'music store',
    'clothing store', 'fashion store',
    'grocery store', 'supermarket',
    '家具店', '服裝店', '玩具店',
    
    # === 餐饮/酒店（明确）===
    'restaurant', 'cafe', 'coffee shop', 'hotel', 'motel', 'bakery',
    '餐廳', '咖啡廳', '酒店',
    
    # === 医疗/教育/金融（明确）===
    'hospital', 'clinic', 'pharmacy', 'dentist',
    'university', 'college',
    'bank', 'atm', 'insurance',
    
    # === 个人服务（明确）===
    'beauty salon', 'nail salon', 'hair salon', 'spa',
    'gym', 'fitness center', 'pet store',
]

def should_exclude(row):
    """只排除明确无关的"""
    cat = row.get('category','').lower()
    company = row.get('company','').lower()
    
    # 先看 category 里有没有明确排除词
    for kw in EXCLUDE_STRICT:
        if kw.lower() in cat:
            return True, f'category={kw}'
        if kw.lower() in company:
            return True, f'company={kw}'
    
    return False, None

def clean_file(csv_path):
    """清洗单个国家 CSV"""
    original_rows = 0
    kept_rows = 0
    excluded = {}
    
    with open(csv_path, 'r', encoding='utf-8-sig', errors='replace') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        all_rows = []
        for row in reader:
            original_rows += 1
            exc, kw = should_exclude(row)
            if exc:
                excluded[kw] = excluded.get(kw, 0) + 1
            else:
                all_rows.append(row)
                kept_rows += 1
    
    if kept_rows < original_rows:
        with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=fieldnames or FIELDS)
            w.writeheader()
            w.writerows(all_rows)
    
    return original_rows, kept_rows, excluded

def main():
    print("=" * 60)
    print("🧹 精准清洗 v3 — 只删明确无关行业")
    print(f"   严格排除关键词: {len(EXCLUDE_STRICT)} 个")
    print(f"   保留噪音/未分类数据（可能是电池/储能公司）")
    print("=" * 60)
    
    total_orig = 0; total_kept = 0
    all_excluded = {}
    
    csv_files = []
    for d in os.listdir(BASE):
        dp = os.path.join(BASE, d)
        if not os.path.isdir(dp) or d.startswith('_'): continue
        csvp = os.path.join(dp, d + '_energy.csv')
        if os.path.exists(csvp) and os.path.getsize(csvp) > 0:
            csv_files.append(csvp)
    
    print(f"\n📂 扫描 {len(csv_files)} 个国家 CSV...\n")
    
    for i, fp in enumerate(csv_files):
        country = os.path.basename(os.path.dirname(fp))
        orig, kept, exc = clean_file(fp)
        total_orig += orig
        total_kept += kept
        for k, v in exc.items():
            all_excluded[k] = all_excluded.get(k, 0) + v
        
        removed = orig - kept
        pct = removed * 100 / max(orig, 1)
        status = f"删 {removed:,}" if removed > 0 else "✅"
        print(f"  [{i+1:>3}/{len(csv_files)}] {country:25s} {orig:>8,} → {kept:>8,}  ({status}, {pct:.1f}%)")
    
    total_removed = total_orig - total_kept
    
    print("\n" + "=" * 60)
    print(f"📊 清洗汇总")
    print(f"   原始总行数: {total_orig:,}")
    print(f"   删除行数:   {total_removed:,} ({total_removed*100/max(total_orig,1):.1f}%)")
    print(f"   保留行数:   {total_kept:,}")
    
    if all_excluded:
        print(f"\n📋 被删原因 TOP 15:")
        for kw, cnt in sorted(all_excluded.items(), key=lambda x:-x[1])[:15]:
            print(f"     {cnt:>8,}  {kw}")
    
    # 有电话统计
    with_phone = 0
    for d in os.listdir(BASE):
        dp = os.path.join(BASE, d)
        if not os.path.isdir(dp) or d.startswith('_'): continue
        csvp = os.path.join(dp, d + '_energy.csv')
        if not os.path.exists(csvp): continue
        with open(csvp,'r',encoding='utf-8-sig',errors='replace') as f:
            r = csv.DictReader(f)
            for row in r:
                if row.get('phone','').strip(): with_phone += 1
    
    print(f"\n📞 清洗后有电话的: {with_phone:,} ({with_phone*100/max(total_kept,1):.1f}%)")
    
    print(f"\n✅ 清洗完成！运行 python _export.py 重新导出总表和通讯录")

if __name__ == '__main__':
    t0 = time.time()
    main()
    print(f"\n⏱️ 耗时: {time.time()-t0:.1f}s")
