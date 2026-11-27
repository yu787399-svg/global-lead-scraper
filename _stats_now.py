"""统计当前数据量 + 检查待爬 URL"""
import os, json, csv

BASE = r"."

print("=" * 60)
print("📊 当前数据量统计")
print("=" * 60)

# 1. 全局 JSON
gj = os.path.join(BASE, '_all_companies_merged.json')
if os.path.exists(gj):
    with open(gj, 'r', encoding='utf-8') as f:
        data = json.load(f)
    print(f"\n📦 _all_companies_merged.json: {len(data)} 条")
    print(f"   ☎ 有电话: {sum(1 for d in data if d.get('phone'))}")
    print(f"   ✉ 有邮箱: {sum(1 for d in data if d.get('email'))}")
else:
    print("\n⚠️ 没有 _all_companies_merged.json")

# 2. 所有国家 CSV 合计
total_companies = 0
total_with_phone = 0
total_with_email = 0
csv_count = 0

for dname in os.listdir(BASE):
    dpath = os.path.join(BASE, dname)
    if not os.path.isdir(dpath):
        continue
    for fname in os.listdir(dpath):
        if not fname.endswith('.csv'):
            continue
        fpath = os.path.join(dpath, fname)
        try:
            with open(fpath, 'r', encoding='utf-8-sig') as f:
                rows = list(csv.DictReader(f))
            total_companies += len(rows)
            total_with_phone += sum(1 for r in rows if r.get('phone'))
            total_with_email += sum(1 for r in rows if r.get('email'))
            csv_count += 1
        except:
            pass

print(f"\n📁 {csv_count} 个国家 CSV 文件")
print(f"   总企业数: {total_companies}")
print(f"   ☎ 有电话: {total_with_phone}")
print(f"   ✉ 有邮箱: {total_with_email}")

# 3. URLs
for fname in ['_company_urls_master.json', '_urls_to_crawl.json', '_global_queue.json', '_global_queue_asia.json', '_global_queue_europe.json', '_global_queue_others.json']:
    fp = os.path.join(BASE, fname)
    if os.path.exists(fp):
        sz = os.path.getsize(fp)
        if sz < 50_000_000:  # 小文件直接读
            try:
                with open(fp, 'r', encoding='utf-8') as f:
                    d = json.load(f)
                if isinstance(d, list):
                    print(f"\n🔗 {fname}: {len(d)} 条")
                elif isinstance(d, dict):
                    print(f"\n🔗 {fname}: dict keys={list(d.keys())[:5]}")
            except:
                print(f"\n🔗 {fname}: {sz/1024:.1f} KB (无法解析)")
        else:
            print(f"\n🔗 {fname}: {sz/1024/1024:.1f} MB")

# 4. DB 文件
for fname in os.listdir(BASE):
    if fname.endswith('.db'):
        sz = os.path.getsize(os.path.join(BASE, fname))
        print(f"\n🗄️  {fname}: {sz/1024/1024:.1f} MB")

# 5. 国家文件夹 TOP10
countries = []
for dname in os.listdir(BASE):
    dpath = os.path.join(BASE, dname)
    if not os.path.isdir(dpath):
        continue
    c = 0
    for fname in os.listdir(dpath):
        if fname.endswith('.csv'):
            try:
                with open(os.path.join(dpath, fname), 'r', encoding='utf-8-sig') as f:
                    c += sum(1 for _ in csv.DictReader(f))
            except:
                pass
    if c > 0:
        countries.append((dname, c))

countries.sort(key=lambda x: -x[1])
print(f"\n🌍 TOP 15 国家:")
for name, cnt in countries[:15]:
    print(f"   {name:25s}: {cnt:6d}")

# 6. 估算目标: 200万 = 现有多少倍
target = 2_000_000
ratio = target / max(total_companies, 1)
print(f"\n{'='*60}")
print(f"🎯 目标: {target:,} 条")
print(f"📊 现有: {total_companies:,} 条")
print(f"📈 还需: {target - total_companies:,} 条 ({ratio:.1f}x)")
print(f"{'='*60}")
