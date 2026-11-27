"""快速测爬虫能不能正常启动 + 实时保存"""
import os, sys, json, csv

BASE = r"."
QUEUE = os.path.join(BASE, "_global_queue.json")
DONE = os.path.join(BASE, "_scraped_urls.json")

# 1. 检查 queue
with open(QUEUE, 'r', encoding='utf-8') as f:
    queue = json.load(f)

done_urls = set()
if os.path.exists(DONE):
    with open(DONE, 'r', encoding='utf-8') as f:
        done_urls = set(json.load(f))

EXCLUDE_COUNTRIES = {'China', 'China_Import'}
pending = [q for q in queue if q.get('country','') not in EXCLUDE_COUNTRIES and q['url'] not in done_urls]

print(f"Queue total: {len(queue):,}")
print(f"Done: {len(done_urls):,}")
print(f"Pending: {len(pending):,}")

# 2. 检查 CSV 最后修改时间
import time
total = 0
latest_mtime = 0
for d in os.listdir(BASE):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'): continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if not os.path.exists(csvp): continue
    try:
        m = os.path.getmtime(csvp)
        latest_mtime = max(latest_mtime, m)
        total += sum(1 for _ in open(csvp, 'r', encoding='utf-8-sig', errors='replace')) - 1
    except: pass

age = (time.time() - latest_mtime) / 60
print(f"\nTotal CSV rows: {total:,}")
print(f"最新修改: {age:.0f} 分钟前")

# 3. 检查 _v7.py 语法
print("\n检查 v7.py 语法...")
try:
    import py_compile
    py_compile.compile(os.path.join(BASE, '_v7.py'), doraise=True)
    print("✅ 语法 OK")
except py_compile.PyCompileError as e:
    print(f"❌ 语法错误: {e}")

# 4. 看 v7.py 关键函数
print("\n检查关键代码...")
with open(os.path.join(BASE, '_v7.py'), 'r', encoding='utf-8') as f:
    code = f.read()
    
if 'while True:' in code:
    print("✅ 有外层无限循环")
else:
    print("❌ 没有外层循环！")
    
if 'save_done_urls' in code:
    print("✅ 有断点保存函数")
else:
    print("❌ 没有断点保存")
    
if 'consec_err >= 20' in code:
    print("✅ 有错误冷却机制")
else:
    print("❌ 没有错误冷却")
    
if 'whatsapp_link' in code:
    print("✅ 有 WA 自动生成")
else:
    print("❌ 没有 WA 自动生成")
