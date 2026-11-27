"""4 进程并行启动器"""
import subprocess, sys, os, time, json, re

BASE = r"."
SCRIPT = os.path.join(BASE, '_crawler_v6.py')
NUM_PROC = 4

# 先看排除中国后有多少 URL
QUEUE = os.path.join(BASE, '_global_queue.json')
with open(QUEUE, 'r', encoding='utf-8') as f:
    q = json.load(f)
pending = [x for x in q if x.get('status')!='done' and x.get('country','') not in {'China','China_Import'}]
print(f"📦 排除中国后待抓: {len(pending):,} URL")

# 分片
per = len(pending) // NUM_PROC + 1
print(f"   4 进程并行 × 每进程 15 并发 = 总 60 并发")
print(f"   每进程约 {per:,} URL")

procs = []
for i in range(NUM_PROC):
    print(f"\n🚀 启动进程 {i}/{NUM_PROC-1}...")
    p = subprocess.Popen(
        [sys.executable, SCRIPT, '--slice', str(i), '--total', str(NUM_PROC)],
        cwd=BASE,
    )
    procs.append(p)
    time.sleep(2)

print(f"\n✅ {len(procs)} 进程已启动! Ctrl+C 可停止")
print(f"   等进程输出...")

try:
    for p in procs:
        p.wait()
except KeyboardInterrupt:
    print(f"\n⚠️  停止所有进程...")
    for p in procs:
        p.terminate()
    time.sleep(3)
    for p in procs:
        if p.poll() is None:
            p.kill()

# 最终统计
print(f"\n{'='*70}")
print(f"📊 最终统计 (CSV 合计):")
total = 0
for fname in os.listdir(BASE):
    dpath = os.path.join(BASE, fname)
    if not os.path.isdir(dpath): continue
    for cf in os.listdir(dpath):
        if cf.endswith('_energy.csv'):
            try:
                with open(os.path.join(dpath, cf), 'r', encoding='utf-8-sig') as f:
                    total += sum(1 for _ in f) - 1
            except: pass
print(f"   总企业: {total:,}")
print(f"   目标:   2,000,000")
if total >= 2_000_000:
    print(f"   🎉 达标! 超出 {total-2_000_000:,}")
else:
    print(f"   📈 还差 {2_000_000-total:,}")
