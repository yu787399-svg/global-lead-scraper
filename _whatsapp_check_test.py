"""
WhatsApp 号码有效性验证 — 用 Playwright 打开 wa.me 链接检测
有头像有名字 = 有效
没有 = 无效/没注册 WhatsApp

策略：批量检测，每 50 个并发，超时 5s，结果存 CSV
"""
import os, csv, asyncio, json, re
from urllib.parse import quote
from playwright.async_api import async_playwright

BASE = r"."
RESULTS = os.path.join(BASE, "_whatsapp_validated.csv")

# 国家代码
COUNTRY_CODE = {
    'United_States': '1', 'Canada': '1', 'United_Kingdom': '44',
    'Australia': '61', 'New_Zealand': '64',
    'Singapore': '65', 'Malaysia': '60', 'Indonesia': '62', 'Philippines': '63',
    'Thailand': '66', 'Vietnam': '84', 'India': '91', 'Pakistan': '92',
    'Bangladesh': '880', 'UAE': '971', 'Saudi_Arabia': '966',
    'Germany': '49', 'France': '33', 'Italy': '39', 'Spain': '34',
    'Netherlands': '31', 'Switzerland': '41', 'Poland': '48',
    'Brazil': '55', 'Argentina': '54', 'Mexico': '52', 'South_Africa': '27',
    'Nigeria': '234', 'Kenya': '254', 'Egypt': '20', 'Japan': '81',
    'South_Korea': '82', 'China': '86', 'Hong_Kong': '852',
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
    """检测一个号码是否有 WhatsApp"""
    e164 = to_e164(phone, country)
    if not e164:
        return {'e164': '', 'valid': False, 'status': 'bad_format'}
    
    url = f"https://wa.me/{e164}"
    try:
        page = await context.new_page()
        await page.goto(url, wait_until='domcontentloaded', timeout=8000)
        
        # 等一下让页面加载
        await asyncio.sleep(1.5)
        
        content = await page.content()
        title = await page.title()
        
        # 判断逻辑：
        # 1. 页面里有 "on WhatsApp" 或 "WhatsApp" 且有头像 div → 有效
        # 2. 页面里有 "not on WhatsApp" / "doesn't have WhatsApp" → 无效
        # 3. 需要登录 → 可能有效也可能无效（跳过）
        
        is_valid = False
        status = 'unknown'
        
        # 检查无效信号
        invalid_markers = [
            'not on WhatsApp', "doesn't have WhatsApp", 'does not have WhatsApp',
            'no WhatsApp', 'invalid phone', 'phone number is not',
            '此号码未', '不在 WhatsApp', '没有使用 WhatsApp',
        ]
        
        # 检查有效信号
        valid_markers = [
            'Continue to Chat', 'Messaging', 'chat with',
            '头像', 'profile', 'photo',
            'on WhatsApp',
        ]
        
        content_lower = content.lower()
        has_invalid = any(m.lower() in content_lower for m in invalid_markers)
        has_valid = any(m.lower() in content_lower for m in valid_markers)
        
        if has_invalid:
            is_valid = False
            status = 'not_on_whatsapp'
        elif has_valid:
            is_valid = True
            status = 'has_whatsapp'
        elif 'login' in content_lower or 'scan' in content_lower:
            status = 'need_login'  # 不确定
            is_valid = None
        else:
            status = 'unknown'
        
        await page.close()
        return {'e164': e164, 'valid': is_valid, 'status': status}
        
    except Exception as ex:
        return {'e164': e164, 'valid': False, 'status': f'error: {type(ex).__name__}'}

async def main():
    # 收集所有带电话的号码
    tasks = []
    seen = set()
    base_count = 0
    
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
                base_count += 1
                e164 = to_e164(phone, d)
                if e164 and e164 not in seen:
                    seen.add(e164)
                    tasks.append({
                        'country': d,
                        'city': row.get('city',''),
                        'company': row.get('company',''),
                        'phone': phone,
                        'e164': e164,
                    })
    
    print(f"📱 待检测号码（去重后）: {len(tasks):,}")
    print(f"   原始有电话行数: {base_count:,}")
    print(f"   去重后唯一号码: {len(tasks):,}")
    
    # 去重后的号码太多，先检测前 5000 个给用户看效果
    # 之后用户决定要不要全量跑
    TEST_LIMIT = 200
    if len(tasks) > TEST_LIMIT:
        print(f"\n⚠️  先检测前 {TEST_LIMIT} 个号码（避免等太久）")
        print(f"   要全量检测 {len(tasks):,} 个大约需要 {len(tasks)*3//60} 分钟")
        tasks = tasks[:TEST_LIMIT]
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox'])
        
        # 每 50 个并发
        CONC = 50
        results = []
        done = 0
        
        for i in range(0, len(tasks), CONC):
            batch = tasks[i:i+CONC]
            contexts = [await browser.new_context() for _ in batch]
            
            coros = [check_one(ctx, t['phone'], t['country']) for ctx, t in zip(contexts, batch)]
            batch_results = await asyncio.gather(*coros)
            
            for ctx in contexts:
                await ctx.close()
            
            for t, res in zip(batch, batch_results):
                row = {**t, **res}
                results.append(row)
            
            done += len(batch)
            valid = sum(1 for r in results if r['valid'] is True)
            invalid = sum(1 for r in results if r['valid'] is False)
            print(f"  [{done}/{len(tasks)}] ✅{valid} ❌{invalid} ⏱️...")
        
        await browser.close()
    
    # 保存结果
    with open(RESULTS, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['country','city','company','phone','e164','valid','status'])
        w.writeheader()
        w.writerows(results)
    
    valid = sum(1 for r in results if r['valid'] is True)
    invalid = sum(1 for r in results if r['valid'] is False)
    unknown = sum(1 for r in results if r['valid'] is None)
    error = sum(1 for r in results if 'error' in r.get('status',''))
    
    print(f"\n📊 WhatsApp 验证结果")
    print(f"  检测数: {len(results):,}")
    print(f"  ✅ 有 WhatsApp: {valid:,} ({valid*100//max(len(results),1)}%)")
    print(f"  ❌ 没有 WhatsApp: {invalid:,} ({invalid*100//max(len(results),1)}%)")
    print(f"  ⚪ 不确定: {unknown:,}")
    print(f"  ❗ 错误: {error:,}")
    print(f"\n📄 结果文件: {RESULTS}")
    
    # 生成带 WhatsApp 链接的有效号码 CSV
    VALID_FILE = os.path.join(BASE, "_whatsapp_valid_only.csv")
    with open(VALID_FILE, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['国家','城市','公司','电话','E.164','WhatsApp链接'])
        for r in results:
            if r['valid'] is True:
                url = f"https://wa.me/{r['e164']}?text={quote('你好，我从 Google Maps 找到贵公司')}"
                w.writerow([r['country'], r['city'], r['company'], r['phone'], r['e164'], url])
    print(f"✅ 有效号码 WhatsApp 列表: {VALID_FILE}")

asyncio.run(main())
