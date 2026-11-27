"""一键验证: 速率 + 展会导入 + 状态"""
import os, time, json, csv, subprocess, sys

BASE = r"."

print("=" * 60)
print("  v2 Crawler Status Report")
print("=" * 60)

# 1. Done URL 速率
done_path = os.path.join(BASE, '_done_urls.log')
b = 0
if os.path.exists(done_path):
    with open(done_path, 'r', encoding='utf-8', errors='replace') as f:
        b = sum(1 for _ in f)
print(f"\n[1] Rate Test (25s)")
print(f"  Before: {b:,}")
time.sleep(25)
a = 0
if os.path.exists(done_path):
    with open(done_path, 'r', encoding='utf-8', errors='replace') as f:
        a = sum(1 for _ in f)
delta = a - b
rate = delta / 25
print(f"  After:  {a:,}")
print(f"  Delta:  {delta:,} in 25s")
print(f"  Rate:   {rate:.1f} URL/s (target: 50)")

# 2. Python 进程
print(f"\n[2] Python Processes")
r = subprocess.run(['tasklist', '/fi', 'imagename eq python.exe'], capture_output=True, text=True)
lines = [l for l in r.stdout.split('\n') if 'python' in l.lower()]
print(f"  Count: {len(lines)}")
for l in lines:
    print(f"  {l.strip()[:80]}")

# 3. Queue
print(f"\n[3] Queue Status")
with open(os.path.join(BASE, '_global_queue.json'), 'r', encoding='utf-8') as f:
    q = json.load(f)
remaining = len(q) - a
print(f"  Total queue:  {len(q):,}")
print(f"  Done (log):   {a:,}")
print(f"  Remaining:    {remaining:,}")
if rate > 0:
    print(f"  ETA:          {remaining/rate/3600:.1f} hours")

# 4. Quick CSV stats
print(f"\n[4] CSV Sample (first 5 countries with data)")
cnt = 0
for d in sorted(os.listdir(BASE)):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'): continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if os.path.exists(csvp):
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            rc = sum(1 for _ in f) - 1
        if rc > 0:
            print(f"  {d}: {rc:,} rows")
            cnt += 1
            if cnt >= 5: break

print(f"\n[5] Run show import...")
r2 = subprocess.run([sys.executable, '_import_shows.py'], capture_output=True, text=True, cwd=BASE)
print(r2.stdout[-500:] if r2.stdout else "(no output)")
if r2.stderr:
    print("stderr:", r2.stderr[-300:])

print("\n" + "=" * 60)
print("  DONE")
print("=" * 60)
