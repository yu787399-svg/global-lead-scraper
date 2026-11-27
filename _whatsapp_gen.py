"""
生成 WhatsApp wa.me 链接 — 零 API！
直接给 CSV 每一行加一个 whatsapp_link 列
格式：https://wa.me/<国际号码>?text=你好，我是从 Google Maps 找到你的
"""
import os, csv, re, json
from collections import Counter
from urllib.parse import quote

BASE = r"."
FIELDS = ['country','city','company','phone','email','category','website','address','query','source','first_seen','place_url','whatsapp_link']

# 国家代码表（ISO 3166-1 alpha-2 → E.164 区号）
COUNTRY_CODE = {
    'United_States': '1', 'United_States_of_America': '1',
    'Canada': '1',
    'United_Kingdom': '44', 'UK': '44',
    'Australia': '61', 'New_Zealand': '64',
    'Singapore': '65', 'Malaysia': '60', 'Indonesia': '62', 'Philippines': '63', 'Thailand': '66', 'Vietnam': '84',
    'India': '91', 'Pakistan': '92', 'Bangladesh': '880', 'Sri_Lanka': '94', 'Nepal': '977',
    'China': '86', 'Hong_Kong': '852', 'Taiwan': '886',
    'Japan': '81', 'South_Korea': '82',
    'UAE': '971', 'Saudi_Arabia': '966', 'Qatar': '974', 'Kuwait': '965', 'Bahrain': '973', 'Oman': '968',
    'Iran': '98', 'Iraq': '964', 'Israel': '972', 'Jordan': '962', 'Lebanon': '961',
    'Turkey': '90',
    'Germany': '49', 'France': '33', 'Italy': '39', 'Spain': '34', 'Portugal': '351',
    'Netherlands': '31', 'Belgium': '32', 'Switzerland': '41', 'Austria': '43',
    'Sweden': '46', 'Norway': '47', 'Denmark': '45', 'Finland': '358',
    'Poland': '48', 'Czech': '420', 'Czech_Republic': '420', 'Hungary': '36',
    'Greece': '30', 'Russia': '7', 'Ukraine': '380', 'Belarus': '375',
    'Brazil': '55', 'Argentina': '54', 'Mexico': '52', 'Chile': '56', 'Colombia': '57',
    'Peru': '51', 'Ecuador': '593', 'Venezuela': '58', 'Paraguay': '595', 'Bolivia': '591',
    'South_Africa': '27', 'Nigeria': '234', 'Kenya': '254', 'Egypt': '20',
    'Morocco': '212', 'Tunisia': '216', 'Algeria': '213',
    'Ethiopia': '251', 'Tanzania': '255', 'Ghana': '233', 'Uganda': '256',
    'Kazakhstan': '7', 'Uzbekistan': '998', 'Almaty': '7',
    'Serbia': '381', 'Croatia': '385', 'Slovakia': '421', 'Slovenia': '386',
    'Romania': '40', 'Bulgaria': '359',
    'Panama': '507', 'Costa_Rica': '506', 'Guatemala': '502',
    'Cameroon': '237', 'Angola': '244', 'Mozambique': '258', 'Zimbabwe': '263', 'Mali': '223',
    'Senegal': '221', 'Ghana': '233', 'Democratic_Republic_of_the_Congo': '243',
}

def make_wa_link(raw_phone, country):
    """把原始号码转成 wa.me 链接"""
    if not raw_phone or len(raw_phone.strip()) < 7:
        return ''
    
    # 清洗：只留数字和+
    digits = re.sub(r'[^\d+]', '', raw_phone.strip())
    digits = digits.replace('+', '')  # 去掉 +，后面加
    
    if len(digits) < 7:
        return ''
    
    # 如果已经以国际区号开头（2-3位），直接用
    # 否则加国家代码
    code = COUNTRY_CODE.get(country, '')
    
    if digits.startswith(code) and len(digits) > len(code) + 6:
        # 已经有国家代码
        e164 = digits
    elif code:
        # 补国家代码
        e164 = code + digits.lstrip('0')
    else:
        # 不知道国家代码，尽量用
        e164 = digits
    
    # WhatsApp 号码不能超过 15 位（E.164 限制）
    if len(e164) > 15 or len(e164) < 7:
        return ''
    
    # 号码必须是手机号（大部分国家固定电话也能 WhatsApp，但前缀不同）
    # 这里不管，直接生成，用户自己点了试
    msg = f'你好，我从 Google Maps 找到贵公司，想了解合作事宜'
    msg_enc = quote(msg)
    return f'https://wa.me/{e164}?text={msg_enc}'

# ===== 处理所有国家 CSV =====
total = 0
with_phone = 0
with_wa = 0
wa_generated = 0

for d in sorted(os.listdir(BASE)):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'): continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if not os.path.exists(csvp) or os.path.getsize(csvp) < 50: continue
    
    rows = []
    country = d
    file_changed = False
    
    with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
        r = csv.DictReader(f)
        for row in r:
            total += 1
            phone = row.get('phone', '').strip()
            if phone:
                with_phone += 1
                wa = make_wa_link(phone, country)
                if wa:
                    row['whatsapp_link'] = wa
                    with_wa += 1
                    wa_generated += 1
                elif not row.get('whatsapp_link'):
                    row['whatsapp_link'] = ''
                    file_changed = True
            else:
                row['whatsapp_link'] = ''
            
            rows.append(row)
    
    # 写回
    with open(csvp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

print(f"✅ WhatsApp wa.me 链接已生成！")
print(f"   总行数: {total:,}")
print(f"   有电话: {with_phone:,} ({with_phone*100//max(total,1)}%)")
print(f"   生成 WA 链接: {with_wa:,} ({with_wa*100//max(with_phone,1)}% of phones)")
print()

# 生成预览 CSV（只带 WA 链接的）
PREVIEW = os.path.join(BASE, "_with_whatsapp.csv")
count = 0
with open(PREVIEW, 'w', encoding='utf-8-sig', newline='') as out:
    w = csv.writer(out)
    w.writerow(['国家','城市','公司名称','电话','WhatsApp 链接'])
    for d in sorted(os.listdir(BASE)):
        dp = os.path.join(BASE, d)
        if not os.path.isdir(dp) or d.startswith('_'): continue
        csvp = os.path.join(dp, d + '_energy.csv')
        if not os.path.exists(csvp): continue
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            r = csv.DictReader(f)
            for row in r:
                wa = row.get('whatsapp_link', '')
                if wa:
                    w.writerow([
                        row.get('country',''), row.get('city',''),
                        row.get('company',''), row.get('phone',''), wa
                    ])
                    count += 1
                if count >= 50000: break  # 预览最多 5 万条
        if count >= 50000: break

print(f"📄 WhatsApp 预览 CSV（前 5 万条）: {PREVIEW}")
print(f"   行数: {count:,}")
print()

# 生成简单 HTML 预览
HTML = os.path.join(BASE, "_whatsapp_preview.html")
with open(HTML, 'w', encoding='utf-8') as h:
    h.write('<!DOCTYPE html><html><head><meta charset="utf-8"><title>WhatsApp 链接预览</title>')
    h.write('<style>body{font-family:sans-serif;padding:20px;}table{border-collapse:collapse;width:100%;}')
    h.write('th,td{border:1px solid #ddd;padding:8px;text-align:left;}th{background:#25D366;color:white;}')
    h.write('tr:nth-child(even){background:#f9f9f9;}a{color:#25D366;text-decoration:none;}')
    h.write('.count{font-size:18px;margin-bottom:10px;}input{padding:8px;width:300px;margin-bottom:10px;}</style>')
    h.write('</head><body>')
    h.write(f'<h2>📱 WhatsApp wa.me 链接预览</h2>')
    h.write(f'<p class="count">共 {with_wa:,} 条带 WhatsApp 链接的企业数据</p>')
    h.write(f'<p><input type="text" id="search" placeholder="🔍 搜索公司名/电话/国家..."></p>')
    h.write('<table><thead><tr><th>国家</th><th>公司</th><th>电话</th><th>WhatsApp</th></tr></thead><tbody>')
    
    preview_count = 0
    for d in sorted(os.listdir(BASE)):
        dp = os.path.join(BASE, d)
        if not os.path.isdir(dp) or d.startswith('_'): continue
        csvp = os.path.join(dp, d + '_energy.csv')
        if not os.path.exists(csvp): continue
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            r = csv.DictReader(f)
            for row in r:
                wa = row.get('whatsapp_link', '')
                if wa and preview_count < 1000:
                    h.write(f'<tr><td>{row.get("country","")}</td>')
                    h.write(f'<td>{row.get("company","")}</td>')
                    h.write(f'<td>{row.get("phone","")}</td>')
                    h.write(f'<td><a href="{wa}" target="_blank">💬 发消息</a></td></tr>')
                    preview_count += 1
        if preview_count >= 1000: break
    
    h.write('</tbody></table>')
    h.write('<script>document.getElementById("search").addEventListener("input",function(e){var s=e.target.value.toLowerCase();document.querySelectorAll("tbody tr").forEach(function(tr){tr.style.display=tr.textContent.toLowerCase().includes(s)?"":"none";});});</script>')
    h.write('</body></html>')

print(f"🌐 WhatsApp 预览 HTML（前 1000 条）: {HTML}")
print(f"   直接双击打开浏览器！点 💬 发消息 就能跳 WhatsApp！")
print()
print("💡 使用方法:")
print("   1. 打开 HTML 或 CSV 找到感兴趣的公司")
print("   2. 点击 WhatsApp 链接 → 自动跳转 WhatsApp 发消息")
print("   3. 如果跳不过去 → 说明这个号码不是 WhatsApp 号（座机/不存在）")
print("      直接手动过滤掉就行！")
