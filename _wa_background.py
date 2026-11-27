"""
WhatsApp 后台验证器 — 和爬虫同步运行
- 分块验证，每 100 个存一次
- 断点续传（已验证的不再重测）
- 结果存 _whatsapp_validated.csv + 同步到各国家 CSV
"""
import os, csv, asyncio, re, json, sys
from urllib.parse import quote
from playwright.async_api import async_playwright

BASE = r"."
VALIDATED = os.path.join(BASE, "_whatsapp_validated.csv")
PROGRESS = os.path.join(BASE, "_wa_progress.json")

# 国家代码
COUNTRY_CODE = {
    'United_States': '1', 'Canada': '1', 'United_Kingdom': '44',
    'Australia': '61', 'New_Zealand': '64',
    'Singapore': '65', 'Malaysia': '60', 'Indonesia': '62', 'Philippines': '63',
    'Thailand': '66', 'Vietnam': '84', 'India': '91', 'Pakistan': '92',
    'Bangladesh': '880', 'UAE': '971', 'Saudi_Arabia': '966', 'Qatar': '974',
    'Germany': '49', 'France': '33', 'Italy': '39', 'Spain': '34',
    'Portugal': '351', 'Netherlands': '31', 'Belgium': '32', 'Switzerland': '41',
    'Austria': '43', 'Sweden': '46', 'Norway': '47', 'Denmark': '45', 'Finland': '358',
    'Poland': '48', 'Czech_Republic': '420', 'Hungary': '36', 'Greece': '30',
    'Russia': '7', 'Ukraine': '380', 'Belarus': '375',
    'Brazil': '55', 'Argentina': '54', 'Mexico': '52', 'Chile': '56', 'Colombia': '57',
    'Peru': '51', 'South_Africa': '27', 'Nigeria': '234', 'Kenya': '254', 'Egypt': '20',
    'Morocco': '212', 'Japan': '81', 'South_Korea': '82', 'China': '86', 'Hong_Kong': '852',
    'Iran': '98', 'Turkey': '90', 'Israel': '972', 'Kazakhstan': '7',
    'Serbia': '381', 'Croatia': '385', 'Romania': '40', 'Bulgaria': '359',
}

def to_e164(raw_phone, country):
    if not raw_phone: return ''
    digits = re.sub(r'[^\d+]', '', raw_phone).replace('+', '')
    if len(digits) < 7: return ''
    code = COUNTRY_CODE.get(country, '')
    if code and not digits.startswith(code):
        digits = code + digits.lstrip('0')
    return digits if 7 <= len(digits) <= 15 else ''

async def check_one(context, phone, country):
    e164 = to_e164(phone, country)
    if not e164:
        return e164, False, 'bad_format'
    url = f"https://wa.me/{e164}"
    try:
        page = await context.new_page()
        await page.goto(url, wait_until='domcontentloaded', timeout=10000)
        await asyncio.sleep(2)
        content = await page.content()
        cl = content.lower()
        
        invalid = any(x in cl for x in ['not on whatsapp', "doesn't have whatsapp", 'does not have whatsapp', 'no whatsapp', 'not a valid whatsapp'])
        valid = any(x in cl for x in ['continue to chat', 'messaging', 'profile photo', 'on whatsapp'])
        
        await page.close()
        
        if invalid: return e164, False, 'not_on_whatsapp'
        if valid: return e164, True, 'has_whatsapp'
        if 'login' in cl or 'scan' in cl: return e164, None, 'need_login'
        return e164, None, 'unknown'
    except Exception as ex:
        return e164, None, f'error:{type(ex).__name__}'

async def run_batch(tasks, conc=20):
    """跑一批"""
    results = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu'])
        
        for i in range(0, len(tasks), conc):
            batch = tasks[i:i+conc]
            contexts = [await browser.new_context() for _ in batch]
            coros = [check_one(ctx, t['phone'], t['country']) for ctx, t in zip(contexts, batch)]
            batch_results = await asyncio.gather(*coros)
            for ctx in contexts:
                await ctx.close()
            for t, (e164, valid, status) in zip(batch, batch_results):
                results.append({**t, 'e164': e164, 'valid': valid, 'status': status})
        
        await browser.close()
    return results

def load_progress():
    if os.path.exists(PROGRESS):
        with open(PROGRESS, 'r', encoding='utf-8') as f:
            return set(json.load(f))
    return set()

def save_progress(done_set):
    with open(PROGRESS, 'w', encoding='utf-8') as f:
        json.dump(list(done_set), f)

def main():
    # 收集所有唯一号码
    print("📱 收集号码...")
    all_tasks = {}
    for d in sorted(os.listdir(BASE)):
        dp = os.path.join(BASE, d)
        if not os.path.isdir(dp) or d.startswith('_'): continue
        csvp = os.path.join(dp, d + '_energy.csv')
        if not os.path.exists(csvp): continue
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            r = csv.DictReader(f)
            for row in r:
                phone = row.get('phone', '').strip()
                if not phone: continue
                e164 = to_e164(phone, d)
                if e164 and e164 not in all_tasks:
                    all_tasks[e164] = {
                        'country': d, 'city': row.get('city',''),
                        'company': row.get('company',''), 'phone': phone,
                    }
    
    tasks = list(all_tasks.values())
    print(f"   唯一号码: {len(tasks):,}")
    
    # 断点续传
    done = load_progress()
    pending = [t for t in tasks if t['phone'] not in done]
    print(f"   已验证: {len(done):,} | 待验证: {len(pending):,}")
    
    if not pending:
        print("✅ 全部验证过了！")
        return
    
    # 批量跑，每 100 个存一次
    BATCH = 100
    TOTAL = len(pending)
    print(f"\n🚀 开始验证（每批 {BATCH} 个，20 并发）...\n")
    
    # 初始化结果文件
    if not os.path.exists(VALIDATED):
        with open(VALIDATED, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.writer(f)
            w.writerow(['country','city','company','phone','e164','valid','status','whatsapp_link'])
    
    total_valid = 0
    total_invalid = 0
    total_unknown = 0
    
    for i in range(0, TOTAL, BATCH):
        batch = pending[i:i+BATCH]
        results = asyncio.run(run_batch(batch, conc=20))
        
        # 追加写入
        with open(VALIDATED, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.writer(f)
            for r in results:
                wa_link = f"https://wa.me/{r['e164']}?text={quote('你好，我从 Google Maps 找到贵公司')}" if r['valid'] else ''
                w.writerow([r['country'], r['city'], r['company'], r['phone'], r['e164'], r['valid'], r['status'], wa_link])
                done.add(r['phone'])
        
        save_progress(done)
        
        total_valid += sum(1 for r in results if r['valid'] is True)
        total_invalid += sum(1 for r in results if r['valid'] is False)
        total_unknown += sum(1 for r in results if r['valid'] is None)
        
        pct = (i + BATCH) * 100 // TOTAL
        print(f"  [{i+BATCH}/{TOTAL}] {pct}% | ✅{total_valid} ❌{total_invalid} ⚪{total_unknown}")
        sys.stdout.flush()
    
    print(f"\n✅ WhatsApp 验证完成！")
    print(f"   总验证: {TOTAL:,}")
    print(f"   ✅ 有 WhatsApp: {total_valid:,} ({total_valid*100//max(TOTAL,1)}%)")
    print(f"   ❌ 没有 WhatsApp: {total_invalid:,} ({total_invalid*100//max(TOTAL,1)}%)")
    print(f"   ⚪ 不确定: {total_unknown:,} ({total_unknown*100//max(TOTAL,1)}%)")
    print(f"\n📄 结果: {VALIDATED}")
    
    # 生成有效号码列表
    VALID_ONLY = os.path.join(BASE, "_whatsapp_valid_only.csv")
    with open(VALID_ONLY, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['国家','城市','公司','电话','E.164','WhatsApp链接'])
        for r in results if results else []:
            pass  # 不重跑，直接从 VALIDATED 读
    # 重新读
    with open(VALID_ONLY, 'w', encoding='utf-8-sig', newline='') as out:
        w = csv.writer(out)
        w.writerow(['国家','城市','公司','电话','E.164','WhatsApp链接'])
        with open(VALIDATED, 'r', encoding='utf-8-sig', errors='replace') as f:
            r = csv.DictReader(f)
            for row in r:
                if row.get('valid') == 'True':
                    w.writerow([row['country'], row['city'], row['company'], row['phone'], row['e164'], row['whatsapp_link']])
    print(f"✅ 有效号码列表: {VALID_ONLY}")

if __name__ == '__main__':
    main()
