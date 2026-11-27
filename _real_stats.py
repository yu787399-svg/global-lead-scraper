import os, csv, json

BASE = r"."

BL = ['charging station','charger','supercharger','shopping mall','retail store',
      'computer store','car dealership','auto repair','gas station',
      'restaurant','cafe','hotel','hospital','pharmacy','bank','school','university','government',
      'beauty','salon','hair','clinic','dental','law firm','real estate','insurance']
WL = ['battery','lithium','lfp','energy storage','electric vehicle','electric car',
      'ev ','e-bike','ebike','e-scooter','solar energy','solar panel','solar power',
      'importer','exporter','wholesale','warehouse','manufacturer','factory','supplier',
      'distributor','trading','import','export']

total = 0
phone = 0
cat = 0
wa = 0
precise = 0
by_industry = {}
by_country_precise = {}

for d in os.listdir(BASE):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'):
        continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if not os.path.exists(csvp):
        continue
    try:
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            for row in csv.DictReader(f):
                total += 1
                p = (row.get('phone') or '').strip()
                c = (row.get('category') or '').strip()
                w = (row.get('whatsapp_link') or '').strip()
                name = (row.get('company') or '').strip()
                q = (row.get('query') or '').strip()
                text = (name + ' ' + c + ' ' + q).lower()
                
                if p: phone += 1
                if c: cat += 1
                if w: wa += 1
                
                hit_bad = any(b in text for b in BL)
                hit_good = any(g in text for g in WL)
                
                if p and c and hit_good and not hit_bad:
                    precise += 1
                    # industry
                    ind = 'Other'
                    if 'battery' in text or 'lithium' in text or 'lfp' in text: ind = '🔋 Battery'
                    elif 'storage' in text: ind = '⚡ Storage'
                    elif 'solar' in text: ind = '☀️ Solar'
                    elif 'electric' in text or 'ev ' in text: ind = '🚗 EV'
                    elif 'importer' in text or 'exporter' in text or 'import' in text or 'export' in text: ind = '💼 Trade'
                    elif 'wholesale' in text or 'warehouse' in text: ind = '📦 Wholesale/Warehouse'
                    elif 'manufacturer' in text or 'factory' in text: ind = '🏭 Manufacturing'
                    by_industry[ind] = by_industry.get(ind, 0) + 1
                    # country
                    by_country_precise[d] = by_country_precise.get(d, 0) + 1
    except:
        pass

target = 1_000_000
need = max(0, target - precise)

print(f"""
{'='*60}
  真实爬取进度 @ {os.popen('time /t').read().strip()}
{'='*60}

  📊 总行数:         {total:>10,}
  ☎️  有电话:        {phone:>10,} ({phone*100//max(total,1)}%)
  🏷️  有分类:        {cat:>10,} ({cat*100//max(total,1)}%)
  💬  有 WA 链接:    {wa:>10,} ({wa*100//max(total,1)}%)
  ✅ 精数据:         {precise:>10,} ({precise*100//max(total,1)}%)

  🎯 目标 100 万精数据
  还差:              {need:>10,}
  ETA (@25K/h):      {need/25000:.1f} 小时

{'='*60}
  🏭 行业分布 (精数据)
{'='*60}""")

for k, v in sorted(by_industry.items(), key=lambda x: -x[1]):
    print(f"  {k:30s}: {v:>8,} ({v*100//max(precise,1)}%)")

print(f"""
{'='*60}
  🌍 Top 10 国家 (精数据)
{'='*60}""")

for k, v in sorted(by_country_precise.items(), key=lambda x: -x[1])[:10]:
    print(f"  {k:30s}: {v:>8,}")

print(f"""
{'='*60}""")
