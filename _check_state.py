import os, csv, json, time

BASE = r"."

# 1. CSV 总数据
total = 0
country_count = 0
for d in os.listdir(BASE):
    dpath = os.path.join(BASE, d)
    if not os.path.isdir(dpath) or '_' not in d: continue
    csvp = os.path.join(dpath, d + '_energy.csv')
    if not os.path.exists(csvp): continue
    try:
        with open(csvp, 'r', encoding='utf-8-sig') as f:
            c = sum(1 for _ in f) - 1
        if c > 0:
            total += c
            country_count += 1
    except: pass

print(f'📊 CSV 总企业: {total:,} | {country_count} 个国家')

# 2. 已爬 URL
done_count = 0
if os.path.exists(os.path.join(BASE, '_scraped_urls.json')):
    with open(os.path.join(BASE, '_scraped_urls.json')) as f:
        done = json.load(f)
        done_count = len(done)
print(f'✅ 已爬 URL: {done_count:,}')

# 3. 最近修改的 CSV
files = []
for d in os.listdir(BASE):
    dpath = os.path.join(BASE, d)
    if not os.path.isdir(dpath) or '_' not in d: continue
    csvp = os.path.join(dpath, d + '_energy.csv')
    if os.path.exists(csvp):
        st = os.stat(csvp)
        files.append((st.st_mtime, csvp, st.st_size))
files.sort(reverse=True)
print('\n📁 最近修改的 CSV:')
for mtime, path, size in files[:5]:
    ts = time.strftime('%H:%M:%S', time.localtime(mtime))
    print(f'  {ts} | {size//1024}KB | {os.path.basename(os.path.dirname(path))}')
