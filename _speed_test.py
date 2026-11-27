import os, csv, time, psutil

BASE = r"."

def count():
    t = 0
    for d in os.listdir(BASE):
        dp = os.path.join(BASE, d)
        if not os.path.isdir(dp) or d.startswith('_'): continue
        csvp = os.path.join(dp, d + '_energy.csv')
        if os.path.exists(csvp):
            with open(csvp,'r',encoding='utf-8-sig',errors='replace') as f:
                t += sum(1 for _ in f) - 1
    return t

def procs():
    return [p for p in psutil.process_iter(['name','cmdline']) if p.info['name'] and 'python' in p.info['name'].lower()]

print("=== 真实速度测试 ===")
c1 = count()
print(f"T0: {c1:,}")
print(f"RAM: {psutil.virtual_memory().percent}%")
print(f"Py procs: {len(procs())}")
for p in procs():
    ram = p.memory_info().rss//1024//1024
    cmd = ''
    if p.info.get('cmdline'):
        cmd = ' '.join(p.info['cmdline'][-2:])
    print(f"  PID {p.info['pid']} | {ram}MB | {cmd[:60]}")

time.sleep(120)

c2 = count()
delta = c2 - c1
rate_min = delta / 2
rate_hour = rate_min * 60

print(f"\nT2min: {c2:,}")
print(f"增量: +{delta}")
print(f"速度: {rate_min:.0f}/min | {rate_hour:.0f}/hour")

need = 2_000_000 - c2
eta_hours = need / rate_hour
eta_days = eta_hours / 24

print(f"\n目标: 2,000,000")
print(f"还差: {need:,}")
print(f"还要: {eta_hours:.1f} 小时 ({eta_days:.1f} 天)")
print(f"\nRAM: {psutil.virtual_memory().percent}%")
