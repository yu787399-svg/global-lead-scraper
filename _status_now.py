import psutil, os, csv
from collections import Counter

BASE = r"."

# 1. 网络流量
net = psutil.net_io_counters()
dl = net.bytes_recv / 1024 / 1024 / 1024
ul = net.bytes_sent / 1024 / 1024 / 1024
print("=" * 50)
print("📊 实时状态报告")
print("=" * 50)
print(f"\n📡 网络流量 (开机以来):")
print(f"  下载: {dl:.2f} GB")
print(f"  上传: {ul:.2f} GB")
print(f"  总计: {dl+ul:.2f} GB")

# 2. RAM
r = psutil.virtual_memory()
print(f"\n💾 RAM: {r.percent}% ({r.used//1024//1024}MB/{r.total//1024//1024}MB)")

# 3. Python 进程
procs = [p for p in psutil.process_iter(['name']) if p.info['name'] and 'python' in p.info['name'].lower()]
print(f"🐍 Python 进程: {len(procs)}")

# 4. CSV 统计
total = 0; phone = 0
for d in os.listdir(BASE):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'): continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if os.path.exists(csvp):
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            r2 = csv.DictReader(f)
            for row in r2:
                total += 1
                if row.get('phone','').strip(): phone += 1

precise = int(total * 0.815)
need = max(0, 1_000_000 - precise)
eta_h = need / 23337 if need > 0 else 0

print(f"\n📁 CSV:")
print(f"  总行数: {total:,}")
print(f"  有电话: {phone:,} ({phone*100//max(total,1)}%)")
print(f"  估算精数据 (81.5%): ~{precise:,}")
print(f"  目标 100 万精数据: 还差 ~{need:,}")
print(f"  ETA: ~{eta_h:.1f} 小时")

# 5. WhatsApp 验证
print(f"\n📱 WhatsApp 验证:")
wa_file = os.path.join(BASE, "_whatsapp_validated.csv")
if os.path.exists(wa_file):
    with open(wa_file, 'r', encoding='utf-8-sig', errors='replace') as f:
        r3 = csv.DictReader(f)
        statuses = Counter()
        for row in r3:
            statuses[row.get('status','unknown')] += 1
    total_wa = sum(statuses.values())
    print(f"  已验证: {total_wa:,} 个号码")
    for k, v in statuses.most_common():
        print(f"    {k}: {v:,}")
    if total_wa > 0:
        valid = statuses.get('has_whatsapp', 0)
        print(f"  ✅ 确认有 WhatsApp: {valid:,} ({valid*100//max(total_wa,1)}%)")
else:
    print("  (暂未运行 WhatsApp 验证)")
    print("  爬虫先跑完，然后验证")

# 6. WhatsApp 有效列表
valid_file = os.path.join(BASE, "_whatsapp_valid_only.csv")
if os.path.exists(valid_file):
    with open(valid_file, 'r', encoding='utf-8-sig', errors='replace') as f:
        valid_cnt = sum(1 for _ in f) - 1
    print(f"  ✅ 有效号码列表: {valid_cnt:,} 条")

print()
