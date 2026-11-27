"""
WhatsApp 验证器 v2 — 用 requests 代替 Playwright！
零 RAM 占用，和爬虫同步运行！
"""
import os, csv, re, json, time, random, sys
import requests
from urllib.parse import quote

BASE = r"."
VALIDATED = os.path.join(BASE, "_whatsapp_validated.csv")
PROGRESS = os.path.join(BASE, "_wa_progress.json")

# 国家代码
COUNTRY_CODE = {
    'United_States': '1', 'Canada': '1', 'United_Kingdom': '44',
    'Australia': '61', 'New_Zealand': '64', 'Singapore': '65', 'Malaysia': '60',
    'Indonesia': '62', 'Philippines': '63', 'Thailand': '66', 'Vietnam': '84',
    'India': '91', 'Pakistan': '92', 'Bangladesh': '880', 'UAE': '971',
    'Saudi_Arabia': '966', 'Germany': '49', 'France': '33', 'Italy': '39',
    'Spain': '34', 'Netherlands': '31', 'Switzerland': '41', 'Poland': '48',
    'Brazil': '55', 'Argentina': '54', 'Mexico': '52', 'South_Africa': '27',
    'Nigeria': '234', 'Kenya': '254', 'Egypt': '20', 'Japan': '81',
    'China': '86', 'Hong_Kong': '852', 'Russia': '7', 'Ukraine': '380',
    'Morocco': '212', 'Turkey': '90', 'Israel': '972', 'Iran': '98',
}

UA_LIST = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
]

def to_e164(raw_phone, country):
    if not raw_phone: return ''
    digits = re.sub(r'[^\d+]', '', raw_phone).replace('+', '')
    if len(digits) < 7: return ''
    code = COUNTRY_CODE.get(country, '')
    if code and not digits.startswith(code):
        digits = code + digits.lstrip('0')
    return digits if 7 <= len(digits) <= 15 else ''

def check_wa(e164, session=None):
    """用 requests 检测 WhatsApp 号码"""
    if not e164:
        return False, 'bad_format'
    
    url = f"https://wa.me/{e164}"
    headers = {
        'User-Agent': random.choice(UA_LIST),
        'Accept': 'text/html,application/xhtml+xml',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate',
    }
    
    try:
        s = session or requests
        resp = s.get(url, headers=headers, timeout=8, allow_redirects=True)
        content = resp.text.lower()
        
        # 关键信号
        invalid_markers = [
            'not on whatsapp', "doesn't have whatsapp", 'does not have whatsapp',
            'no whatsapp account', 'phone number is not registered',
        ]
        valid_markers = [
            'continue to chat', 'messaging', 'on whatsapp',
        ]
        
        has_invalid = any(m in content for m in invalid_markers)
        has_valid = any(m in content for m in valid_markers)
        
        if has_invalid:
            return False, 'not_on_whatsapp'
        if has_valid:
            return True, 'has_whatsapp'
        if resp.status_code == 200:
            # 页面返回了但不确定 — 保守标记 unknown
            return None, 'unknown'
        return None, f'http_{resp.status_code}'
        
    except requests.exceptions.Timeout:
        return None, 'timeout'
    except requests.exceptions.ConnectionError:
        return None, 'conn_error'
    except Exception as ex:
        return None, f'error:{type(ex).__name__}'

def load_progress():
    if os.path.exists(PROGRESS):
        try:
            with open(PROGRESS, 'r', encoding='utf-8') as f:
                return set(json.load(f))
        except:
            return set()
    return set()

def save_progress(done_set):
    try:
        with open(PROGRESS, 'w', encoding='utf-8') as f:
            json.dump(list(done_set), f)
    except:
        pass

def main():
    print("📱 WhatsApp 验证器 v2 (requests 版, 零 RAM)")
    print("=" * 50)
    
    # 收集所有唯一号码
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
    
    # 初始化结果文件
    if not os.path.exists(VALIDATED):
        with open(VALIDATED, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.writer(f)
            w.writerow(['country','city','company','phone','e164','valid','status','whatsapp_link'])
    
    # 跑！
    TOTAL = len(pending)
    VALID = 0; INVALID = 0; UNKNOWN = 0
    start = time.time()
    
    # 用 Session 保持连接
    session = requests.Session()
    
    for i, t in enumerate(pending):
        e164 = to_e164(t['phone'], t['country'])
        if not e164:
            done.add(t['phone'])
            continue
        
        valid, status = check_wa(e164, session)
        wa_link = f"https://wa.me/{e164}" if valid else ''
        
        # 追加写入
        with open(VALIDATED, 'a', encoding='utf-8-sig', newline='') as f:
            w = csv.writer(f)
            w.writerow([t['country'], t['city'], t['company'], t['phone'], e164, valid, status, wa_link])
        
        done.add(t['phone'])
        
        if valid is True: VALID += 1
        elif valid is False: INVALID += 1
        else: UNKNOWN += 1
        
        # 每 500 个存进度 + 打印
        if (i + 1) % 500 == 0:
            save_progress(done)
            elapsed = time.time() - start
            rate = (i+1) / elapsed
            eta = (TOTAL - i - 1) / rate / 60
            pct = (i + 1) * 100 // TOTAL
            print(f"  [{i+1}/{TOTAL}] {pct}% | ✅{VALID} ❌{INVALID} ⚪{UNKNOWN} | {rate:.1f}/s | eta {eta:.0f}min")
            sys.stdout.flush()
        
        # 限速
        time.sleep(random.uniform(0.3, 0.8))
    
    save_progress(done)
    
    print(f"\n✅ WhatsApp 验证完成！")
    print(f"   总验证: {TOTAL:,}")
    print(f"   ✅ 有 WhatsApp: {VALID:,} ({VALID*100//max(TOTAL,1)}%)")
    print(f"   ❌ 没有 WhatsApp: {INVALID:,} ({INVALID*100//max(TOTAL,1)}%)")
    print(f"   ⚪ 不确定: {UNKNOWN:,} ({UNKNOWN*100//max(TOTAL,1)}%)")
    
    # 生成有效号码列表
    VALID_ONLY = os.path.join(BASE, "_whatsapp_valid_only.csv")
    with open(VALID_ONLY, 'w', encoding='utf-8-sig', newline='') as out:
        w = csv.writer(out)
        w.writerow(['国家','城市','公司','电话','E.164','WhatsApp链接'])
        with open(VALIDATED, 'r', encoding='utf-8-sig', errors='replace') as f:
            r = csv.DictReader(f)
            for row in r:
                if row.get('valid') == 'True':
                    w.writerow([row['country'], row['city'], row['company'], row['phone'], row['e164'], row['whatsapp_link']])
    
    print(f"\n📄 全部结果: {VALIDATED}")
    print(f"✅ 有效号码: {VALID_ONLY}")

if __name__ == '__main__':
    main()
