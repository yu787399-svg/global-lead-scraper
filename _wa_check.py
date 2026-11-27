# -*- coding: utf-8 -*-
"""
WhatsApp 号码验证器 v3 —— WhatsApp Web 真实登录会话版（唯一准确的免费方案）
============================================================================
⚠️ 旧版用 requests 抓 wa.me 页面是【错的】：wa.me 对任意号码都返回同一个落地页，
   根本不反映号码是否注册 WhatsApp（旧结果 60%+ 是 http_429/误判，已自动归档）。

原理：
   打开 https://web.whatsapp.com/send?phone=<E.164>
   - 弹出 "Phone number shared via url is invalid." 对话框 → 没有 WhatsApp
   - 直接打开聊天窗（底部消息输入框出现）              → 有 WhatsApp
   - 出现二维码                                        → 需要扫码登录

首次运行：浏览器会打开 WhatsApp Web，用手机 WhatsApp → 已链接设备 → 扫码（只需一次，
         登录态保存在 _wa_profile/，以后全自动）。

结果：
   _whatsapp_validated.csv      全量（has_whatsapp / no_whatsapp / unknown）
   _whatsapp_valid_only.csv     只有 WhatsApp 的号码
每验证一条立刻写盘，Ctrl+C 可随时暂停，下次自动续跑。

启动：
   python _wa_check.py                # 有界面（第一次扫码必须有界面）
   python _wa_check.py --login-only   # 只扫码登录后退出（可在服务器上先登录）
   python _wa_check.py --headless     # 已登录过，后台无头跑
   python _wa_check.py --concurrency 3 --limit 200
"""
import os, csv, re, json, time, random, argparse, sys, asyncio
from datetime import datetime

BASE = r"."
OUT_ALL = os.path.join(BASE, "_whatsapp_validated.csv")
OUT_VALID = os.path.join(BASE, "_whatsapp_valid_only.csv")
PROGRESS = os.path.join(BASE, "_wa_check_progress.json")
PROFILE_DIR = os.path.join(BASE, "_wa_profile")

FIELDS = ['country', 'city', 'company', 'phone', 'e164', 'valid', 'status', 'whatsapp_link', 'checked_at']

# ==================== 国家电话代码（E.164） ====================
COUNTRY_CODE = {
    'Algeria':'213','Angola':'244','Austria':'43','Bahrain':'973','Belarus':'375',
    'Belgium':'32','Bolivia':'591','Brazil':'55','Bulgaria':'359','Cambodia':'855',
    'Cameroon':'237','Canada':'1','Chile':'56','Colombia':'57','Croatia':'385',
    'Czech':'420','Czech_Republic':'420','Denmark':'45','Ecuador':'593','Egypt':'20',
    'Ethiopia':'251','Fiji':'679','Finland':'358','France':'33','Germany':'49',
    'Ghana':'233','Greece':'30','Hungary':'36','India':'91','Iran':'98','Iraq':'964',
    'Ireland':'353','Israel':'972','Italy':'39','Japan':'81','Jordan':'962',
    'Kenya':'254','Kuwait':'965','Laos':'856','Lebanon':'961','Libya':'218',
    'Malaysia':'60','Mali':'223','Mexico':'52','Morocco':'212','Myanmar':'95',
    'Nepal':'977','Nigeria':'234','North_Korea':'850','Norway':'47','Oman':'968',
    'Pakistan':'92','Paraguay':'595','Peru':'51','Poland':'48','Portugal':'351',
    'Qatar':'974','Romania':'40','Russia':'7','Senegal':'221','Serbia':'381',
    'Slovakia':'421','Slovenia':'386','South_Africa':'27','Spain':'34','Sudan':'249',
    'Sweden':'46','Taiwan':'886','Tanzania':'255','Thailand':'66','Tunisia':'216',
    'Turkey':'90','UAE':'971','Uganda':'256','Ukraine':'380','Uruguay':'598',
    'Vietnam':'84','Yemen':'967','Zimbabwe':'263',
    'United_States':'1','United_Kingdom':'44','UK':'44','Australia':'61',
    'New_Zealand':'64','Singapore':'65','Indonesia':'62','Philippines':'63',
    'Bangladesh':'880','Saudi_Arabia':'966','Netherlands':'31','Switzerland':'41',
    'South_Korea':'82','Korea':'82','Hong_Kong':'852','China':'86','Kazakhstan':'7',
    'Andorra':'376','Aruba':'297','Bhutan':'975','Botswana':'267','Brunei':'673',
    'DR_Congo':'243','Greenland':'299','Guatemala':'502','Lithuania':'370',
    'Malawi':'265','Moldova':'373','Namibia':'264','Panama':'507','Rwanda':'250',
    'Somalia':'252','Trinidad':'1868',
}

def to_e164(raw_phone, country):
    if not raw_phone:
        return ''
    s = re.sub(r'[^\d+]', '', str(raw_phone))
    if s.startswith('+'):
        d = s[1:]
        return d if d.isdigit() and 8 <= len(d) <= 15 else ''
    d = re.sub(r'\D', '', s)
    if len(d) < 7:
        return ''
    code = COUNTRY_CODE.get(country, '')
    if code:
        if d.startswith(code) and 8 <= len(d) <= 15:
            return d
        cand = code + d.lstrip('0')
        if 8 <= len(cand) <= 15:
            return cand
    return d if 8 <= len(d) <= 15 else ''

# ==================== 页面信号 ====================
QR_SIGNALS = [
    '[data-testid="qrcode"]',
    'canvas[aria-label*="QR" i]',
]
QR_TEXT = re.compile(r'link (this|a) device|open whatsapp on your phone|scan qr|tap settings|link.*device|扫码|鏈接裝置|链接设备', re.I)
LOGGED_IN_SIGNALS = ['[data-testid="chat-list"]', '[data-testid="chat-list-text"]']
# 无效号码对话框（多语言）
INVALID_RE = re.compile(
    r"invalid|ungültig|ung.ltig|inválid|invalide|n.o ..*v.lid|недействит|geçersiz|غير صالح|無効|无效|ไม่ถูกต้อง|không h.p l.|tidak valid|no es v.lido|n.o . v.lido",
    re.I)
# “开始聊天”过渡按钮（号码不在通讯录时）
START_BTN_RE = re.compile(r'^\s*(start chat|open chat|iniciar conversa?|iniciar chat|commencer|chat starten|начать чат|开始聊天|開啟對話|开始对话|sohbet et|mesaj g.nder)\s*$', re.I)

def archive_old_results():
    """旧版 requests 结果不可信，自动归档，避免污染新数据"""
    for path, tag in [(OUT_ALL, 'v1_UNRELIABLE'), (OUT_VALID, 'v1_UNRELIABLE')]:
        if not os.path.exists(path):
            continue
        try:
            with open(path, 'r', encoding='utf-8-sig', errors='replace') as f:
                head = f.readline()
            if 'e164' in head:
                continue  # 已经是新版格式
            base, ext = os.path.splitext(path)
            archived = f"{base}_{tag}{ext}"
            i = 1
            while os.path.exists(archived):
                archived = f"{base}_{tag}{i}{ext}"; i += 1
            os.rename(path, archived)
            print(f"📦 旧结果不可信，已归档: {os.path.basename(archived)}")
        except Exception as e:
            print(f'⚠️ 归档旧文件失败 {path}: {e}')

def load_done():
    """返回 {e164: status}，只认 has_whatsapp / no_whatsapp 为已完成"""
    done = {}
    if os.path.exists(OUT_ALL):
        try:
            with open(OUT_ALL, 'r', encoding='utf-8-sig', errors='replace') as f:
                for row in csv.DictReader(f):
                    e = (row.get('e164') or '').strip()
                    st = (row.get('status') or '').strip()
                    if e and st in ('has_whatsapp', 'no_whatsapp'):
                        done[e] = st
        except Exception:
            pass
    return done

def save_progress(done_set):
    try:
        with open(PROGRESS, 'w', encoding='utf-8') as f:
            json.dump(sorted(done_set), f)
    except Exception:
        pass

def load_progress():
    try:
        with open(PROGRESS, 'r', encoding='utf-8') as f:
            return set(json.load(f))
    except Exception:
        return set()

def collect_numbers():
    """从所有国家 CSV 收集唯一号码（E.164 去重）"""
    tasks = {}
    for d in sorted(os.listdir(BASE)):
        dp = os.path.join(BASE, d)
        if not os.path.isdir(dp) or d.startswith('_'):
            continue
        csvp = os.path.join(dp, d + '_energy.csv')
        if not os.path.exists(csvp):
            continue
        try:
            with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
                for row in csv.DictReader(f):
                    phone = (row.get('phone') or '').strip()
                    if not phone:
                        continue
                    e164 = to_e164(phone, d)
                    if not e164 or e164 in tasks:
                        continue
                    tasks[e164] = {
                        'country': row.get('country', d) or d,
                        'city': row.get('city', ''),
                        'company': (row.get('company') or '')[:80],
                        'phone': phone,
                        'e164': e164,
                    }
        except Exception:
            pass
    return list(tasks.values())

# ==================== WhatsApp Web 检测 ====================
async def is_logged_in(page):
    try:
        for sel in LOGGED_IN_SIGNALS:
            if await page.locator(sel).count() > 0:
                return True
        # 二维码出现 = 未登录
        for sel in QR_SIGNALS:
            if await page.locator(sel).count() > 0:
                return False
        body = (await page.locator('body').inner_text(timeout=3000))[:3000]
        if QR_TEXT.search(body):
            return False
        # 既没二维码也没聊天列表：加载中
        return None
    except Exception:
        return None

async def wait_for_login(context, timeout_s=300):
    """打开首页等扫码，返回是否已登录"""
    page = await context.new_page()
    try:
        await page.goto('https://web.whatsapp.com/', wait_until='domcontentloaded', timeout=60000)
    except Exception as e:
        print(f'⚠️ 打开 WhatsApp Web 失败: {e}')
        return False
    print('=' * 56)
    print('📱 请用手机扫码登录 WhatsApp Web（只需一次）：')
    print('   手机 WhatsApp → 设置 → 已链接设备 → 链接设备 → 扫码')
    print('=' * 56)
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        status = await is_logged_in(page)
        if status is True:
            print('✅ 已登录 WhatsApp Web！登录态已保存。')
            return True
        remain = int(timeout_s - (time.time() - t0))
        print(f'   ⏳ 等待扫码... 剩余 {remain // 60} 分 {remain % 60} 秒', flush=True)
        await asyncio.sleep(10)
    print('❌ 等待扫码超时。')
    return False

async def check_number(page, e164, timeout_s=40):
    """返回 (status: has_whatsapp|no_whatsapp|unknown|need_login|retry|error)"""
    url = f'https://web.whatsapp.com/send?phone={e164}'
    try:
        await page.goto(url, wait_until='domcontentloaded', timeout=45000)
    except Exception as e:
        return f'error:{type(e).__name__}'
    t0 = time.time()
    clicked_start = False
    while time.time() - t0 < timeout_s:
        # 1) 需要登录
        for sel in QR_SIGNALS:
            try:
                if await page.locator(sel).count() > 0:
                    return 'need_login'
            except Exception:
                pass
        # 2) 无效号码对话框
        try:
            dialog = page.locator('div[role="dialog"]:visible')
            dc = await dialog.count()
            if dc > 0:
                dtxt = (await dialog.first.inner_text(timeout=2000))[:1500]
                if INVALID_RE.search(dtxt):
                    # 点掉 OK
                    try:
                        btn = dialog.first.locator('button:has-text("OK"), button:has-text("Ok"), button:has-text("确定"), button:has-text("好")')
                        if await btn.count() > 0:
                            await btn.first.click(timeout=2000)
                    except Exception:
                        pass
                    return 'no_whatsapp'
        except Exception:
            pass
        # 3) 聊天输入框出现 = 有 WhatsApp
        try:
            composer = page.locator('footer div[contenteditable="true"], [data-testid="conversation-compose-box-input"], div[contenteditable="true"][data-tab="10"]')
            if await composer.count() > 0 and await composer.first.is_visible():
                return 'has_whatsapp'
        except Exception:
            pass
        # 4) “开始聊天”过渡按钮
        if not clicked_start:
            try:
                btns = page.locator('button:visible, div[role="button"]:visible')
                n = await btns.count()
                for i in range(min(n, 20)):
                    try:
                        txt = (await btns.nth(i).inner_text(timeout=500)).strip()
                    except Exception:
                        continue
                    if txt and START_BTN_RE.match(txt):
                        try:
                            await btns.nth(i).click(timeout=2000)
                            clicked_start = True
                            await asyncio.sleep(2)
                            break
                        except Exception:
                            pass
            except Exception:
                pass
        # 5) 页面整体 QR 文本兜底
        try:
            body = (await page.locator('body').inner_text(timeout=1000))[:2000]
            if QR_TEXT.search(body) and 'invalid' not in body.lower():
                return 'need_login'
        except Exception:
            pass
        await asyncio.sleep(1.5)
    return 'unknown'

async def run(args):
    from playwright.async_api import async_playwright

    archive_old_results()
    numbers = collect_numbers()
    done = load_done()
    prog = load_progress()
    done.update({e: 'done' for e in prog})
    pending = [t for t in numbers if t['e164'] not in done]
    if args.limit:
        pending = pending[:args.limit]

    print(f'=== WhatsApp 真实注册验证 (v3 WhatsApp Web) ===')
    print(f'唯一号码总数: {len(numbers):,} | 已确认: {len(done):,} | 待验证: {len(pending):,}')
    if not pending and not args.login_only:
        print('✅ 全部验证完毕！')
        return

    os.makedirs(PROFILE_DIR, exist_ok=True)
    launch_args = ['--no-sandbox', '--disable-dev-shm-usage', '--disable-blink-features=AutomationControlled']

    stats = {'has_whatsapp': 0, 'no_whatsapp': 0, 'unknown': 0, 'retry': 0, 'error': 0}
    write_lock = asyncio.Lock()
    progress_e164 = set(prog)

    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            PROFILE_DIR,
            headless=args.headless,
            args=launch_args,
            viewport={'width': 1280, 'height': 900},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
            locale='en-US',
        )
        # 拦截媒体，提速
        await context.route('**/*.{png,jpg,jpeg,gif,webp,mp4,webm,mp3,woff,woff2}', lambda r: r.abort())

        # 登录检查
        home = context.pages[0] if context.pages else await context.new_page()
        try:
            await home.goto('https://web.whatsapp.com/', wait_until='domcontentloaded', timeout=60000)
            await asyncio.sleep(4)
            status = await is_logged_in(home)
        except Exception:
            status = None
        if status is not True:
            ok = await wait_for_login(context)
            if not ok:
                print('❌ 未能登录。请保持有界面运行：python _wa_check.py （扫码后自动开始）')
                await context.close()
                return
        try:
            await home.goto('about:blank')
        except Exception:
            pass

        if args.login_only:
            print('✅ 登录完成（--login-only），登录态已保存，之后可 --headless 后台跑。')
            await context.close()
            return

        # 输出文件
        new_file = not os.path.exists(OUT_ALL) or os.path.getsize(OUT_ALL) < 50
        out_f = open(OUT_ALL, 'a', encoding='utf-8-sig', newline='')
        writer = csv.DictWriter(out_f, fieldnames=FIELDS, extrasaction='ignore')
        if new_file:
            writer.writeheader(); out_f.flush()

        queue = asyncio.Queue()
        for t in pending:
            queue.put_nowait(t)

        async def write_row(task, status):
            row = {
                'country': task['country'], 'city': task['city'], 'company': task['company'],
                'phone': task['phone'], 'e164': task['e164'],
                'valid': status == 'has_whatsapp', 'status': status,
                'whatsapp_link': f"https://wa.me/{task['e164']}" if status == 'has_whatsapp' else '',
                'checked_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            }
            async with write_lock:
                writer.writerow(row)
                out_f.flush()
                try:
                    os.fsync(out_f.fileno())
                except Exception:
                    pass
                if status in ('has_whatsapp', 'no_whatsapp'):
                    progress_e164.add(task['e164'])

        stop_flag = False

        async def worker(wid):
            nonlocal stop_flag
            page = await context.new_page()
            checked = 0
            while not stop_flag:
                try:
                    task = queue.get_nowait()
                except asyncio.QueueEmpty:
                    break
                e164 = task['e164']
                try:
                    status = await check_number(page, e164)
                except Exception as ex:
                    status = f'error:{type(ex).__name__}'
                if status == 'need_login':
                    # 登录态失效：放回任务，等所有人暂停后重新登录
                    await queue.put(task)
                    print(f'\n⚠️ Worker-{wid} 检测到未登录（掉线），暂停并等待重新扫码...')
                    await asyncio.sleep(5)
                    ok = await wait_for_login(context)
                    if not ok:
                        stop_flag = True
                    continue
                if status.startswith('error') or status == 'retry':
                    stats['retry' if status == 'retry' else 'error'] += 1
                    # 错误的号码放回队列末尾重试一次（最多 1 次）
                    if task.get('_retried'):
                        await write_row(task, status)
                    else:
                        task['_retried'] = True
                        await queue.put(task)
                        await asyncio.sleep(3)
                else:
                    stats[status] = stats.get(status, 0) + 1
                    await write_row(task, status)
                checked += 1
                total_done = sum(stats.values())
                if total_done % 20 == 0:
                    save_progress(progress_e164)
                    print(f'  [{total_done:,}/{len(pending):,}] ✅{stats["has_whatsapp"]} ❌{stats["no_whatsapp"]} ⚪{stats["unknown"]} | worker-{wid} checked {checked}')
                # 礼貌限速，避免封号
                await asyncio.sleep(random.uniform(1.5, 3.5))
                if checked % 60 == 0:
                    await asyncio.sleep(random.uniform(15, 30))
            try:
                await page.close()
            except Exception:
                pass

        workers = [asyncio.create_task(worker(i + 1)) for i in range(args.concurrency)]
        try:
            await asyncio.gather(*workers)
        except KeyboardInterrupt:
            print('\n⏸️ 收到 Ctrl+C，正在保存进度...')
            stop_flag = True
        finally:
            save_progress(progress_e164)
            out_f.close()
            await context.close()

    # 生成有效号码表
    try:
        with open(OUT_VALID, 'w', encoding='utf-8-sig', newline='') as out:
            w = csv.DictWriter(out, fieldnames=FIELDS, extrasaction='ignore')
            w.writeheader()
            with open(OUT_ALL, 'r', encoding='utf-8-sig', errors='replace') as f:
                for row in csv.DictReader(f):
                    if row.get('status') == 'has_whatsapp':
                        w.writerow(row)
    except Exception as e:
        print(f'⚠️ 写有效号码表失败: {e}')

    print(f"\n{'='*50}")
    print(f'✅ 本轮验证结束')
    print(f'  ✅ 有 WhatsApp: {stats["has_whatsapp"]:,}')
    print(f'  ❌ 无 WhatsApp: {stats["no_whatsapp"]:,}')
    print(f'  ⚪ 不确定:      {stats["unknown"]:,}')
    print(f'  结果: {OUT_ALL}')
    print(f'  有效: {OUT_VALID}')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--concurrency', type=int, default=3)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--headless', action='store_true')
    ap.add_argument('--login-only', action='store_true')
    args = ap.parse_args()
    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        print('\n⏸️ 已暂停，进度已保存，重新运行自动续跑。')

if __name__ == '__main__':
    main()
