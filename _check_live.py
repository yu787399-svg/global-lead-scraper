import os, csv, time, json

BASE = r"."

# 等用户指定时间后再查
import sys
wait = int(sys.argv[1]) if len(sys.argv) > 1 else 120
print(f"等 {wait} 秒后查...")
time.sleep(wait)

# 先快照
total_before = 0
latest_mtime_before = 0
for d in os.listdir(BASE):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'): continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if not os.path.exists(csvp): continue
    try:
        m = os.path.getmtime(csvp)
        latest_mtime_before = max(latest_mtime_before, m)
        total_before += sum(1 for _ in open(csvp, 'r', encoding='utf-8-sig', errors='replace')) - 1
    except: pass

# 等一下下再查
time.sleep(10)

# 后快照
total_after = 0
latest_mtime_after = 0
updated_files = []
for d in os.listdir(BASE):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'): continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if not os.path.exists(csvp): continue
    try:
        m = os.path.getmtime(csvp)
        latest_mtime_after = max(latest_mtime_after, m)
        rows = sum(1 for _ in open(csvp, 'r', encoding='utf-8-sig', errors='replace')) - 1
        total_after += rows
        if m > latest_mtime_before:
            updated_files.append((d, rows, m))
    except: pass

# 进程
import psutil
procs = [p for p in psutil.process_iter(['pid','name']) if p.info['name'] and 'python' in p.info['name'].lower() and p.memory_info().rss > 100*1024*1024]

# done_urls
done_file = os.path.join(BASE, '_scraped_urls.json')
done_count = 0
if os.path.exists(done_file):
    with open(done_file, 'r', encoding='utf-8') as f:
        done_count = len(json.load(f))

# RAM
r = psutil.virtual_memory()

print(f"""
{'='*60}
  实时存储验证
{'='*60}

  🕐 等待 {wait} 秒

  📊 行数变化:
     开始: {total_before:>10,}
     现在: {total_after:>10,}
     新增: {total_after - total_before:>+10,}  {'✅ 实时存储正常!' if total_after > total_before else '⚠️ 没增长...'}

  📁 被修改的文件数: {len(updated_files)}
  🕒 最新修改: {time.strftime('%H:%M:%S', time.localtime(latest_mtime_after))} ({(time.time()-latest_mtime_after)/60:.0f}分钟前)

  🐍 爬虫进程: {len(procs)} 个（每个 >100MB）
  🔖 已完成 URL: {done_count:,}
  💾 RAM: {r.percent}%

  📁 最近修改的 5 个文件:
""")

for d, rows, mt in sorted(updated_files, key=lambda x: -x[2])[:5]:
    print(f"     {d:30s} | {rows:>8,}行 | {time.strftime('%H:%M:%S', time.localtime(mt))}")

print(f"\n{'='*60}")
