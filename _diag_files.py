import os, csv, time

BASE = r"."

# 1. 查几个国家 CSV 的最后修改时间 + 行数 + 有无 whatsapp_link 列
print("=" * 60)
print("CSV 文件状态抽查")
print("=" * 60)

samples = ['United_States', 'Germany', 'India', 'Russia', 'Brazil']
for d in samples:
    csvp = os.path.join(BASE, d, d + '_energy.csv')
    if os.path.exists(csvp):
        mtime = os.path.getmtime(csvp)
        age_min = (time.time() - mtime) / 60
        size_mb = os.path.getsize(csvp) / 1024 / 1024
        
        # 读列头 + 最后 3 行
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            reader = csv.DictReader(f)
            cols = reader.fieldnames
            has_wa = 'whatsapp_link' in cols
            
            # 数行数 + 看最后 3 行的 WA
            rows = list(reader)
            total = len(rows)
            last_3 = rows[-3:] if len(rows) >= 3 else rows
            
            wa_count = sum(1 for r in rows if (r.get('whatsapp_link') or '').strip())
            phone_count = sum(1 for r in rows if (r.get('phone') or '').strip())
            
            print(f"\n📁 {d}/")
            print(f"   文件: {csvp}")
            print(f"   修改: {age_min:.0f} 分钟前 | 大小: {size_mb:.1f}MB | 行数: {total:,}")
            print(f"   有 WA 列: {has_wa} | 有 WA 链接: {wa_count:,}/{phone_count:,} ({wa_count*100//max(phone_count,1)}%)")
            print(f"   列头: {cols}")
            
            # 显示最后 3 行
            for i, r in enumerate(last_3):
                phone = r.get('phone', 'N/A')[:20]
                wa = r.get('whatsapp_link', 'N/A')[:40]
                name = r.get('company', 'N/A')[:30]
                print(f"   末尾{i+1}: {name} | {phone} | {wa}")

# 2. 检查 _add_wa_links.py 生成的 WA 链接
print("\n" + "=" * 60)
print("WA 链接生成情况")
print("=" * 60)

wa_script = os.path.join(BASE, '_add_wa_links.py')
if os.path.exists(wa_script):
    print(f"✅ 脚本存在: {wa_script}")
    
    # 查预览 HTML
    preview = os.path.join(BASE, '_whatsapp_preview.html')
    if os.path.exists(preview):
        print(f"✅ 预览 HTML: {os.path.getsize(preview)/1024:.0f}KB")
    else:
        print(f"❌ 预览 HTML 不存在")
        
    # 查 master
    master = os.path.join(BASE, '_master_all.csv')
    if os.path.exists(master):
        mtime = os.path.getmtime(master)
        age = (time.time() - mtime) / 60
        with open(master, 'r', encoding='utf-8-sig', errors='replace') as f:
            r = csv.DictReader(f)
            cols = r.fieldnames
            print(f"✅ _master_all.csv: {os.path.getsize(master)/1024/1024:.0f}MB | {age:.0f}min前 | 有WA列: {'whatsapp_link' in cols}")
    else:
        print(f"❌ _master_all.csv 不存在")
else:
    print("❌ _add_wa_links.py 不存在")

# 3. WA 验证状态
print("\n" + "=" * 60)
print("WA 自动验证状态")
print("=" * 60)

wa_val = os.path.join(BASE, '_whatsapp_validated.csv')
if os.path.exists(wa_val):
    with open(wa_val, 'r', encoding='utf-8-sig', errors='replace') as f:
        r = csv.DictReader(f)
        count = 0
        has = 0
        for row in r:
            count += 1
            if row.get('status') == 'has_whatsapp': has += 1
        print(f"✅ 已验证: {count:,} | ✅ 有WA: {has:,}")
else:
    print("❌ 验证文件不存在（自动验证被反爬封了，之前已测试 wa.me 请求 3 次就 429）")

# 4. done_urls 断点
print("\n" + "=" * 60)
print("断点续传状态")
print("=" * 60)
done = os.path.join(BASE, '_scraped_urls.json')
if os.path.exists(done):
    import json
    with open(done, 'r', encoding='utf-8') as f:
        d = json.load(f)
    print(f"done_urls: {len(d):,} (刚启动还没保存到 200 阈值，继续跑就会写)")
else:
    print("done_urls 还没创建")

print("\n" + "=" * 60)
print(f"当前时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 60)
