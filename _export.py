"""合并所有国家 CSV → 一张总表 + vCard 通讯录"""
import os, csv, re, time
from datetime import datetime

BASE = r"."
OUT_MASTER = os.path.join(BASE, "_master_all.csv")
OUT_VCF = os.path.join(BASE, "_contacts.vcf")  # vCard 通讯录
OUT_CSV = os.path.join(BASE, "_for_contacts.csv")  # Excel 打开友好

FIELDS = ['country','city','company','phone','email','category','website','address','query','source','first_seen','place_url']

def merge():
    print("📂 扫描国家文件夹...")
    files = []
    for d in os.listdir(BASE):
        dp = os.path.join(BASE, d)
        if not os.path.isdir(dp) or d.startswith('_'): continue
        csvp = os.path.join(dp, d + '_energy.csv')
        if os.path.exists(csvp) and os.path.getsize(csvp) > 0:
            files.append(csvp)
    
    print(f"✅ 找到 {len(files)} 个国家 CSV")
    
    total = 0; with_phone = 0; with_email = 0
    countries = {}
    
    with open(OUT_MASTER, 'w', encoding='utf-8-sig', newline='') as master:
        wm = csv.DictWriter(master, fieldnames=FIELDS)
        wm.writeheader()
        
        for fp in files:
            country = os.path.basename(os.path.dirname(fp))
            try:
                with open(fp, 'r', encoding='utf-8-sig', errors='replace') as f:
                    r = csv.DictReader(f)
                    for row in r:
                        total += 1
                        if row.get('phone','').strip(): with_phone += 1
                        if row.get('email','').strip(): with_email += 1
                        countries[country] = countries.get(country, 0) + 1
                        wm.writerow(row)
            except Exception as e:
                print(f"  ⚠️  {country}: {e}")
    
    sz = os.path.getsize(OUT_MASTER)
    print(f"\n✅ 总表已生成: {OUT_MASTER}")
    print(f"   总行数: {total:,}")
    print(f"   有电话: {with_phone:,} ({with_phone*100//max(total,1)}%)")
    print(f"   有邮箱: {with_email:,} ({with_email*100//max(total,1)}%)")
    print(f"   大小: {sz/1024/1024:.1f} MB")
    
    # 国家分布 TOP 10
    print(f"\n📊 TOP 10 国家:")
    for c, n in sorted(countries.items(), key=lambda x:-x[1])[:10]:
        print(f"  {c:25s} {n:>8,}")
    
    return total

def export_contacts():
    """导出通讯录友好格式"""
    print("\n📱 生成通讯录导出...")
    
    # CSV 简化版 (Excel 友好)
    COLUMNS = ['国家','城市','公司名称','电话','业务类型','地址']
    with open(OUT_CSV, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        for d in os.listdir(BASE):
            dp = os.path.join(BASE, d)
            if not os.path.isdir(dp) or d.startswith('_'): continue
            csvp = os.path.join(dp, d + '_energy.csv')
            if not os.path.exists(csvp): continue
            try:
                with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as cf:
                    r = csv.DictReader(cf)
                    for row in r:
                        w.writerow([
                            row.get('country',''),
                            row.get('city',''),
                            row.get('company',''),
                            row.get('phone',''),
                            row.get('category',''),
                            row.get('address','')
                        ])
            except: pass
    
    sz = os.path.getsize(OUT_CSV)
    print(f"✅ 通讯录 CSV: {OUT_CSV}")
    print(f"   大小: {sz/1024/1024:.1f} MB (Excel 直接打开)")
    
    # vCard (.vcf) — Windows 通讯录 / Outlook / 手机都能导入
    count = 0
    with open(OUT_VCF, 'w', encoding='utf-8') as vf:
        vf.write("BEGIN:VCARD\nVERSION:3.0\n")  # header
        for d in os.listdir(BASE):
            dp = os.path.join(BASE, d)
            if not os.path.isdir(dp) or d.startswith('_'): continue
            csvp = os.path.join(dp, d + '_energy.csv')
            if not os.path.exists(csvp): continue
            try:
                with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as cf:
                    r = csv.DictReader(cf)
                    for row in r:
                        name = row.get('company','').strip()
                        phone = row.get('phone','').strip()
                        if not name or not phone: continue
                        city = row.get('city','')
                        country = row.get('country','')
                        cat = row.get('category','')
                        addr = row.get('address','')
                        
                        vf.write("BEGIN:VCARD\n")
                        vf.write("VERSION:3.0\n")
                        vf.write(f"N:{name};;;\n")
                        vf.write(f"FN:{name}\n")
                        if phone: vf.write(f"TEL;TYPE=WORK,VOICE:{phone}\n")
                        if cat: vf.write(f"ORG:{cat}\n")
                        if addr: vf.write(f"ADR;TYPE=WORK:;;{addr};{city};;{country}\n")
                        if row.get('email',''): vf.write(f"EMAIL;TYPE=WORK:{row['email']}\n")
                        vf.write("END:VCARD\n")
                        count += 1
            except: pass
    
    print(f"✅ vCard: {OUT_VCF}")
    print(f"   带电话的联系人: {count:,}")
    print(f"\n💡 导入方法:")
    print(f"   • Windows: 双击 .vcf → 人脉应用")
    print(f"   • Outlook: 文件 → 打开和导出 → 导入/导出")
    print(f"   • iPhone: 邮件发送 .vcf → 点击导入")
    print(f"   • Android: 联系人 → 设置 → 导入/导出 → .vcf")

if __name__ == '__main__':
    t0 = time.time()
    merge()
    export_contacts()
    print(f"\n⏱️ 耗时: {time.time()-t0:.1f}s")
