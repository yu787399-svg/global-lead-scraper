# -*- coding: utf-8 -*-
"""
详情页补全 (Detail Enrichment)
================================
从 Google Maps 详情页 + 商家官网 抓取:
  网站(website) / 邮箱(email) / 社交媒体(facebook/instagram/linkedin等)
  / 评分(rating) / 营业时间(hours)

输入: 去重总表 总表_精准客户_去重.csv (需含 place_url)
输出: _details_enriched.csv  (phone 为主键, 断点续跑)
用法:
  python _enrich_details.py --base <数据目录> --out <输出目录>
      [--concurrency 12] [--limit 0] [--process-id 0 --total-processes 1]
"""
import sys, os, gc, re, csv, time, json, ctypes, asyncio, random, argparse
from datetime import datetime

BASE = r"."
OUT = BASE
DONE_LOG = os.path.join(BASE, '_enriched_done.log')
ENRICH_CSV = os.path.join(BASE, '_details_enriched.csv')
MASTER_CSV_NAME = '全量_相关企业.csv'   # 全量行业清洗后 166k 精准客户
RETRIED_LOG_NAME = '_enriched_retried.log'     # 空结果已重试过一次的 place_url (不无限重抓)

ENRICH_FIELDS = ['phone', 'country', 'company', 'place_url', 'website',
                 'email', 'social_media', 'web_phone', 'rating', 'hours']

LAUNCH = ['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage',
          '--disable-extensions', '--disable-setuid-sandbox',
          '--blink-settings=imagesEnabled=false']

UAS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
]

# ============ Maps 详情页 JS 提取 ============
DETAIL_JS = r"""
() => {
  const out = { website:'', phone:'', rating:'', hours:'' };
  // 1) 网站按钮: data-item-id="authority" 或 aria-label 含 Website/网站
  const links = Array.from(document.querySelectorAll('a'));
  for (const a of links) {
    const did = a.getAttribute('data-item-id') || '';
    const al = (a.getAttribute('aria-label') || '').toLowerCase();
    const href = a.getAttribute('href') || '';
    if ((did === 'authority' || did.startsWith('authority') ||
         al.startsWith('website') || al.includes('website:') ||
         al.includes('网站') || al.includes('網站')) &&
        href.startsWith('http') && !href.includes('google.') &&
        !href.includes('g.page') && !href.includes('goo.gl')) {
      out.website = href.split('?')[0].split('#')[0];
      break;
    }
  }
  // 2) 电话: data-item-id="phone:tel:..." 或 a[href^=tel:]
  const pbtn = document.querySelector('button[data-item-id^="phone:tel:"]');
  if (pbtn) {
    const did = pbtn.getAttribute('data-item-id') || '';
    const m = did.match(/tel:([0-9+\s()-]+)/);
    if (m) out.phone = m[1];
  }
  if (!out.phone) {
    const tel = document.querySelector('a[href^="tel:"]');
    if (tel) out.phone = (tel.getAttribute('href') || '').replace('tel:', '');
  }
  // 3) 评分
  const rat = document.querySelector('div.F7nice span[aria-hidden="true"]');
  if (rat) out.rating = (rat.innerText || '').trim();
  if (!out.rating) {
    const rimg = document.querySelector('span[role="img"][aria-label*="star"], span[role="img"][aria-label*="星"]');
    if (rimg) {
      const mm = (rimg.getAttribute('aria-label') || '').match(/([0-9.]+)/);
      if (mm) out.rating = mm[1];
    }
  }
  // 4) 营业时间
  const hbtn = document.querySelector('button[aria-label*="Hours"], button[aria-label*="小时"], button[aria-label*="營業"]');
  if (hbtn) {
    const al = hbtn.getAttribute('aria-label') || '';
    const tab = document.querySelector('table, [aria-label*="Hours"] table');
    out.hours = (al || '').substring(0, 120);
  }
  return out;
}
"""

# ============ 邮箱/社交 提取 ============
EMAIL_BLACK = ('example.', 'sentry', '@2x', '.png', '.jpg', '.jpeg', '.svg', '.webp',
               'wixpress', '@godaddy', 'wordpress@', 'domain.com', 'email.com',
               'schema.org', 'w3.org', '@sentry', 'cloudflare', 'jquery', '@2.', '.gif')

def pick_email(text):
    found = re.findall(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}', text)
    good = []
    for e in found:
        el = e.lower()
        if any(b in el for b in EMAIL_BLACK):
            continue
        local, _, dom = el.partition('@')
        if len(local) < 2 or len(dom) < 4 or dom.endswith('.png'):
            continue
        good.append(el)
    if not good:
        return ''
    # 优先级: info/contact/sales/hello > 其余
    order = ('info@', 'contact@', 'sales@', 'hello@', 'admin@', 'office@', 'enquir')
    for pref in order:
        for e in good:
            if e.startswith(pref):
                return e
    return good[0]

SOC_RE = re.compile(
    r'https?://'
    r'(?:[\w-]+\.)*'
    r'(facebook\.com|fb\.com|fb\.watch|instagram\.com|linkedin\.com|'
    r'twitter\.com|x\.com|tiktok\.com|youtube\.com|youtu\.be|'
    r'wa\.me|whatsapp\.com|t\.me|telegram\.me|telegram\.org|zalo\.me|line\.me|'
    r'vk\.com|viber\.com|pinterest\.com|snapchat\.com|wechat\.com|weixin\.qq\.com)'
    r'[/?][^\s"\'<>\\)\]]*', re.I)

# 社媒域名归一化 (把抓回来的 URL 归到统一平台名)
def _norm_social_net(domain, url):
    d = domain.lower(); u = url.lower()
    if 'facebook' in d or d.startswith('fb.'): return 'facebook'
    if 'instagram' in d: return 'instagram'
    if 'linkedin' in d: return 'linkedin'
    if 'twitter' in d or d == 'x.com': return 'twitter'
    if 'tiktok' in d: return 'tiktok'
    if 'youtube' in d or 'youtu.be' in d: return 'youtube'
    if 'wa.me' in d or 'whatsapp.com' in d: return 'whatsapp'
    if 't.me' in d or 'telegram' in d: return 'telegram'
    if 'zalo' in d: return 'zalo'
    if 'line.me' in d: return 'line'
    if 'vk.com' in d: return 'vk'
    if 'viber' in d: return 'viber'
    if 'pinterest' in d: return 'pinterest'
    if 'snapchat' in d: return 'snapchat'
    if 'wechat' in d or 'weixin' in d: return 'wechat'
    return d

def pick_social(text, max_n=8):
    hits = {}
    for full in SOC_RE.finditer(text):
        u = full.group(0)
        domain = full.group(1)
        u = re.sub(r'[?&](?:fbclid|gclid|utm_[^=&]+|ref|_rdr|src)=[^&]*', '', u).rstrip('?&')
        if re.search(r'/sharer|/share|/share?|/login|/dialog|/intent|/plugins|/widget', u):
            continue
        net = _norm_social_net(domain, u)
        # 去掉个人主页之外的杂乱路径, 只保留主页 URL
        m = re.match(r'(https?://[^/]+/[^/?#]+)', u)
        clean = m.group(1) if m else u
        hits.setdefault(net, clean)
    # 按平台优先级排序
    order = ['whatsapp','facebook','instagram','telegram','linkedin','tiktok','youtube',
             'twitter','zalo','line','viber','vk','wechat','pinterest','snapchat']
    keys = sorted(hits.keys(), key=lambda k: order.index(k) if k in order else 99)
    return '|'.join(hits[k] for k in keys[:max_n])

# ============ 搜索引擎补社媒 (无官网/官网无社媒的公司) ============
# 搜索结果页里的平台导航杂页 (非公司主页, 必须排除)
SOCIAL_NAV_BLACK = (
    'facebook.com/tr', 'facebook.com/help', 'facebook.com/policy',
    'facebook.com/business', 'facebook.com/pages', 'facebook.com/public',
    'facebook.com/login', 'facebook.com/watch', 'facebook.com/peregrin',
    'facebook.com/privacy', 'facebook.com/terms', 'facebook.com/reg',
    'facebook.com/events', 'facebook.com/marketplace', 'facebook.com/reel',
    'facebook.com/people/', 'facebook.com/hashtag', 'facebook.com/1000',
    'linkedin.com/feed', 'linkedin.com/jobs', 'linkedin.com/home',
    'linkedin.com/uas', 'linkedin.com/pulse', 'linkedin.com/learning',
    'linkedin.com/help', 'linkedin.com/legal', 'linkedin.com/start/join',
    'linkedin.com/search', 'linkedin.com/posts', 'linkedin.com/showcase',
    'instagram.com/explore', 'instagram.com/accounts', 'instagram.com/about',
    'instagram.com/legal', 'instagram.com/developer', 'instagram.com/press',
    'instagram.com/p/', 'instagram.com/reel/', 'instagram.com/tv/',
    'tiktok.com/foryou', 'tiktok.com/live', 'tiktok.com/@tiktok',
    'youtube.com/feed', 'youtube.com/playlist', 'youtube.com/watch',
    'youtube.com/results', 'youtube.com/user/YouTube',
)

def pick_social_from_html(html, max_n=6):
    """从搜索引擎结果页提取社媒主页 (含 DuckDuckGo/Bing 重定向解码)"""
    import base64
    from urllib.parse import unquote
    urls = []
    # DuckDuckGo: //duckduckgo.com/l/?uddg=<urlencoded>
    for mm in re.finditer(r'uddg=([^&"\'\s]+)', html):
        try: urls.append(unquote(mm.group(1)))
        except Exception: pass
    # Bing: /ck/a?...&u=a1<base64url>
    for mm in re.finditer(r'[?&]u=a1([\w\-]+)', html):
        try:
            b = mm.group(1) + '=' * (-len(mm.group(1)) % 4)
            urls.append(base64.urlsafe_b64decode(b).decode('utf-8', 'ignore'))
        except Exception: pass
    # 页面里的裸社媒链接
    urls.extend(mm.group(0) for mm in SOC_RE.finditer(html))
    hits = {}
    for u in urls:
        m = SOC_RE.search(u)
        if not m or not u.startswith('http'):
            continue
        ul = u.lower()
        if any(b in ul for b in SOCIAL_NAV_BLACK):
            continue
        if re.search(r'/sharer|/share\?|/login|/dialog|/intent|/plugins|/widget|/signup|/join', ul):
            continue
        net = _norm_social_net(m.group(1), u)
        # linkedin 只留公司页/个人页, facebook/instagram 留主页段
        m2 = re.match(r'(https?://[^/]+/[^/?#]+)', u)
        clean = m2.group(1) if m2 else u
        hits.setdefault(net, clean)
    order = ['whatsapp','facebook','instagram','telegram','linkedin','tiktok',
             'youtube','twitter','zalo','line','viber','vk']
    keys = sorted(hits.keys(), key=lambda k: order.index(k) if k in order else 99)
    return '|'.join(hits[k] for k in keys[:max_n])

async def search_social(ctx, company):
    """公司名搜索引擎补社媒: DuckDuckGo HTML 版 → Bing 兜底"""
    from urllib.parse import quote
    q = f'"{company}" linkedin OR facebook OR instagram'
    for eu in ('https://html.duckduckgo.com/html/?q=' + quote(q),
               'https://www.bing.com/search?q=' + quote(q)):
        try:
            resp = await ctx.request.get(eu, timeout=8000)
            if not resp.ok:
                continue
            html = await resp.text()
            if html:
                s = pick_social_from_html(html)
                if s:
                    return s
        except Exception:
            continue
    return ''

def free_ram_gb():
    try:
        class M(ctypes.Structure):
            _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                        ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                        ('a', ctypes.c_ulonglong), ('b', ctypes.c_ulonglong),
                        ('c', ctypes.c_ulonglong), ('d', ctypes.c_ulonglong), ('e', ctypes.c_ulonglong)]
        m = M(); m.dwLength = ctypes.sizeof(m)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.ullAvailPhys / (1024**3)
    except Exception:
        return 99.0

def mem_guard(min_gb=2.0):
    for _ in range(120):  # 最多等 10 分钟
        if free_ram_gb() >= min_gb:
            return
        time.sleep(5)

def load_targets(limit=0, process_id=0, total_processes=1):
    """读取待补全目标 (清洗后精准总表, 有 place_url):
    - 已抓到真官网或社媒的  -> 跳过 (不重复劳动)
    - 抓过但空结果且未重试过 -> 重抓一次 (排在新任务后面)
    - 从未抓过              -> 优先
    """
    import glob
    master = os.path.join(BASE, MASTER_CSV_NAME)
    done = set()
    if os.path.exists(DONE_LOG):
        try:
            with open(DONE_LOG, 'r', encoding='utf-8', errors='replace') as f:
                for line in f:
                    s = line.strip()
                    if s:
                        done.add(s.split('|')[0])
        except Exception:
            pass
    # 已重试过一次的空结果
    retried = set()
    rlog = os.path.join(BASE, RETRIED_LOG_NAME)
    if os.path.exists(rlog):
        try:
            with open(rlog, 'r', encoding='utf-8', errors='replace') as f:
                for line in f:
                    s = line.strip()
                    if s:
                        retried.add(s.split('|')[0])
        except Exception:
            pass
    # 分片CSV中已抓到成果(真官网/社媒/邮箱)的 place_url
    good = set()
    for enr in sorted(glob.glob(os.path.join(BASE, '_details_enriched_p*.csv'))) + \
               [os.path.join(BASE, '_details_enriched.csv')]:
        if not os.path.isfile(enr):
            continue
        try:
            with open(enr, 'r', encoding='utf-8-sig', errors='replace') as f:
                for r in csv.DictReader(f):
                    wb = (r.get('website') or '').strip()
                    if (wb.startswith('http') and 'wa.me' not in wb) or \
                       (r.get('social_media') or '').strip() or \
                       (r.get('email') or '').strip():
                        pu = (r.get('place_url') or '').strip()
                        if pu:
                            good.add(pu)
        except Exception:
            pass
    new_targets, retry_targets = [], []
    if not os.path.isfile(master):
        return new_targets
    with open(master, 'r', encoding='utf-8-sig', errors='replace') as f:
        for r in csv.DictReader(f):
            pu = (r.get('place_url') or '').strip()
            ph = (r.get('phone') or '').strip()
            if not pu or not pu.startswith('http'):
                continue
            if pu in good:
                continue  # 已有官网/社媒/邮箱, 不重复抓
            item = {'phone': ph, 'country': r.get('country', ''),
                    'company': r.get('company', ''), 'place_url': pu,
                    'retry': False}
            if pu in retried or ph in retried:
                continue  # 空结果已重试过一次, 放弃
            if pu in done or ph in done:
                item['retry'] = True
                retry_targets.append(item)   # 历史抓过但无社媒/官网 -> 重抓
            else:
                new_targets.append(item)     # 从未抓过, 优先
    print(f"[enrich pid{process_id}] 新目标 {len(new_targets):,} | 历史空结果重抓 {len(retry_targets):,} "
          f"| 已有成果跳过 {len(good):,}", flush=True)
    targets = new_targets + retry_targets
    # 分片
    if total_processes > 1:
        targets = [t for i, t in enumerate(targets) if i % total_processes == process_id]
    if limit > 0:
        targets = targets[:limit]
    return targets

def mark_retried(key):
    try:
        with open(os.path.join(BASE, RETRIED_LOG_NAME), 'a', encoding='utf-8') as f:
            f.write(key + '\n')
    except Exception:
        pass

def mark_done(key):
    try:
        with open(DONE_LOG, 'a', encoding='utf-8') as f:
            f.write(key + '\n')
    except Exception:
        pass

def write_row(row):
    new = not os.path.exists(ENRICH_CSV) or os.path.getsize(ENRICH_CSV) == 0
    with open(ENRICH_CSV, 'a', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=ENRICH_FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)
        f.flush()
        try: os.fsync(f.fileno())
        except: pass

# ============ 官网抓取 (用浏览器上下文的 request, 不渲染, 快) ============
PHONE_WEB_RE = re.compile(r'(?:tel:|\+)(\d[\d\s().-]{6,18}\d)')

async def probe_website(ctx, site):
    emails = set(); socials = set(); phones = set()
    from urllib.parse import urlparse
    u = urlparse(site if site.startswith('http') else 'http://' + site)
    base = f'{u.scheme or "https"}://{u.netloc}'
    if not u.netloc:
        return '', '', ''
    paths = ['', '/contact', '/contact-us', '/contact.html', '/about-us']
    seen_paths = set(); tried = 0
    for path in paths:
        if tried >= 2:   # 只抓首页+联系页, 提速
            break
        url = base + path
        if url in seen_paths:
            continue
        seen_paths.add(url)
        try:
            resp = await ctx.request.get(url, timeout=8000)
            if not resp.ok:
                continue
            html = await resp.text()
            if not html:
                continue
            tried += 1
            for mm in re.findall(r'mailto:([A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,})', html, re.I):
                emails.add(mm.lower())
            e = pick_email(html)
            if e:
                emails.add(e)
            s = pick_social(html)
            if s:
                socials.update(s.split('|'))
            # 官网电话
            for ph in re.findall(r'tel:\s*\+?([0-9][0-9\s().\-]{6,18}[0-9])', html, re.I):
                d = re.sub(r'[^\d]', '', ph)
                d = d.lstrip('0')  # 去掉国内格式前导0 (如澳洲04xx)
                if 7 <= len(d) <= 14:
                    phones.add('+' + d)
            if emails and socials:
                break
        except Exception:
            tried += 1
            continue
    email = sorted(emails)[0] if emails else ''
    social = '|'.join(sorted(s for s in socials if s))[:400]
    # 电话取最像国际格式的 (排除 +0 开头的无效号)
    valid_phones = [p for p in phones if not p.startswith('+0')]
    web_phone = sorted(valid_phones, key=lambda p: -len(p))[0] if valid_phones else ''
    return email, social, web_phone

# ============ 主流程 ============
async def run(concurrency, limit, process_id, total_processes):
    from playwright.async_api import async_playwright
    targets = load_targets(limit, process_id, total_processes)
    total = len(targets)
    print(f"[enrich pid{process_id}/{total_processes}] 待补全: {total:,} 条 | 并发 {concurrency}", flush=True)
    if total == 0:
        return 0

    n_web = n_email = n_done = n_err = 0
    t0 = time.time()
    BROWSER_RESTART = 120

    async with async_playwright() as p:
        browser = None
        for bi in range(0, total, BROWSER_RESTART):
            if browser:
                try: await browser.close()
                except: pass
                browser = None; gc.collect(); mem_guard(2.0)
            browser = await p.chromium.launch(headless=True, args=LAUNCH)
            ctx = await browser.new_context(
                viewport={'width': 1100, 'height': 850},
                user_agent=random.choice(UAS), locale='en-US')
            await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
            await ctx.add_cookies([
                {'name':'SOCS','value':'CAISHAgCEhJnd3NfMjAyMjA5MjgtMF9SQzEaAmVuIAEaBgiA_LyaBg',
                 'domain':'.google.com','path':'/','secure':True,'sameSite':'None'},
                {'name':'SOCS','value':'CAISHAgCEhJnd3NfMjAyMjA5MjgtMF9SQzEaAmVuIAEaBgiA_LyaBg',
                 'domain':'www.google.com','path':'/','secure':True,'sameSite':'None'},
            ])
            await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3,ico,css}',
                           lambda r: r.abort())
            sem = asyncio.Semaphore(concurrency)
            chunk = targets[bi:bi+BROWSER_RESTART]

            async def one(t):
                nonlocal n_web, n_email, n_err
                async with sem:
                    page = None
                    res = {'phone': t['phone'], 'country': t['country'],
                           'company': t['company'], 'place_url': t['place_url'],
                           'website': '', 'email': '', 'social_media': '', 'web_phone': '',
                           'rating': '', 'hours': ''}
                    try:
                        page = await ctx.new_page()
                        try:
                            await page.goto(t['place_url'], wait_until='domcontentloaded', timeout=15000)
                            await page.wait_for_selector('h1', timeout=7000)
                            await page.wait_for_timeout(400)
                            d = await page.evaluate(DETAIL_JS)
                        except Exception:
                            d = {}
                        site = (d.get('website') or '').strip()
                        extra_social = []
                        # Maps place 页的 WhatsApp 按钮被当 website 提取: wa.me 链接归入社媒
                        if site and 'wa.me/' in site.lower():
                            extra_social.append(site)
                            res['website'] = ''
                        elif site:
                            res['website'] = site[:200]
                            n_web += 1
                        if site:
                            email, social, web_phone = await probe_website(ctx, site)
                            res['email'] = email
                            # 合并 Maps 上的 wa.me 和官网上的社媒
                            all_social = extra_social + ([social] if social else [])
                            res['social_media'] = '|'.join(all_social)[:400]
                            res['web_phone'] = web_phone
                            if email: n_email += 1
                        # 社媒强需求: 官网/Maps 都没拿到 → 搜索引擎补抓
                        if not res['social_media'] and t['company']:
                            sm = await search_social(ctx, t['company'])
                            if sm:
                                res['social_media'] = sm
                        res['rating'] = (d.get('rating') or '')[:10]
                        res['hours'] = (d.get('hours') or '')[:120]
                    except Exception:
                        n_err += 1
                    finally:
                        if page:
                            try: await asyncio.wait_for(asyncio.shield(page.close()), timeout=5)
                            except:
                                try: await page.close()
                                except: pass
                    write_row(res)
                    mark_done(t['place_url'])
                    if t.get('retry'):
                        mark_retried(t['place_url'])
                    return 1

            for ci in range(0, len(chunk), concurrency * 2):
                batch = chunk[ci:ci+concurrency*2]
                await asyncio.gather(*[asyncio.wait_for(one(t), timeout=24) for t in batch],
                                     return_exceptions=True)
                n_done = min(bi + ci + len(batch), total)
                if n_done % 25 < concurrency*2:
                    el = time.time()-t0
                    rate = n_done/el if el>0 else 0
                    eta = (total-n_done)/rate/3600 if rate>0 else 0
                    print(f"  pid{process_id} {n_done:,}/{total:,} | 网站 {n_web:,} 邮箱 {n_email:,} err {n_err} "
                          f"| {rate:.1f}/s | ETA {eta:.1f}h | RAM {free_ram_gb():.1f}G", flush=True)
    print(f"[enrich pid{process_id}] 完成: {n_done:,} 网站 {n_web:,} 邮箱 {n_email:,}", flush=True)
    return n_done

def main():
    global BASE, OUT, DONE_LOG, ENRICH_CSV
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default=BASE, help='数据目录(总表/进度)')
    ap.add_argument('--out', default='', help='输出目录(默认同base)')
    ap.add_argument('--concurrency', type=int, default=10)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--process-id', type=int, default=0)
    ap.add_argument('--total-processes', type=int, default=1)
    args = ap.parse_args()
    BASE = os.path.abspath(args.base)
    OUT = os.path.abspath(args.out) if args.out else BASE
    os.makedirs(OUT, exist_ok=True)
    DONE_LOG = os.path.join(BASE, '_enriched_done.log')
    # 多进程时每分片写独立文件, 避免并发写冲突 (合并时 glob 汇总)
    if args.total_processes > 1:
        ENRICH_CSV = os.path.join(OUT, f'_details_enriched_p{args.process_id}.csv')
    else:
        ENRICH_CSV = os.path.join(OUT, '_details_enriched_p0.csv')
    print(f"[enrich] 输出文件: {os.path.basename(ENRICH_CSV)}", flush=True)
    asyncio.run(run(args.concurrency, args.limit, args.process_id, args.total_processes))

if __name__ == '__main__':
    main()
