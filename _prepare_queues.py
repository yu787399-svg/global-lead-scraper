import json, os, re, shutil

QF = '_global_queue.json'
print(f"📂 检查 {QF}...")

# 1. 先尝试直接解析
try:
    q = json.load(open(QF, 'r', encoding='utf-8'))
    print(f"   ✅ 主队列OK: {len(q)} 条")
except Exception as e:
    print(f"   ❌ 主队列损坏: {e}")
    # 尝试去控制字符
    with open(QF, 'r', encoding='utf-8', errors='replace') as f:
        raw = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', f.read())
    try:
        q = json.loads(raw)
        json.dump(q, open(QF, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
        print(f"   ✅ 修复成功: {len(q)} 条")
    except Exception as e2:
        print(f"   ❌ 彻底损坏: {e2}")
        # 重建!
        print("   🔄 重新运行 _expand_to_million.py 来重建队列...")
        os.system('python _expand_to_million.py')
        q = json.load(open(QF, 'r', encoding='utf-8'))

# 2. 重置所有failed
for x in q:
    if x['status'] == 'failed':
        x['status'] = 'pending'

# 3. 保存主队列
json.dump(q, open(QF, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
d = sum(1 for x in q if x['status']=='done')
p = sum(1 for x in q if x['status']!='done')
print(f"   主队列: done={d}, pending={p}")

# 4. 复制独立副本给3进程
for suffix in ['asia', 'europe', 'others']:
    dst = f'_global_queue_{suffix}.json'
    shutil.copy2(QF, dst)
    print(f"   📋 复制 → {dst}")

print("\n✅ 完成! 现在可以开3个独立进程了")
