# -*- coding: utf-8 -*-
"""
官网补全 - Google 网页搜索版 (不走 Google Maps)
================================================
对每家企业: Google 搜索 "公司名" 城市 -> 取真实官网 -> 抓 邮箱/社媒/官网电话
特性:
  - 验证码检测 + 全局暂停标志 (_web_pause.flag) 防封
  - 排除社媒/搜索引擎/黄页, 真官网优先; 无官网时取B2B目录页兜底
  - 多进程分片写 _details_enriched_w{i}.csv (与Maps分片兼容, 可一起合并)
  - 断点续跑 _web_done.log (电话主键) + _web_retried.log
用法:
  python _enrich_web.py --base <客户数据> --out <客户数据>
      --concurrency 4 --total-processes 6 --process-id 0 --limit 100
"""
import sys, os, gc, re, csv, time, json, ctypes, asyncio, random, argparse, glob
from datetime import datetime

BASE = r"."
OUT = BASE
MASTER_CSV_NAME = '全量_相关企业.csv'
DONE_LOG_NAME = '_web_done.log'
RETRIED_LOG_NAME = '_web_retried.log'
PAUSE_FLAG = os.path.join(BASE, '_web_pause.flag')   # 文件存在=全局暂停(某进程遇验证码)

FIELDS = ['phone','country','company','place_url','website',
          'email','social_media','web_phone','rating','hours']

LAUNCH = ['--no-sandbox','--disable-gpu','--disable-dev-shm-usage',
          '--disable-extensions','--disable-setuid-sandbox',
          '--blink-settings=imagesEnabled=false']
UAS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
]

# 不作官网的域名
SOCIAL_HOSTS = ('facebook.com','fb.com','instagram.com','linkedin.com','twitter.com','x.com',
                'tiktok.com','youtube.com','youtu.be','wa.me','t.me','zalo.me','line.me',
                'vk.com','pinterest.com','snapchat.com')
JUNK_HOSTS = ('google.','gstatic','googleusercontent','bing.com','yahoo.com','duckduckgo',
              'yelp.','yellowpages','yell.com','tripadvisor','trustpilot','bbb.org',
              'mapquest','foursquare','cylex','hotfrog','brownbook','wikipedia.org',
              'amazon.','indeed.com','glassdoor','bloomberg','reuters','apple.com',
              'justdial','sulekha','lacartes','dnb.com','zoominfo','owler.com',
              'googleadservices','youtube','play.google','apps.apple')
# B2B目录(无真官网时兜底, 也可能有邮箱/社媒)
B2B_HOSTS = ('alibaba.com','made-in-china','globalsources','indiamart','tradeindia',
             'exportersindia','europages','kompass','go4worldbusiness','togu',
             'tradingeconomics','asia.ru','all.biz','europages.co.uk')

SOC_RE = re.compile(
    r'https?://(?:[\w-]+\.)*'
    r'(facebook\.com|fb\.com|fb\.watch|instagram\.com|linkedin\.com|'
    r'twitter\.com|x\.com|tiktok\.com|youtube\.com|youtu\.be|'
    r'wa\.me|t\.me|telegram\.me|telegram\.org|zalo\.me|line\.me|'
    r'vk\.com|viber\.com|pinterest\.com|snapchat\.com|wechat\.com|weixin\.qq\.com)'
    r'[/?][^\s"\'<>\\)\]]*', re.I)
EMAIL_BLACK = ('example.','sentry','@2x','.png','.jpg','.jpeg','.svg','.webp',
               'wixpress','@godaddy','wordpress@','domain.com','email.com',
               'schema.org','w3.org','@sentry','cloudflare','jquery','@2.','.gif')

def pick_email(text):
    found = re.findall(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}', text or '')
    out = []
    for e in found:
        el = e.lower()
        if any(b in el for b in EMAIL_BLACK): continue
        if len(el) < 6 or len(el) > 60: continue
        out.append(el)
    return sorted(set(out))[0] if out else ''

def pick_social(text):
    if not text: return ''
    s = sorted(set(m.group(0).rstrip('.,;)') for m in SOC_RE.finditer(text)))
    return '|'.join(s)[:400]

def free_ram_gb():
    try:
        class M(ctypes.Structure):
            _fields_ = [('dwLength',ctypes.c_ulong),('dwMemoryLoad',ctypes.c_ulong),
                        ('ullTotalPhys',ctypes.c_ulonglong),('ullAvailPhys',ctypes.c_ulonglong),
                        ('ullTotalPageFile',ctypes.c_ulonglong),('ullAvailPageFile',ctypes.c_ulonglong),
                        ('ullTotalVirtual',ctypes.c_ulonglong),('ullAvailVirtual',ctypes.c_ulonglong),
                        ('ullAvailExtendedVirtual',ctypes.c_ulonglong)]
        m=M(); m.dwLength=ctypes.sizeof(m)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.ullAvailPhys/1073741824
    except Exception:
        return 99.0

def host_of(u):
    m = re.match(r'https?://([^/]+)', u or '')
    return (m.group(1).lower() if m else '')

def classify(url):
    h = host_of(url)
    if not h: return 'junk'
    if any(h == s or h.endswith('.'+s) for s in SOCIAL_HOSTS): return 'social'
    if any(j in h for j in JUNK_HOSTS): return 'junk'
    if any(b in h for b in B2B_HOSTS): return 'b2b'
    return 'web'

async def probe_website(ctx, site):
    """抓官网首页+contact页: 邮箱/社媒/电话"""
    from urllib.parse import urlparse
    emails, socials, phones = set(), set(), set()
    u = urlparse(site if site.startswith('http') else 'http://'+site)
    base = f'{u.scheme or "https"}://{u.netloc}'
    if not u.netloc: return '', '', ''
    paths = ['','/contact','/contact-us','/contact.html','/about-us','/about']
    seen = set(); tried = 0
    for path in paths:
        if tried >= 2: break
        url = base + path
        if url in seen: continue
        seen.add(url)
        try:
            resp = await ctx.request.get(url, timeout=6000)
            if not resp.ok: continue
            html = await resp.text()
            if not html: continue
            tried += 1
            for mm in re.findall(r'mailto:([A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,})', html, re.I):
                emails.add(mm.lower())
            e = pick_email(html)
            if e: emails.add(e)
            s = pick_social(html)
            if s: socials.update(s.split('|'))
            for ph in re.findall(r'tel:\s*\+?([0-9][0-9\s().\-]{6,18}[0-9])', html, re.I):
                d = re.sub(r'[^\d]','',ph).lstrip('0')
                if 7 <= len(d) <= 14: phones.add('+'+d)
            if emails and socials: break
        except Exception:
            tried += 1; continue
    email = sorted(emails)[0] if emails else ''
    social = '|'.join(sorted(s for s in socials if s))[:400]
    valid = [p for p in phones if not p.startswith('+0')]
    web_phone = sorted(valid, key=lambda p: -len(p))[0] if valid else ''
    return email, social, web_phone

# Bing SERP 解析 (自然结果在 li.b_algo; Google 当前IP已被/sorry封禁, 改用Bing)
SERP_JS = r"""
() => {
  const body = document.body ? document.body.innerText.substring(0,3000) : '';
  if (/unusual traffic|Our systems have detected|please verify|captcha|verify you are|確認您不是|确认您不是/i.test(body)) {
    return {captcha: true, urls: []};
  }
  const urls = [];
  const items = Array.from(document.querySelectorAll('li.b_algo'));
  for (const li of items.slice(0,10)) {
    const a = li.querySelector('h2 a');
    if (!a) continue;
    const cite = li.querySelector('cite');
    urls.push({link: a.href || '', shown: cite ? (cite.innerText || '') : ''});
  }
  // 社媒直链 (结果页右侧/子链接)
  const soc = Array.from(document.querySelectorAll('a[href*="facebook.com"],a[href*="instagram.com"],a[href*="linkedin.com"],a[href*="tiktok.com"],a[href*="youtube.com"],a[href*="wa.me"],a[href*="t.me"]'))
    .map(a => a.href).filter(h => /^https?:\/\//.test(h));
  return {captcha: false, urls: urls, socials: soc.slice(0,10)};
}
"""

URL_IN_TEXT = re.compile(r'(?:https?://)?((?:[\w-]+\.)+[a-z]{2,})(?:[/\s›|]|$)', re.I)

async def resolve_real_url(ctx, link, shown):
    """从Bing结果取真实官网: 优先cite显示文本, 否则跟随ck/a重定向"""
    m = URL_IN_TEXT.search(shown or '')
    if m:
        host = m.group(1).lower()
        if '.' in host and not host.endswith(('.bing.com','.microsoft.com','msn.com')):
            return 'https://' + host
    if 'bing.com/ck/a' in link or '/ck/a?' in link:
        try:
            r = await ctx.request.get(link, timeout=6000, max_redirects=5)
            return r.url
        except Exception:
            return ''
    return link if link.startswith('http') else ''

def load_targets(limit, pid, nproc):
    master = os.path.join(BASE, MASTER_CSV_NAME)
    done, retried, good = set(), set(), set()
    for name, bag in ((DONE_LOG_NAME, done), (RETRIED_LOG_NAME, retried)):
        p = os.path.join(BASE, name)
        if os.path.exists(p):
            try:
                with open(p,'r',encoding='utf-8',errors='replace') as f:
                    for line in f:
                        s=line.strip()
                        if s: bag.add(s.split('|')[0])
            except Exception: pass
    # 已有官网成果的跳过 (web + maps 两类分片都读)
    for pat in ('_details_enriched_w*.csv','_details_enriched_p*.csv'):
        for enr in glob.glob(os.path.join(BASE, pat)):
            try:
                with open(enr,'r',encoding='utf-8-sig',errors='replace') as f:
                    for r in csv.DictReader(f):
                        wb=(r.get('website') or '').strip()
                        if (wb.startswith('http') and 'wa.me' not in wb) or (r.get('email') or '').strip():
                            ph=(r.get('phone') or '').strip()
                            if ph: good.add(re.sub(r'[^\d]','',ph).lstrip('0'))
            except Exception: pass
    new_t, retry_t = [], []
    if not os.path.isfile(master): return new_t
    with open(master,'r',encoding='utf-8-sig',errors='replace') as f:
        for r in csv.DictReader(f):
            co=(r.get('company') or '').strip()
            ph=(r.get('phone') or '').strip()
            if not co: continue
            nk=re.sub(r'[^\d]','',ph).lstrip('0') if ph else ''
            if nk and nk in good: continue
            item={'phone':ph,'country':r.get('country','').replace('_',' '),
                  'city':r.get('city',''),'company':co,'place_url':'','retry':False}
            if nk and nk in retried: continue
            if nk and nk in done:
                item['retry']=True; retry_t.append(item)
            else:
                new_t.append(item)
    targets = new_t + retry_t
    if nproc > 1:
        targets=[t for i,t in enumerate(targets) if i % nproc == pid]
    if limit>0: targets=targets[:limit]
    return targets

def append_log(name, key):
    try:
        with open(os.path.join(BASE,name),'a',encoding='utf-8') as f: f.write(key+'\n')
    except Exception: pass

async def run(concurrency, limit, pid, nproc):
    from playwright.async_api import async_playwright
    targets = load_targets(limit, pid, nproc)
    total = len(targets)
    print(f"[web pid{pid}/{nproc}] 待抓: {total:,} | 并发 {concurrency}", flush=True)
    if total == 0: return 0
    out_csv = os.path.join(OUT, f'_details_enriched_w{pid}.csv')
    n_web=n_email=n_done=n_captcha=0
    t0=time.time()
    BROWSER_RESTART=50

    def write_row(res):
        new = not os.path.exists(out_csv) or os.path.getsize(out_csv)==0
        with open(out_csv,'a',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=FIELDS)
            if new: w.writeheader()
            w.writerow(res); f.flush()

    async with async_playwright() as p:
        browser=None
        for bi in range(0,total,BROWSER_RESTART):
            if browser:
                try: await browser.close()
                except: pass
                browser=None; gc.collect()
                if free_ram_gb()<2.0: time.sleep(10)
            browser=await p.chromium.launch(headless=True,args=LAUNCH)
            ctx=await browser.new_context(
                viewport={'width':1200,'height':900},
                user_agent=random.choice(UAS),locale='en-US')
            await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
            await ctx.add_cookies([
                {'name':'SOCS','value':'CAISHAgCEhJnd3NfMjAyMjA5MjgtMF9SQzEaAmVuIAEaBgiA_LyaBg',
                 'domain':'.google.com','path':'/','secure':True,'sameSite':'None'},
                {'name':'SOCS','value':'CAISHAgCEhJnd3NfMjAyMjA5MjgtMF9SQzEaAmVuIAEaBgiA_LyaBg',
                 'domain':'www.google.com','path':'/','secure':True,'sameSite':'None'}])
            await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3,ico,css}',
                           lambda r: r.abort())
            sem=asyncio.Semaphore(concurrency)
            chunk=targets[bi:bi+BROWSER_RESTART]

            async def one(t):
                nonlocal n_web,n_email,n_captcha
                async with sem:
                    page=None
                    res={'phone':t['phone'],'country':t['country'],'company':t['company'],
                         'place_url':'','website':'','email':'','social_media':'','web_phone':'',
                         'rating':'','hours':''}
                    try:
                        # 全局暂停检查 (其他进程遇验证码时设置)
                        for _ in range(60):
                            if not os.path.exists(PAUSE_FLAG): break
                            await asyncio.sleep(5)
                        co=t['company'][:45].replace('"','')
                        q=f'"{co}" {t["city"]} {t["country"]}'.strip()
                        url='https://www.bing.com/search?q='+re.sub(r'\s+','+',q)+'&setlang=en&cc=us'
                        page=await ctx.new_page()
                        try:
                            await page.goto(url,wait_until='domcontentloaded',timeout=12000)
                            try:
                                await page.wait_for_selector('li.b_algo h2 a',timeout=7000)
                            except Exception:
                                pass
                            await page.wait_for_timeout(300)
                            d=await page.evaluate(SERP_JS)
                        except Exception:
                            d={'captcha':False,'urls':[],'socials':[]}
                        if d.get('captcha'):
                            n_captcha+=1
                            try:
                                with open(PAUSE_FLAG,'w') as f: f.write(str(time.time()))
                            except Exception: pass
                            print(f"  [pid{pid}] !! 验证码, 全局暂停90秒 (第{n_captcha}次)",flush=True)
                            await asyncio.sleep(90)
                            try: os.remove(PAUSE_FLAG)
                            except Exception: pass
                            return 0
                        web_items=[]; b2b_items=[]; socials=set()
                        for su in d.get('socials',[]):
                            s=pick_social(su)
                            if s: socials.update(s.split('|'))
                        for item in d.get('urls',[]):
                            real=await resolve_real_url(ctx,item.get('link',''),item.get('shown',''))
                            if not real: continue
                            k=classify(real)
                            if k=='web': web_items.append(real)
                            elif k=='b2b': b2b_items.append(real)
                            elif k=='social':
                                s=pick_social(real)
                                if s: socials.update(s.split('|'))
                        site=(web_items or b2b_items or [''])[0]
                        if site:
                            res['website']=site[:200]
                            n_web+=1
                            email,social,wp=await probe_website(ctx,site)
                            res['email']=email
                            if social: socials.update(social.split('|'))
                            res['social_media']='|'.join(sorted(socials))[:400]
                            res['web_phone']=wp
                            if email: n_email+=1
                        else:
                            res['social_media']='|'.join(sorted(socials))[:400]
                        # 人类化随机延迟
                        await asyncio.sleep(random.uniform(0.8,2.5))
                    except Exception:
                        pass
                    finally:
                        if page:
                            try: await asyncio.wait_for(asyncio.shield(page.close()),timeout=5)
                            except:
                                try: await page.close()
                                except: pass
                    write_row(res)
                    nk=re.sub(r'[^\d]','',t['phone']).lstrip('0') if t['phone'] else ''
                    if nk:
                        append_log(DONE_LOG_NAME,nk)
                        if t['retry']: append_log(RETRIED_LOG_NAME,nk)
                    return 1

            for ci in range(0,len(chunk),concurrency):
                batch=chunk[ci:ci+concurrency]
                await asyncio.gather(*[asyncio.wait_for(one(t),timeout=45) for t in batch],
                                     return_exceptions=True)
                n_done=min(bi+ci+len(batch),total)
                if n_done % 10 < concurrency:
                    el=time.time()-t0
                    rate=n_done/el if el>0 else 0
                    eta=(total-n_done)/rate/3600 if rate>0 else 0
                    print(f"  pid{pid} {n_done:,}/{total:,} | 官网{n_web:,} 邮箱{n_email:,} 验证码{n_captcha} "
                          f"| {rate:.1f}/s | ETA {eta:.1f}h | RAM {free_ram_gb():.1f}G",flush=True)
    print(f"[web pid{pid}] 完成 {n_done:,} 官网{n_web:,} 邮箱{n_email:,} 验证码{n_captcha}",flush=True)
    return n_done

def main():
    global BASE, OUT, PAUSE_FLAG
    ap=argparse.ArgumentParser()
    ap.add_argument('--base',default=BASE)
    ap.add_argument('--out',default='')
    ap.add_argument('--concurrency',type=int,default=4)
    ap.add_argument('--limit',type=int,default=0)
    ap.add_argument('--process-id',type=int,default=0)
    ap.add_argument('--total-processes',type=int,default=1)
    a=ap.parse_args()
    BASE=os.path.abspath(a.base); OUT=os.path.abspath(a.out) if a.out else BASE
    PAUSE_FLAG=os.path.join(BASE,'_web_pause.flag')
    os.makedirs(OUT,exist_ok=True)
    try: os.remove(PAUSE_FLAG)
    except Exception: pass
    asyncio.run(run(a.concurrency,a.limit,a.process_id,a.total_processes))

if __name__=='__main__':
    main()
