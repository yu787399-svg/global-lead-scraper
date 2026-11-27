"""快速把 Seattle/LA/Bangalore/Chicago/Houston/Dallas 原始结果转换+导入"""
import os, csv, re, json
from datetime import datetime

BASE = r"."

def save_to_country_csv(country, city, raw_lines):
    """把原始行保存到国家文件夹CSV，自动去重"""
    # 解析原始行 (支持 "名称|电话|类别|地址|评分|评论数" 格式)
    records = []
    for line in raw_lines:
        line = line.strip()
        if not line or line.startswith('==='):
            continue
        # 按 | 分割
        parts = line.split('|')
        if len(parts) < 4:
            continue
        name = parts[0].strip().lstrip('名称:').lstrip('- ').strip()
        phone = parts[1].strip().lstrip('电话:').strip() if len(parts) > 1 else ''
        cat = parts[2].strip().lstrip('类别:').strip() if len(parts) > 2 else '综合'
        addr = parts[3].strip().lstrip('地址:').strip() if len(parts) > 3 else ''
        rating = parts[4].strip().lstrip('评分:').strip() if len(parts) > 4 else ''
        reviews = parts[5].strip().lstrip('评论数:').strip() if len(parts) > 5 else ''
        
        # 清理电话
        if phone in ('未找到', '', '无电话', '未找到电话', '电话未找到'):
            phone = ''
        if phone:
            digits = re.sub(r'[^\d+]', '', phone)
            if len(digits) < 7:
                phone = ''
        
        if not name:
            continue
        
        records.append({
            'country': country, 'city': city, 'company': name,
            'phone': phone, 'email': '', 'website': '',
            'category': cat, 'image_url': '', 'address': addr,
            'rating': rating, 'reviews': reviews, 'source': 'google_maps',
            'first_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        })
    
    # 国家文件夹
    safe_country = re.sub(r'[^\w]', '_', country)
    safe_city = re.sub(r'[^\w]', '_', city)
    country_dir = os.path.join(BASE, safe_country)
    os.makedirs(country_dir, exist_ok=True)
    
    # 城市CSV + 国家总CSV
    city_csv = os.path.join(country_dir, f'{safe_city}_ebike.csv')
    total_csv = os.path.join(country_dir, f'{safe_country}_ebike_energy.csv')
    
    # 读取已有
    existing_city = []
    if os.path.exists(city_csv):
        with open(city_csv, 'r', encoding='utf-8-sig') as f:
            existing_city = list(csv.DictReader(f))
    
    existing_total = []
    if os.path.exists(total_csv):
        with open(total_csv, 'r', encoding='utf-8-sig') as f:
            existing_total = list(csv.DictReader(f))
    
    # 去重 key: company + phone
    city_keys = {(r['company'].lower(), (r.get('phone') or '').lower()) for r in existing_city}
    total_keys = {(r['company'].lower(), (r.get('phone') or '').lower()) for r in existing_total}
    
    city_added = total_added = 0
    for r in records:
        key = (r['company'].lower(), r['phone'].lower())
        if key not in city_keys:
            city_keys.add(key)
            existing_city.append(r)
            city_added += 1
        if key not in total_keys:
            total_keys.add(key)
            existing_total.append(r)
            total_added += 1
    
    # 保存
    FIELDS = ['country','city','company','phone','email','website','category','image_url','address','rating','reviews','source','first_seen']
    for path, rows in [(city_csv, existing_city), (total_csv, existing_total)]:
        with open(path, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
    
    print(f"  ✅ {city}: {city_added}新 → {city_csv.split(chr(92))[-1]} ({len(existing_city)}总)")
    return city_added, total_added

# ============ 运行 ============
TOTAL = 0

# 定义各城市文件 → 国家映射
city_files = {
    'Houston': ('United_States', '_result_houston.txt'),
    'Dallas': ('United_States', '_result_dallas.txt'),
}

print("=" * 60)
print("📊 批量导入城市数据到国家文件夹CSV")
print("=" * 60)

for city, (country, fname) in city_files.items():
    fpath = os.path.join(BASE, fname)
    if not os.path.exists(fpath):
        print(f"  ❌ {fname} 不存在")
        continue
    with open(fpath, 'r', encoding='utf-8') as f:
        text = f.read()
    
    # 按 ===URL 分割
    segments = re.split(r'===URL\d+===', text)
    
    # 合并所有段（跳过第一段空）
    all_lines = []
    for seg in segments:
        for line in seg.split('\n'):
            line = line.strip()
            if line and '|' in line:
                all_lines.append(line)
    
    city_add, total_add = save_to_country_csv(country, city, all_lines)
    TOTAL += city_add

print(f"\n{'='*60}")
print(f"✅ 导入完成! 总计新增: {TOTAL} 条")
print(f"{'='*60}")
