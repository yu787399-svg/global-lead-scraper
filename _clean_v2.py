"""
数据清洗 v2 — 中英双语精准过滤
保留：电动车/电摩/储能/电池/仓库/批发进口商/零部件/电池回收/太阳能
排除：充电站/商场/传统汽车维修/电脑电器店/消费器材/噪音数据
"""
import os, csv, re, time

BASE = r"."
FIELDS = ['country','city','company','phone','email','category','website','address','query','source','first_seen','place_url']

# ===== 排除关键词（中英文）=====
EXCLUDE = [
    # === EV 充电站 ===
    'ev charging', 'charging station', 'charger', 'electric vehicle charging',
    'tesla supercharger', 'chargepoint', 'blink', 'porsche destination charging',
    'ev充电', '充电桩', '超充',
    
    # === 商场/零售/消费器材 ===
    'shopping mall', 'shopping center', 'retail store', 'department store',
    'fashion', 'clothing store', 'boutique',
    'grocery', 'supermarket', 'hypermarket',
    'sporting goods', 'fitness equipment', 'home appliance', 'furniture store',
    'toy store', 'game store', 'music store',
    'mall', '商場', '商場', '購物中心', '量販',
    
    # === 传统汽车（排除维修/销售/加油站） ===
    'car wash', 'auto repair', 'car repair', 'auto body', 'car maintenance',
    'car dealership', 'auto dealership', 'car dealer', 'used car',
    'gas station', 'fuel station', 'petrol station',
    '汽車維修', '汽車美容', '加油站', '車行', '二手車',
    
    # === 电脑/电器店（消费电子） ===
    'computer store', 'computer shop', 'pc store', 'laptop store',
    'electronics store', 'electronics shop', 'consumer electronics',
    'phone store', 'mobile phone', 'cell phone store', 'phone repair',
    '電腦店', '電器舖', '手機店',
    
    # === 餐饮/酒店/服务 ===
    'restaurant', 'cafe', 'hotel', 'bar', 'pub', 'bakery',
    '餐廳', '咖啡廳', '酒店',
    
    # === 医疗 ===
    'hospital', 'clinic', 'pharmacy', 'doctor', 'dentist', 'veterinarian',
    '醫院', '診所', '藥局',
    
    # === 教育 ===
    'school', 'university', 'college', 'academy',
    
    # === 金融 ===
    'bank', 'atm', 'financial', 'insurance',
    
    # === 房地产/法律 ===
    'real estate', 'realtor', 'property management',
    'lawyer', 'law firm', 'attorney',
    
    # === 个人服务 ===
    'gym', 'fitness center', 'yoga studio', 'beauty salon', 'spa', 'nail salon',
    'hair salon', 'pet store',
    
    # === 噪音/无效数据（category 里的脏值） ===
    '沒有任何評論', '没有任何评论',
    '已打烊', '開始營業時間', '开始营业时间',
    '消費者瀏覽過', '消费者浏览过',
    '門市購物', '门市购物',
    '門市服務', '门市服务',
    '送貨/外送服務', '送货/外送服务',
    '店內取貨', '店内取货',
    '贊助商廣告', '赞助商广告',
    '路邊自取', '路边自取',
    '不提供門市服務', '不提供门市服务',
    '僅供會員購買商品的量販倉庫',
    '僅供會員購買',
    '販售現代家具', '贩售现代家具',
    '販售工具、五金', '贩售工具、五金',
    '工具與用品店', '工具与用品店',
    '這裡有販售', '这里有贩售',
    '五金', 'diy 商品', 'DIY商品',
    '單車舖', '单车铺',
    '', '', '', '',  # Google Maps 的 emoji 图标残留
]

def should_exclude(row):
    """检查一行是否应被排除"""
    text = (
        row.get('company','') + ' ' +
        row.get('category','') + ' ' +
        row.get('query','') + ' ' +
        row.get('address','')
    ).lower()
    
    for kw in EXCLUDE:
        if kw.lower() in text:
            return True, kw
    return False, None

def keep_reason(row):
    """返回保留原因（用于调试）"""
    text = (row.get('company','') + ' ' + row.get('category','')).lower()
    reasons = []
    if any(k in text for k in ['battery','電池','电池']): reasons.append('电池')
    if any(k in text for k in ['energy storage','储能','儲能']): reasons.append('储能')
    if any(k in text for k in ['solar','太陽能','太阳能']): reasons.append('太阳能')
    if any(k in text for k in ['electric vehicle','ev','電動車','电动车','scooter','滑板車','电摩']): reasons.append('电动车/电摩')
    if any(k in text for k in ['warehouse','倉庫','仓库','storage']): reasons.append('仓库')
    if any(k in text for k in ['manufacturer','製造商','制造商','factory','工廠','工厂']): reasons.append('制造')
    if any(k in text for k in ['recycling','回收']): reasons.append('回收')
    if any(k in text for k in ['import','importing','進口','进口','wholesale','批發','批发','distributor','分销']): reasons.append('进口/批发')
    return reasons

def clean_file(csv_path):
    """清洗单个国家 CSV"""
    original_rows = 0
    kept_rows = 0
    excluded = {}
    kept_reasons = {}
    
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
                for r in keep_reason(row):
                    kept_reasons[r] = kept_reasons.get(r, 0) + 1
    
    if kept_rows < original_rows:
        with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=fieldnames or FIELDS)
            w.writeheader()
            w.writerows(all_rows)
    
    return original_rows, kept_rows, excluded, kept_reasons

def main():
    print("=" * 60)
    print("🧹 数据清洗 v2 — 中英双语过滤")
    print(f"   排除关键词: {len(EXCLUDE)} 个")
    print("=" * 60)
    
    total_orig = 0; total_kept = 0
    all_excluded = {}
    all_kept_reasons = {}
    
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
        orig, kept, exc, kr = clean_file(fp)
        total_orig += orig
        total_kept += kept
        for k, v in exc.items():
            all_excluded[k] = all_excluded.get(k, 0) + v
        for k, v in kr.items():
            all_kept_reasons[k] = all_kept_reasons.get(k, 0) + v
        
        removed = orig - kept
        if removed > 0:
            pct = removed * 100 / max(orig, 1)
            print(f"  [{i+1:>3}/{len(csv_files)}] {country:25s} {orig:>8,} → {kept:>8,}  (删 {removed:,}, {pct:.1f}%)")
        else:
            print(f"  [{i+1:>3}/{len(csv_files)}] {country:25s} {orig:>8,} → {kept:>8,}  ✅")
    
    total_removed = total_orig - total_kept
    
    print("\n" + "=" * 60)
    print(f"📊 清洗汇总")
    print(f"   原始总行数: {total_orig:,}")
    print(f"   删除行数:   {total_removed:,} ({total_removed*100/max(total_orig,1):.1f}%)")
    print(f"   保留行数:   {total_kept:,}")
    
    print(f"\n📋 被删原因 TOP 20:")
    for kw, cnt in sorted(all_excluded.items(), key=lambda x:-x[1])[:20]:
        print(f"     {cnt:>8,}  {kw}")
    
    print(f"\n✅ 保留行业分布:")
    for r, cnt in sorted(all_kept_reasons.items(), key=lambda x:-x[1]):
        print(f"     {cnt:>8,}  {r}")
    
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
    
    print(f"\n✅ 所有国家 CSV 已原地更新！")
    print(f"   下一步: python _export.py  （重新生成总表和通讯录）")

if __name__ == '__main__':
    t0 = time.time()
    main()
    print(f"\n⏱️ 耗时: {time.time()-t0:.1f}s")
