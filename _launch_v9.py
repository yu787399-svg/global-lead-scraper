"""4 进程并行启动器 v9"""
import subprocess, sys, os, time, json, re

BASE = r"."
SCRIPT = os.path.join(BASE, '_crawler_v9.py')
NUM_PROC = 4

# 先清理旧状态文件
for f in os.listdir(BASE):
    if f.startswith('_slice') and f.endswith('_done.json'):
        os.remove(os.path.join(BASE, f))

QUEUE = os.path.join(BASE, '_global_queue.json')
with open(QUEUE, 'r', encoding='utf-8') as f:
    q = json.load(f)
pending = [x for x in q if x.get('status')!='done' and x.get('country','') not in {'China','China_Import'}]

print(f"📦 排除中国后: {len(pending):,} URL")
print(f"🚀 启动 {NUM_PROC} 进程并行 × 15 并发/进程 = 60 总并发")
print(f"{'='*70}")

procs = []
for i in range(NUM_PROC):
    print(f"启动进程 {i}...")
    p = subprocess.Popen(
        [sys.executable, SCRIPT, '--slice', str(i), '--total', str(NUM_PROC)],
        cwd=BASE,
    )
    procs.append(p)
    time.sleep(2)

print(f"\n✅ {len(procs)} 进程已启动! Ctrl+C 可停止")
print(f"\n等待完成...")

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

# 读取状态文件汇总
print(f"\n{'='*70}")
print(f"📊 各进程结果:")
total_added = 0
for f in sorted(os.listdir(BASE)):
    if f.startswith('_slice') and f.endswith('_done.json'):
        with open(os.path.join(BASE, f), 'r') as fh:
            s = json.load(fh)
            total_added += s['added']
            print(f"  slice{s['slice']}: +{s['added']:,} | err={s['err']} | {s['time']:.0f}s")

# CSV 最终统计
total_csv = 0
for dname in os.listdir(BASE):
    dpath = os.path.join(BASE, dname)
    if not os.path.isdir(dpath): continue
    for cf in os.listdir(dpath):
        if cf.endswith('_energy.csv'):
            try:
                with open(os.path.join(dpath, cf), 'r', encoding='utf-8-sig') as f:
                    total_csv += sum(1 for _ in f) - 1
            except: pass

print(f"\n📊 CSV 总企业: {total_csv:,}")
print(f"   本轮新增:   +{total_added:,}")
print(f"   目标:       2,000,000")
if total_csv >= 2_000_000:
    print(f"   🎉 达标! 超出 {total_csv-2_000_000:,}")
else:
    print(f"   📈 还差 {2_000_000-total_csv:,}")
