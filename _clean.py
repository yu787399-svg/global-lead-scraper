"""
数据清洗 — 排除无关行业
排除关键词（英文匹配 category + company）
"""
import os, csv, re, time

BASE = r"."
FIELDS = ['country','city','company','phone','email','category','website','address','query','source','first_seen','place_url']

# ===== 排除关键词（category / company 里匹配到就删）=====
EXCLUDE_KEYWORDS = [
    # EV 充电站
    'ev charging', 'charging station', 'charger', 'electric vehicle charging',
    'tesla supercharger', 'chargepoint', 'blink charging',
    
    # 商场/零售
    'shopping mall', 'shopping center', 'shopping centre', 'retail store',
    'department store', 'boutique', 'fashion store', 'clothing store',
    'grocery store', 'supermarket', 'hypermarket',
    
    # 汽车相关（排除传统汽车，保留电动车产业链）
    'car wash', 'car dealership', 'auto dealership', 'car dealer',
    'auto repair', 'car repair', 'auto body', 'car maintenance',
    'gas station', 'fuel station', 'petrol station',
    'used car', 'new car dealer', 'automotive repair',
    
    # 电脑店/电器铺（排除消费电子）
    'computer store', 'computer shop', 'pc store', 'laptop store',
    'electronics store', 'electronics shop', 'consumer electronics',
    'phone store', 'mobile phone shop', 'cell phone store',
    
    # 消费器材
    'sporting goods', 'sports equipment', 'fitness equipment',
    'home appliance', 'appliance store', 'furniture store',
    'toy store', 'game store', 'music store',
    
    # 其他无关
    'restaurant', 'cafe', 'hotel', 'bar', 'pub',
    'hospital', 'clinic', 'pharmacy', 'doctor', 'dentist',
    'school', 'university', 'college', 'academy',
    'bank', 'atm', 'financial services', 'insurance',
    'real estate', 'realtor', 'property management',
    'lawyer', 'law firm', 'attorney',
    'gym', 'fitness center', 'yoga studio',
    'church', 'temple', 'mosque',
    'government', 'city hall', 'police station',
    'pet store', 'veterinarian', 'animal hospital',
    'beauty salon', 'spa', 'nail salon', 'hair salon',
    'library', 'museum', 'art gallery',
    'airport', 'train station', 'bus station',
]

def should_exclude(row):
    """检查一行是否应被排除"""
    text = (row.get('company','') + ' ' + row.get('category','') + ' ' + row.get('query','')).lower()
    for kw in EXCLUDE_KEYWORDS:
        if kw.lower() in text:
            return True, kw
    return False, None

def clean_file(csv_path):
    """清洗单个国家 CSV"""
    country = os.path.basename(os.path.dirname(csv_path))
    original_size = os.path.getsize(csv_path)
    original_rows = 0
    kept_rows = 0
    excluded = {}
    
    # 读取全部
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
    
    # 写回
    if kept_rows < original_rows:
        with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=fieldnames or FIELDS)
            w.writeheader()
            w.writerows(all_rows)
    
    return original_rows, kept_rows, excluded

def main():
    print("=" * 60)
    print("🧹 数据清洗 — 排除无关行业")
    print(f"   排除关键词: {len(EXCLUDE_KEYWORDS)} 个")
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
        if removed > 0:
            print(f"  [{i+1:>3}/{len(csv_files)}] {country:25s} {orig:>8,} → {kept:>8,}  (删 {removed:,}, {pct:.1f}%)")
    
    # 汇总
    total_removed = total_orig - total_kept
    print("\n" + "=" * 60)
    print(f"📊 清洗汇总")
    print(f"   原始总行数: {total_orig:,}")
    print(f"   删除行数:   {total_removed:,} ({total_removed*100/max(total_orig,1):.1f}%)")
    print(f"   保留行数:   {total_kept:,}")
    
    if all_excluded:
        print(f"\n   被删原因 TOP 15:")
        for kw, cnt in sorted(all_excluded.items(), key=lambda x:-x[1])[:15]:
            print(f"     {kw:35s} {cnt:>8,}")
    
    print(f"\n✅ 所有国家 CSV 已原地更新！")
    print(f"   下一步: python _export.py  （重新生成总表和通讯录）")

if __name__ == '__main__':
    t0 = time.time()
    main()
    print(f"\n⏱️ 耗时: {time.time()-t0:.1f}s")
