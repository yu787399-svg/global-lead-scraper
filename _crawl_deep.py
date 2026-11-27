"""
Phase 2: 官网深度爬取
功能:
  1. 从 CSV 读取 "有 place_url 但缺 email/website" 的公司
  2. 用 Playwright 访问 Google Maps place 详情页
  3. 提取 "Visit website" / 官网按钮的真实公司 URL
  4. 用 httpx 快速请求公司官网的 /contact /about 页面
  5. 从官网 HTML 提取 email + social media + phone
  6. 回写到 CSV (补全缺失字段)
"""
import os, sys, csv, re, json, asyncio, random, time, concurrent.futures
from datetime import datetime
from playwright.async_api import async_playwright
import httpx

BASE = r"."
DONE_LOG = os.path.join(BASE, '_done_deep.log')
SHALLOW_CSV = os.path.join(BASE, '_shallow_to_deep.json')

FIELDS = ['country','city','company','phone','email','website','address','category','social_media','query','source','first_seen','place_url','whatsapp_link']

# ====== Step 1: 扫描 CSV, 找出需要深度爬取的公司 ======
def build_shallow_queue():
    """扫描所有 CSV, 提取有 place_url 但缺 email 或 website 的行"""
    queue = []
    scanned = 0
    need = 0
    for d in os.listdir(BASE):
        dp = os.path.join(BASE, d)
        if not os.path.isdir(dp): continue
        csvp = os.path.join(dp, d + '_energy.csv')
        if not os.path.exists(csvp): continue
        try:
            with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    scanned += 1
                    place_url = row.get('place_url','').strip()
                    email = row.get('email','').strip()
                    website = row.get('website','').strip()
                    company = row.get('company','').strip()
                    
                    # 标准: 有 place_url 但缺 email 或 website (且 website 看起来不像真正 URL)
                    needs_email = not email
                    needs_website = False
                    if not website: needs_website = True
                    elif not re.match(r'^https?://', website) and len(website) > 50:
                        # website 太长 = 假数据 (地址被当官网了)
                        needs_website = True
                    
                    if place_url and company and (needs_email or needs_website):
                        queue.append({
                            'country': row.get('country',''),
                            'city': row.get('city',''),
                            'company': company,
                            'phone': row.get('phone',''),
                            'address': row.get('address',''),
                            'category': row.get('category',''),
                            'place_url': place_url,
                            'cur_email': email,
                            'cur_website': website if website and re.match(r'^https?://', website) else '',
                        })
                        need += 1
        except: pass
    
    # 去重 (按 place_url)
    seen = set()
    unique = []
    for q in queue:
        if q['place_url'] not in seen:
            seen.add(q['place_url'])
            unique.append(q)
    
    print(f"[Deep] CSV 扫描: {scanned:,} 行, 需要深度爬取: {len(unique):,} 家")
    
    # 保存
    with open(SHALLOW_CSV, 'w', encoding='utf-8') as f:
        json.dump(unique, f, ensure_ascii=False)
    return unique

# ====== Step 2: 加载已完成 ======
def load_done_deep():
    done = set()
    if os.path.exists(DONE_LOG):
        try:
            with open(DONE_LOG, 'r', encoding='utf-8', errors='replace') as f:
                for line in f:
                    line = line.strip()
                    if line: done.add(line)
        except: pass
    return done

def append_done_deep(url):
    try:
        with open(DONE_LOG, 'a', encoding='utf-8') as f:
            f.write(url + '\n')
    except: pass

# ====== Step 3: Playwright 从 Google Maps place 页提取真实官网 ======
PLACE_JS = """(async () => {
    var result = { website: '', phone2: '', email2: '' };
    var allText = document.body ? document.body.innerText || '' : '';
    
    // 真实官网按钮: a[href] 不包含 google, 不在列表文字里
    var links = document.querySelectorAll('a');
    for (var l of links) {
        var h = l.getAttribute('href') || '';
        var t = (l.innerText || '').trim().toLowerCase();
        if (h && h.startsWith('http') && !h.includes('google') && !h.includes('maps') && !h.includes('search')) {
            // Google Maps place 详情页官网按钮通常文字是 "Visit website", "Website", "网站", "網站"
            var label = (l.getAttribute('aria-label') || '').toLowerCase();
            if (t.includes('website') || t.includes('site web') || t.includes('visit') ||
                label.includes('website') || label.includes('site')) {
                result.website = h; break;
            }
            // 或直接第一个非 google 的 http 链接且长度合理
            if (!result.website && h.length > 10 && h.length < 200) {
                result.website = h;
            }
        }
    }
    
    // 电话 (详情页可能有不同的格式)
    var pEl = document.querySelector('a[href^="tel:"]');
    if (pEl) result.phone2 = (pEl.getAttribute('href')||'').replace('tel:','').replace(/[^\\d+]/g,'');
    
    // email
    var em = allText.match(/[\\w.+-]+@[\\w-]+\\.[\\w.-]+/);
    if (em) result.email2 = em[0];
    
    return result;
})()"""

# ====== Step 4: httpx 快速请求官网 ======
def extract_from_website(website_url):
    """用 httpx 请求公司官网, 提取 email/phone/social"""
    try:
        with httpx.Client(timeout=8, follow_redirects=True, verify=False, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        }) as client:
            # 先访问主站
            resp = client.get(website_url)
            html = resp.text
            
            # 再试 /contact 和 /about 页 (最多 2 个)
            base = website_url.rstrip('/')
            for extra in ['/contact', '/about', '/about-us', '/contact-us']:
                try:
                    r2 = client.get(base + extra)
                    if r2.status_code == 200 and len(r2.text) > len(html):
                        html = r2.text
                        break
                except: pass
            
            # 提取 email (过滤假 email)
            emails = re.findall(r'[\w.+-]+@[\w-]+\.[\w.-]+', html)
            emails = [e for e in emails 
                      if not any(s in e.lower() for s in ['@example.', '@domain.', '@test.', 'support@google', '@w3.org', '@xmlschema', 'invalid.com', '@gmail.com/twitter', '/mailto'])
                      and not re.match(r'^[0-9a-f]{20,}', e.split('@')[0])  # 排除 hash 类型
                      and len(e) < 80]
            email = emails[0] if emails else ''
            
            # 提取社媒
            socials = set()
            for m in re.findall(r'(facebook|instagram|linkedin|twitter|x|youtube)\.com/[\w\-/@]+', html, re.I):
                url = m[0].lower() + '.com/' + m[1]
                socials.add(url)
            social_str = '|'.join(list(socials)[:4])
            
            # 提取电话
            phones = re.findall(r'(?:\+?\d{1,3}[\s\-\.]?)?\(?\d{2,4}\)?[\s\-\.]?\d{3,4}[\s\-\.]?\d{3,4}', html)
            phone = ''
            for p in phones:
                clean = re.sub(r'[^\d+]', '', p)
                if 8 <= len(clean) <= 15:
                    phone = clean; break
            
            return email, phone, social_str
            
    except Exception as e:
        return '', '', ''

async def run_deep_crawler(concurrency=6):
    print("[Deep] Loading queue...")
    queue = build_shallow_queue()
    done = load_done_deep()
    pending = [q for q in queue if q['place_url'] not in done]
    
    if not pending:
        print("[Deep] All done or nothing to do")
        return
    
    print(f"[Deep] Pending: {len(pending):,} (done: {len(done):,})")
    
    LAUNCH = ['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-first-run','--disable-blink-features=AutomationControlled']
    UAS = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
    ]
    
    sem = asyncio.Semaphore(concurrency)
    total_done = 0; total_new = 0; total_err = 0; t0 = time.time()
    
    # httpx 离线线程池 (不阻塞 event loop)
    def httpx_extract(url):
        try:
            return extract_from_website(url)
        except: return '', '', ''
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=LAUNCH)
        ctx = await browser.new_context(viewport={'width':1280,'height':900}, user_agent=random.choice(UAS), locale='en-US')
        await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
        await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3,ico}', lambda r: r.abort())
        
        async def enrich(item):
            async with sem:
                page = None
                try:
                    page = await ctx.new_page()
                    await page.goto(item['place_url'], wait_until='domcontentloaded', timeout=15000)
                    await page.wait_for_timeout(400)
                    place_info = await page.evaluate(PLACE_JS)
                    await page.close()
                    
                    new_website = place_info.get('website', '') or item['cur_website']
                    new_email = item['cur_email'] or place_info.get('email2', '')
                    new_phone = item['phone'] or place_info.get('phone2', '')
                    new_social = ''
                    
                    # 有官网 → httpx 快速爬
                    if new_website and new_website.startswith('http'):
                        loop = asyncio.get_event_loop()
                        email, web_phone, social = await loop.run_in_executor(None, httpx_extract, new_website)
                        if email and not new_email: new_email = email
                        if not new_phone and web_phone: new_phone = web_phone
                        new_social = social
                    
                    # 回写 CSV
                    update_csv(item, new_email, new_website, new_phone, new_social)
                    
                    has_new = (new_email and not item['cur_email']) or (new_website and not item['cur_website'])
                    return True, has_new
                except Exception as e:
                    return False, False
                finally:
                    if page:
                        try: await page.close()
                        except: pass
        
        for ci in range(0, len(pending), min(concurrency*2, 20)):
            batch = pending[ci:ci+min(concurrency*2, 20)]
            tasks = [asyncio.wait_for(enrich(item), timeout=30) for item in batch]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, r in enumerate(results):
                total_done += 1
                place_url = batch[i]['place_url']
                done.add(place_url)
                append_done_deep(place_url)
                if isinstance(r, Exception) or not r[0]:
                    total_err += 1
                elif r[1]:
                    total_new += 1
            
            elapsed = time.time() - t0
            rate = total_done / max(elapsed, 1)
            err_rate = total_err * 100 // max(total_done, 1)
            eta = (len(pending) - total_done) / max(rate, 0.1)
            print(f"[Deep] {total_done:>5}/{len(pending):,} new={total_new} | {rate:.1f}/s | err={total_err}({err_rate}%) | ETA {eta/60:.0f}m")
        
        await browser.close()
    
    print(f"[Deep] DONE! {total_done} processed, {total_new} enriched in {time.time()-t0:.0f}s")

def update_csv(item, new_email, new_website, new_phone, new_social):
    """回写 CSV: 先读旧行, 合并后写回"""
    country = item['country']
    safe = re.sub(r'[\W]', '_', country)
    csv_path = os.path.join(BASE, safe, safe + '_energy.csv')
    
    if not os.path.exists(csv_path): return
    
    # 所有行 → 找匹配行 → 更新 → 写回
    try:
        with open(csv_path, 'r', encoding='utf-8-sig', errors='replace') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            fieldnames = reader.fieldnames
        
        updated = False
        for row in rows:
            ph = row.get('place_url','').strip()
            co = row.get('company','').strip()
            if ph == item['place_url'] or (co == item['company'] and row.get('phone','') == item['phone']):
                if new_email and not row.get('email','').strip():
                    row['email'] = new_email; updated = True
                if new_website and (not row.get('website','').strip() or len(row.get('website','')) > 50):
                    row['website'] = new_website; updated = True
                if new_phone and not row.get('phone','').strip():
                    row['phone'] = new_phone; updated = True
                if new_social and not row.get('social_media','').strip():
                    row['social_media'] = new_social; updated = True
                break
        
        if updated:
            with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)
    except Exception as e:
        pass

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--concurrency', type=int, default=6)
    args = parser.parse_args()
    
    print("=" * 60)
    print("  DEEP Crawler (Phase 2 - Website/Email/Social)")
    print("=" * 60)
    
    try:
        asyncio.run(run_deep_crawler(args.concurrency))
    except KeyboardInterrupt:
        print("\n[Deep] interrupted")
    except Exception as e:
        print(f"[Deep] crash: {type(e).__name__}: {str(e)[:200]}")
        import traceback; traceback.print_exc()

if __name__ == '__main__':
    main()
