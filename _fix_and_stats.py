"""修复 Ukraine_pm_energy.csv 编码损坏 + 查看各国家数据现状"""
import os, csv

BASE = r'.'

# 1. 修复乌克兰 PM CSV
ua_pm = os.path.join(BASE, 'Ukraine', 'Ukraine_pm_energy.csv')
if os.path.exists(ua_pm):
    try:
        with open(ua_pm, 'r', encoding='utf-8-sig') as f:
            rows = list(csv.DictReader(f))
        print(f"✅ Ukraine PM CSV读取成功: {len(rows)} 条")
    except UnicodeDecodeError:
        print(f"⚠️ UTF-8读取失败, 尝试latin-1...")
        try:
            with open(ua_pm, 'r', encoding='latin-1') as f:
                rows = list(csv.DictReader(f))
            print(f"   latin-1成功: {len(rows)} 条")
            # 清洗后重新保存
            FIELDS = rows[0].keys() if rows else ['country','city','company','phone','category','address','rating','reviews','query','source','first_seen']
            with open(ua_pm, 'w', encoding='utf-8-sig', newline='') as f:
                w = csv.DictWriter(f, fieldnames=list(FIELDS))
                w.writeheader()
                w.writerows(rows)
            print(f"   ✅ 已修复并保存为utf-8-sig")
        except Exception as e2:
            print(f"   ❌ latin-1也失败: {e2}")
            # 最后手段: 二进制读取替换
            print("   尝试二进制errors=replace...")
            with open(ua_pm, 'rb') as f:
                raw = f.read()
            text = raw.decode('utf-8', errors='replace')
            with open(ua_pm, 'w', encoding='utf-8-sig') as f:
                f.write(text)
            print(f"   ✅ 二进制修复完成")

# 2. 统计各国 _pm_energy.csv 数据量
print(f"\n📊 PM脚本产出各国数据量:")
pm_counts = {}
for fname in sorted(os.listdir(BASE)):
    fpath = os.path.join(BASE, fname)
    if not os.path.isdir(fpath):
        continue
    for csv_f in os.listdir(fpath):
        if csv_f.endswith('_pm_energy.csv'):
            csv_path = os.path.join(fpath, csv_f)
            try:
                with open(csv_path, 'r', encoding='utf-8-sig', errors='replace') as f:
                    cnt = sum(1 for _ in csv.DictReader(f))
                pm_counts[fname] = cnt
                bar = '█' * min(cnt // 50, 40)
                print(f"  {fname:20s}: {cnt:5d} {bar}")
            except Exception as e:
                print(f"  {fname:20s}: ❌ 读取失败 {e}")

print(f"\nPM脚本覆盖国家数: {len(pm_counts)}")
print(f"PM脚本总企业数: {sum(pm_counts.values())}")
