"""完整统计报告：流量 + WhatsApp + 精准数据"""
import os, csv, json, time, psutil
from collections import Counter

BASE = r"."
BLACKLIST = ['charging','charger','supercharger','chargepoint',
             'shopping','mall','retail store','department store',
             'computer store','electronics store',
             'car dealership','auto repair','car wash','gas station','petrol',
             'restaurant','cafe','hotel','motel','pizza','burger','coffee shop',
             'hospital','pharmacy','clinic','doctor','medical',
             'bank','insurance','financial',
             'school','university','college',
             'government','embassy',
             'atm','vending machine','post office','police','fire station',
             'hair salon','beauty','spa','fitness','gym']
WHITELIST = ['battery','lithium','lfp','li-ion',
             'energy storage','battery storage',
             'electric vehicle','ev ','ev-','electric car','electric auto',
             'electric motorcycle','e-bike','ebike','e-scooter','escooter',
             'solar energy','solar panel','photovoltaic','solar inverter',
             'importer','exporter','wholesale','distributor','trading',
             'warehouse','distribution center','logistics',
             'manufacturer','factory','supplier','producer']

print("=" * 70)
print("📊  全球电动车/储能企业爬取 — 完整统计报告")
print("=" * 70)

# ========== 1. 流量 ==========
print("\n📡 【1】网络流量 (开机以来)")
net = psutil.net_io_counters()
dl_gb = net.bytes_recv / 1024 / 1024 / 1024
ul_gb = net.bytes_sent / 1024 / 1024 / 1024
print(f"  下载: {dl_gb:.2f} GB")
print(f"  上传: {ul_gb:.2f} GB")
print(f"  总计: {dl_gb+ul_gb:.2f} GB")
print(f"  爬虫估算消耗: ~{dl_gb*0.35:.1f} GB (约 35% 是爬虫)")

# ========== 2. RAM ==========
r = psutil.virtual_memory()
procs = [p for p in psutil.process_iter(['name']) if p.info['name'] and 'python' in p.info['name'].lower()]
print(f"\n💾 【2】系统状态")
print(f"  RAM: {r.percent}% ({r.used//1024//1024}MB/{r.total//1024//1024}MB)")
print(f"  Python 进程: {len(procs)}")

# ========== 3. 完整数据统计 ==========
print(f"\n📁 【3】爬虫数据统计")

total = 0; with_phone = 0; with_category = 0; with_email = 0; with_website = 0; with_addr = 0
precise = 0  # 精数据 = 有电话 + 有分类 + 命中白名单 + 不命中黑名单
country_cnt = Counter(); industry_cnt = Counter(); source_cnt = Counter()

for d in sorted(os.listdir(BASE)):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'): continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if not os.path.exists(csvp) or os.path.getsize(csvp) < 100: continue
    
    try:
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            r2 = csv.DictReader(f)
            for row in r2:
                total += 1
                phone = row.get('phone','').strip()
                cat = row.get('category','').strip()
                company = row.get('company','').strip()
                email = row.get('email','').strip()
                website = row.get('website','').strip()
                addr = row.get('address','').strip()
                src = row.get('source','').strip()
                qry = row.get('query','').strip()
                
                text_all = (company + ' ' + cat + ' ' + qry).lower()
                
                if phone: with_phone += 1
                if cat: with_category += 1
                if email: with_email += 1
                if website: with_website += 1
                if addr: with_addr += 1
                
                hit_black = any(b in text_all for b in BLACKLIST)
                hit_white = any(w in text_all for w in WHITELIST)
                
                if phone and cat and hit_white and not hit_black:
                    precise += 1
                    country_cnt[d] += 1
                    
                    if 'battery' in text_all or 'lithium' in text_all or 'lfp' in text_all:
                        industry_cnt['🔋 Battery/电池'] += 1
                    elif 'storage' in text_all:
                        industry_cnt['⚡ Energy Storage/储能'] += 1
                    elif 'solar' in text_all or 'photovoltaic' in text_all:
                        industry_cnt['☀️ Solar/太阳能'] += 1
                    elif 'electric' in text_all or 'ev' in text_all:
                        industry_cnt['🚗 Electric Vehicle/电动车'] += 1
                    elif 'importer' in text_all or 'exporter' in text_all or 'wholesale' in text_all or 'trading' in text_all:
                        industry_cnt['🌐 Import/Export/进出口'] += 1
                    elif 'warehouse' in text_all:
                        industry_cnt['🏬 Warehouse/仓库'] += 1
                    elif 'manufacturer' in text_all or 'factory' in text_all or 'supplier' in text_all:
                        industry_cnt['🏭 Manufacturing/制造'] += 1
                    else:
                        industry_cnt['💼 Other/其他'] += 1
                
                if src: source_cnt[src] += 1
    except Exception as e:
        pass

print(f"  总数据行:      {total:>10,}")
print(f"  有电话:        {with_phone:>10,} ({with_phone*100//max(total,1)}%)")
print(f"  有业务类型:    {with_category:>10,} ({with_category*100//max(total,1)}%)")
print(f"  有地址:        {with_addr:>10,} ({with_addr*100//max(total,1)}%)")
print(f"  有网站:        {with_website:>10,} ({with_website*100//max(total,1)}%)")
print(f"  有邮箱:        {with_email:>10,} ({with_email*100//max(total,1)}%)")
print()
print(f"  ⭐ 精准数据 (精): {precise:>10,} ({precise*100//max(total,1)}%)")
print(f"     [定义: 有电话 + 有分类 + 命中白名单 + 排除黑名单]")

# 100万目标
target = 1_000_000
need = max(0, target - precise)
if need > 0:
    eta_h = need / 23337
    print(f"\n  🎯 目标: {target:,} 精数据")
    print(f"     还差: {need:,}")
    print(f"     ETA: ~{eta_h:.1f} 小时 (~{eta_h/24:.1f} 天)")
else:
    print(f"\n  🎯 目标: {target:,} ✅ 已达成！")

# ========== 4. WhatsApp 验证 ==========
print(f"\n📱 【4】WhatsApp 号码验证")
wa_file = os.path.join(BASE, "_whatsapp_validated.csv")
wa_valid_only = os.path.join(BASE, "_whatsapp_valid_only.csv")

if os.path.exists(wa_file):
    with open(wa_file, 'r', encoding='utf-8-sig', errors='replace') as f:
        r3 = csv.DictReader(f)
        statuses = Counter()
        total_wa = 0
        for row in r3:
            total_wa += 1
            statuses[row.get('status','unknown')] += 1
    
    valid = statuses.get('has_whatsapp', 0)
    invalid = total_wa - valid - statuses.get('http_429',0) - statuses.get('conn_error',0)
    print(f"  已验证号码:    {total_wa:,}")
    print(f"  ✅ 有 WhatsApp: {valid:,} ({valid*100//max(total_wa,1)}%)")
    print(f"  ❌ 无 WhatsApp: {invalid:,}")
    print(f"  ⚠️ 被限流(429): {statuses.get('http_429',0):,}")
    print(f"  ⏱️ 超时/错误:   {statuses.get('error: TimeoutError',0)+statuses.get('error:TimeoutError',0):,}")
    print()
    print(f"  📝 WhatsApp 状态是否标记进表格？")
    print(f"     ❌ 当前国家 CSV 里没有 whatsapp_status 列")
    print(f"     ✅ 结果保存在 _whatsapp_validated.csv (place_url 关联)")
    print(f"     💡 可通过 place_url 关联合并进总表")
    
    if os.path.exists(wa_valid_only):
        sz = os.path.getsize(wa_valid_only)
        valid_cnt = sum(1 for _ in open(wa_valid_only, 'r', encoding='utf-8-sig', errors='replace')) - 1
        print(f"\n  📄 有效号码表: _whatsapp_valid_only.csv")
        print(f"     行数: {valid_cnt:,} | 大小: {sz/1024/1024:.1f} MB")
else:
    print("  (WhatsApp 验证暂未运行)")
    print("  启动方法: 双击 START_WHATSAPP.bat")

# ========== 5. 精准数据行业分布 ==========
print(f"\n🏭 【5】精准数据 — 行业分布")
for k, v in industry_cnt.most_common():
    pct = v * 100 // max(precise, 1)
    bar = "█" * (pct // 2)
    print(f"  {k:25s}: {v:>8,} ({pct:>3}%) {bar}")

# ========== 6. TOP 20 国家 ==========
print(f"\n🌍 【6】精准数据 — TOP 20 国家")
for c, n in country_cnt.most_common(20):
    pct = n * 100 // max(precise, 1)
    bar = "█" * max(1, pct // 2)
    print(f"  {c:25s}: {n:>8,} ({pct:>3}%) {bar}")

# ========== 7. 文件位置 ==========
print(f"\n📂 【7】重要文件位置")
print(f"  📁 国家数据:     {BASE}\\ (94 个文件夹)")
print(f"  📋 完整总表:     {BASE}\\_master_all.csv ({os.path.getsize(os.path.join(BASE,'_master_all.csv'))/1024/1024:.0f} MB)")
print(f"  📱 通讯录 CSV:   {BASE}\\_for_contacts.csv")
print(f"  📇 vCard:        {BASE}\\_contacts.vcf (手机/Outlook 可直接导入)")
print(f"  📱 WA 验证全表:  {BASE}\\_whatsapp_validated.csv")
print(f"  ✅ WA 有效号:    {BASE}\\_whatsapp_valid_only.csv")
print(f"  🕷️ 启动爬虫:     {BASE}\\START_CRAWLER.bat")
print(f"  📱 启动 WA:      {BASE}\\START_WHATSAPP.bat")
print(f"  📊 实时状态:     {BASE}\\STATUS.bat")

print(f"\n{'='*70}")
print(f"  报告生成时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
print(f"{'='*70}")
