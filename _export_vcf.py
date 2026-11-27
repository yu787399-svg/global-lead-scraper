"""
导出 VCF 通讯录文件 + Excel 汇总表
- 每个国家一个 .vcf
- 全部合并 .vcf (按电话条数分卷, 每卷5000条, 防手机导入爆)
- Excel 汇总表
"""
import os, csv, re
from pathlib import Path

BASE = r'.'
OUT_VCF = os.path.join(BASE, '_vcf_contacts')
OUT_EXCEL = os.path.join(BASE, '_excel_export')
os.makedirs(OUT_VCF, exist_ok=True)
os.makedirs(OUT_EXCEL, exist_ok=True)

SKIP_CATS = {'EV充电','充电站'}
SKIP_KW = ['charging station','ev charging','充电站','充电桩','换电','ladestation','sarj','зарядная']

def sanitize(v):
    if not v: return ''
    v = v.replace('\r',' ').replace('\n',' ').replace(',',' ')
    v = re.sub(r'\s+',' ',v).strip()
    return v[:200]

def vcf_escape(v):
    return sanitize(v).replace('\\','\\\\').replace(';','\\;').replace(',','\\,').replace('\n','\\n')

def is_skip(row):
    cat = (row.get('category') or '').lower()
    for kw in SKIP_KW:
        if kw.lower() in cat or kw.lower() in (row.get('query') or '').lower():
            return True
    return cat in SKIP_CATS or row.get('category') in SKIP_CATS

def read_all():
    """扫所有国家文件夹 + global_results 合并"""
    all_rows = []
    seen = set()
    
    for root, dirs, files in os.walk(BASE):
        # 跳过输出目录和内部目录
        if '_vcf_contacts' in root or '_excel_export' in root or '_global_results' in root:
            continue
        for f in files:
            if not f.endswith('.csv') or '汇总' in f or '_master' in f or '_summary' in f:
                continue
            fp = os.path.join(root, f)
            try:
                with open(fp,'r',encoding='utf-8-sig') as fh:
                    for row in csv.DictReader(fh):
                        key = (row.get('company',''), row.get('phone',''))
                        if key[0] and key[1] and key not in seen and not is_skip(row):
                            seen.add(key)
                            row['_country'] = os.path.basename(root)
                            all_rows.append(row)
            except Exception as e:
                pass
    return all_rows

def make_vcf(row):
    name = vcf_escape(row.get('company','') or 'Unknown')
    phone = vcf_escape(row.get('phone',''))
    country = vcf_escape(row.get('country') or row.get('_country',''))
    city = vcf_escape(row.get('city',''))
    cat = vcf_escape(row.get('category',''))
    addr = vcf_escape(row.get('address',''))
    site = vcf_escape(row.get('place_url',''))
    
    # 备注: 国家|城市|分类|地址|来源
    note_parts = [country, city, cat]
    if addr: note_parts.append(addr[:100])
    note = vcf_escape(' | '.join([p for p in note_parts if p]))
    
    return f"""BEGIN:VCARD
VERSION:3.0
N:{name}
FN:{name}
TEL;TYPE=WORK,VOIP:{phone}
NOTE:{note}
END:VCARD
"""

print("📥 扫描所有CSV...")
all_rows = read_all()
print(f"   去重后有电话企业: {len(all_rows)}")

# ============ 每国一个VCF ============
from collections import defaultdict
by_country = defaultdict(list)
for r in all_rows:
    c = r.get('country') or r.get('_country') or 'Unknown'
    by_country[c].append(r)

print(f"\n📇 生成每国VCF ({len(by_country)} 国)...")
for country, rows in by_country.items():
    safe = re.sub(r'[^\w\u4e00-\u9fff-]+','_', country)
    vcf_path = os.path.join(OUT_VCF, f"{safe}_{len(rows)}.vcf")
    with open(vcf_path,'w',encoding='utf-8-sig') as f:
        for r in rows:
            f.write(make_vcf(r))
    print(f"   {country:25s}: {len(rows):5d}条 → {safe}_{len(rows)}.vcf")

# ============ 全部合并VCF (每卷5000条) ============
import math
VOL = 5000
total = len(all_rows)
vols = math.ceil(total / VOL)

print(f"\n📦 合并总VCF ({total}条, 分{vols}卷, 每卷{VOL}条)...")
for i in range(vols):
    chunk = all_rows[i*VOL : (i+1)*VOL]
    vcf_path = os.path.join(OUT_VCF, f"全球储能电动车通讯录_P{i+1}({len(chunk)}条).vcf")
    with open(vcf_path,'w',encoding='utf-8-sig') as f:
        for r in chunk:
            f.write(make_vcf(r))
    print(f"   卷{i+1}: {len(chunk)}条 → {os.path.basename(vcf_path)}")

# ============ Excel 汇总表 ============
print("\n📊 生成Excel汇总表...")
try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill
    
    wb = Workbook()
    
    # Sheet1: 总览
    ws = wb.active
    ws.title = "总览"
    headers = ['国家','有电话企业数','占比']
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='4472C4')
    
    total_phone = sum(len(v) for v in by_country.values())
    for country, rows in sorted(by_country.items(), key=lambda x:-len(x[1])):
        ws.append([country, len(rows), f"{len(rows)/total_phone*100:.1f}%"])
    
    ws.append(['合计', total_phone, '100%'])
    for col, w in enumerate([20,15,10],1):
        for row in ws.iter_cols(min_col=col, max_col=col):
            for c in row: c.alignment = Alignment(horizontal='left')
        ws.column_dimensions[chr(64+col) if col<=26 else 'A'+chr(64+col-26)].width = w
    
    # Sheet2: 全部明细
    ws2 = wb.create_sheet("全部明细")
    FH = ['国家','城市','企业名','电话','分类','地址']
    ws2.append(FH)
    for cell in ws2[1]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='ED7D31')
    ws2.column_dimensions['A'].width = 18
    ws2.column_dimensions['B'].width = 14
    ws2.column_dimensions['C'].width = 30
    ws2.column_dimensions['D'].width = 18
    ws2.column_dimensions['E'].width = 14
    ws2.column_dimensions['F'].width = 40
    
    for r in all_rows:
        ws2.append([
            r.get('country') or r.get('_country',''),
            r.get('city',''),
            r.get('company',''),
            r.get('phone',''),
            r.get('category',''),
            r.get('address','')[:200],
        ])
    
    xlsx_path = os.path.join(OUT_EXCEL, f"全球储能电动车企业_有电话{total_phone}.xlsx")
    wb.save(xlsx_path)
    print(f"   ✅ {xlsx_path}")
    print(f"   Sheet1 总览: {len(by_country)}国")
    print(f"   Sheet2 明细: {total_phone}条")
    
except ImportError:
    print("   openpyxl 未安装, 生成CSV代替...")
    out_path = os.path.join(BASE, '_全球储能电动车有电话汇总.csv')
    with open(out_path,'w',encoding='utf-8-sig',newline='') as f:
        w = csv.DictWriter(f, fieldnames=['country','city','company','phone','category','address'])
        w.writeheader()
        for r in all_rows:
            w.writerow({
                'country': r.get('country') or r.get('_country',''),
                'city': r.get('city',''),
                'company': r.get('company',''),
                'phone': r.get('phone',''),
                'category': r.get('category',''),
                'address': r.get('address',''),
            })
    print(f"   ✅ {out_path}")

print(f"\n{'='*60}")
print(f"✅ 导出完成!")
print(f"   📂 VCF通讯录: {OUT_VCF}")
print(f"   📂 Excel/CSV: {OUT_EXCEL}")
print(f"   总企业数(有电话): {total_phone:,}")
print(f"   覆盖国家: {len(by_country)}")
print(f"   📱 手机导入: 直接双击 .vcf 或导入通讯录APP")
