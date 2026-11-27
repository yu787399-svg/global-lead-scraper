"""彻底去除中国(China + China_Import) — 从队列+数据+导出"""
import json, os, csv, shutil
from pathlib import Path

BASE = r'.'
CN = {'China', 'China_Import'}

# ============ 1. 从所有队列文件里删掉中国 ============
print("📥 清理队列文件...")
for fname in os.listdir(BASE):
    if fname.startswith('_global_queue') and fname.endswith('.json'):
        fp = os.path.join(BASE, fname)
        try:
            q = json.load(open(fp, 'r', encoding='utf-8'))
        except:
            continue
        before = len(q)
        q2 = [x for x in q if x.get('country') not in CN]
        removed = before - len(q2)
        json.dump(q2, open(fp, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
        print(f"   {fname}: 删{removed}条, 剩{len(q2)}")

# ============ 2. 删除已爬取的中国文件夹 ============
print("\n🗑️  删除已爬取的中国数据...")
for name in ['China', 'China_Import']:
    fp = os.path.join(BASE, name)
    if os.path.isdir(fp):
        shutil.rmtree(fp)
        print(f"   删除文件夹: {fp}")
    else:
        print(f"   不存在: {fp}")

# ============ 3. 全局汇总表里也去掉 ============
print("\n📊 清理全局汇总...")
master = os.path.join(BASE, '_全球储能电动车企业汇总.csv')
if os.path.exists(master):
    rows = []
    with open(master, 'r', encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            if row.get('country') not in CN:
                rows.append(row)
    with open(master, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ['country'])
        w.writeheader()
        w.writerows(rows)
    print(f"   汇总表: {len(rows)} 条 (已去中国)")

print("\n✅ 完成! 中国数据已全部移除")
