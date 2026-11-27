"""
一键生成 WhatsApp 链接 + 更新所有表格
给每个有电话的公司生成 wa.me 链接
更新国家 CSV + 总表 + 预览 HTML

启动: python _add_wa_links.py
"""
import os, csv, re, time, html
from collections import Counter

BASE = r"."
MASTER = os.path.join(BASE, "_master_all.csv")
PREVIEW = os.path.join(BASE, "_whatsapp_preview.html")

def clean_phone(phone):
    """清理号码 + 生成 wa.me 链接"""
    if not phone: return '', ''
    # 保留 + 和数字
    clean = re.sub(r'[^\d+]', '', phone)
    if len(clean) < 6: return '', ''
    # wa.me 不需要 + 前缀
    wa_num = clean.replace('+', '')
    if len(wa_num) < 6: return '', ''
    return f"https://wa.me/{wa_num}", wa_num

print("=" * 60)
print("📱 WhatsApp Link Generator")
print("=" * 60)

total = 0; with_phone = 0; with_wa = 0; updated = 0

# 处理每个国家 CSV
country_files = []
for d in sorted(os.listdir(BASE)):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'): continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if os.path.exists(csvp) and os.path.getsize(csvp) > 50:
        country_files.append((d, csvp))

print(f"\nProcessing {len(country_files)} country CSVs...")

preview_rows = []  # 用于 HTML 预览

for i, (country, csvp) in enumerate(country_files):
    # 读
    with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames)
        
        # 加 whatsapp_link 列
        if 'whatsapp_link' not in fieldnames:
            fieldnames.append('whatsapp_link')
        
        rows = []
        for row in reader:
            total += 1
            phone = row.get('phone', '').strip()
            
            if phone:
                with_phone += 1
                wa_link, wa_num = clean_phone(phone)
                old_wa = row.get('whatsapp_link') or ''
                if wa_link:
                    with_wa += 1
                    if old_wa.strip() != wa_link:
                        row['whatsapp_link'] = wa_link
                        updated += 1
                    if len(preview_rows) < 5000:
                        preview_rows.append({**row, 'whatsapp_link': wa_link})
                else:
                    row['whatsapp_link'] = ''
            else:
                row['whatsapp_link'] = ''
            
            rows.append(row)
    
    # 写回
    with open(csvp, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)
    
    if (i+1) % 20 == 0 or i == len(country_files)-1:
        print(f"  [{i+1}/{len(country_files)}] {country}: {len(rows):,} rows | updated {updated}")

print(f"\n✅ Country CSVs updated!")
print(f"   Total rows: {total:,}")
print(f"   With phone: {with_phone:,} ({with_phone*100//max(total,1)}%)")
print(f"   With WA link: {with_wa:,} ({with_wa*100//max(total,1)}%)")
print(f"   Newly updated: {updated:,}")

# ========== 更新总表 ==========
print(f"\nUpdating master table...")
total_m = 0; updated_m = 0
if os.path.exists(MASTER):
    sz = os.path.getsize(MASTER)
    print(f"  Reading {MASTER} ({sz/1024/1024:.0f} MB)...")
    
    # 分块处理避免内存爆
    TMP = MASTER + '.tmp'
    with open(MASTER, 'r', encoding='utf-8-sig', errors='replace') as fin, \
         open(TMP, 'w', encoding='utf-8-sig', newline='') as fout:
        reader = csv.DictReader(fin)
        fieldnames = list(reader.fieldnames)
        if 'whatsapp_link' not in fieldnames:
            fieldnames.append('whatsapp_link')
        writer = csv.DictWriter(fout, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        
        batch = 0
        for row in reader:
            total_m += 1
            phone = row.get('phone', '').strip()
            if phone:
                wa_link, _ = clean_phone(phone)
                old_wa = row.get('whatsapp_link') or ''
                if wa_link and old_wa.strip() != wa_link:
                    row['whatsapp_link'] = wa_link
                    updated_m += 1
            writer.writerow(row)
            batch += 1
            if batch >= 50000:
                print(f"    {total_m:,} rows processed...")
                batch = 0
    
    os.replace(TMP, MASTER)
    new_sz = os.path.getsize(MASTER)
    print(f"  Master updated: {total_m:,} rows, +{updated_m:,} links")
    print(f"  Size: {sz/1024/1024:.0f} → {new_sz/1024/1024:.0f} MB")

# ========== 生成预览 HTML ==========
print(f"\nGenerating preview HTML (first 5000)...")

with open(PREVIEW, 'w', encoding='utf-8') as f:
    f.write("""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>WhatsApp Business Directory - Preview</title>
<style>
body { font-family: -apple-system, Arial, sans-serif; margin: 20px; background: #f5f5f5; }
h1 { color: #075E54; }
table { width: 100%; border-collapse: collapse; background: white; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
th { background: #075E54; color: white; padding: 10px; text-align: left; position: sticky; top: 0; }
td { padding: 8px 10px; border-bottom: 1px solid #eee; }
tr:hover { background: #f0f9f0; }
.wa-btn { background: #25D366; color: white; padding: 4px 12px; border-radius: 20px; text-decoration: none; font-size: 13px; font-weight: bold; display: inline-block; }
.wa-btn:hover { background: #1EBE5D; }
.wa-btn-no { background: #ccc; color: white; padding: 4px 12px; border-radius: 20px; text-decoration: none; font-size: 13px; }
.cat { background: #e7f3ff; padding: 2px 8px; border-radius: 10px; font-size: 12px; }
input { padding: 8px 12px; width: 300px; margin-bottom: 20px; border: 1px solid #ddd; border-radius: 4px; }
.stats { margin: 10px 0; color: #666; }
</style>
</head>
<body>
<h1>📱 Global Energy/EV Business Directory</h1>
<div class="stats">Showing first 5,000 of 700,000+ | Click 💬 to open WhatsApp (if number is valid, profile will appear)</div>
<input type="text" id="search" placeholder="Search company, country, category..." onkeyup="filterTable()">
<table id="tbl">
<tr><th>Country</th><th>Company</th><th>Phone</th><th>Category</th><th>WhatsApp</th></tr>
""")
    
    for row in preview_rows:
        country = html.escape(row.get('country',''))
        company = html.escape(row.get('company','')[:60])
        phone = html.escape(row.get('phone',''))
        cat = html.escape(row.get('category','')[:40])
        wa = row.get('whatsapp_link','')
        
        if wa:
            wa_btn = f'<a class="wa-btn" href="{wa}" target="_blank">💬 WhatsApp</a>'
        else:
            wa_btn = '<span class="wa-btn-no">No Phone</span>'
        
        f.write(f'<tr><td>{country}</td><td>{company}</td><td>{phone}</td><td><span class="cat">{cat}</span></td><td>{wa_btn}</td></tr>\n')
    
    f.write("""</table>
<script>
function filterTable() {
    const q = document.getElementById('search').value.toLowerCase();
    const rows = document.querySelectorAll('#tbl tr:not(:first-child)');
    rows.forEach(r => {
        const text = r.textContent.toLowerCase();
        r.style.display = text.includes(q) ? '' : 'none';
    });
}
</script>
</body>
</html>""")

print(f"✅ Preview HTML: {PREVIEW}")
print(f"   Double-click to open in browser")
print(f"   Click 💬 button → opens WhatsApp (shows profile = valid!)")

print(f"\n{'='*60}")
print(f"Done! Updated all tables with WhatsApp links.")
print(f"{'='*60}")
