"""
详情页补抓脚本 — 专门给没电话的公司补电话
读取 CSV 里没电话但有 place_url 的公司
进 Google Maps 详情页抓电话
"""
import os, csv, re, json, asyncio, random, time, argparse
from datetime import datetime
from playwright.async_api import async_playwright

BASE = r"."
PHONE_RE = re.compile(r'(?:\+?\d{1,3}[\s\-]?)?\(?\d{2,4}\)?[\s\-]?\d{3,4}[\s\-]?\d{3,4}')

# 反爬：随机 UA
UA_LIST = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
]

# 详情页提取 JS
DETAIL_JS = """(async () => {
    // 等页面加载
    await new Promise(r => setTimeout(r, 1500));
    
    var phone = '';
    var website = '';
    var email = '';
    var hours = '';
    
    // 1. 找 tel: 链接
    var telLinks = document.querySelectorAll('a[href^="tel:"]');
    for (var telA of telLinks) {
        var txt = (telA.innerText || '').trim();
        var href = telA.getAttribute('href') || '';
        if (txt.length > 3 || href.length > 8) {
            phone = href.replace('tel:','').replace(/[^\\d+]/g,'').substring(0,30);
            break;
        }
    }
    
    // 2. 找 data-item-id="phone"
    if (!phone) {
        var phoneItem = document.querySelector('[data-item-id="phone"]');
        if (phoneItem) {
            var pRe = /(?:\\+?\\d{1,3}[\\s\\-]?)?\\(?\\d{2,4}\\)?[\\s\\-]?\\d{3,4}[\\s\\-]?\\d{3,4}/;
            var t = (phoneItem.innerText || phoneItem.getAttribute('aria-label') || '');
            var pm = t.match(pRe);
            if (pm) phone = pm[0].replace(/[^\\d+\\s\\-()]/g,'').trim().substring(0,30);
        }
    }
    
    // 3. 宽松正则
    if (!phone) {
        var allText = document.body.innerText || '';
        var looseRe = /\\+[\\d\\s\\-()]{8,20}/g;
        var matches = allText.match(looseRe);
        if (matches && matches.length > 0) {
            phone = matches[0].replace(/\\s+/g,' ').trim().substring(0,30);
        }
    }
    
    // 网站
    var siteA = document.querySelector('a[href^="http"]');
    if (siteA) website = siteA.getAttribute('href') || '';
    
    // 邮箱（Google Maps 很少有）
    var emailMatch = (document.body.innerText || '').match(/[\\w.-]+@[\\w.-]+\\.\\w+/);
    if (emailMatch) email = emailMatch[0];
    
    return {phone: phone, website: website, email: email};
})()"""

async def fetch_detail(context, url):
    """进详情页抓电话"""
    if not url or not url.startswith('http'):
        return '', '', ''
    try:
        page = await context.new_page()
        await page.goto(url, wait_until='domcontentloaded', timeout=15000)
        await asyncio.sleep(1.5)
        result = await page.evaluate(DETAIL_JS)
        await page.close()
        return result.get('phone',''), result.get('website',''), result.get('email','')
    except Exception as ex:
        return '', '', ''

async def run_batch(tasks, conc=10):
    """跑一批详情页"""
    results = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox','--disable-gpu'])
        
        for i in range(0, len(tasks), conc):
            batch = tasks[i:i+conc]
            contexts = [await browser.new_context(user_agent=random.choice(UA_LIST)) for _ in batch]
            coros = [fetch_detail(ctx, t['place_url']) for ctx, t in zip(contexts, batch)]
            batch_results = await asyncio.gather(*coros)
            for ctx in contexts:
                await ctx.close()
            for t, (phone, website, email) in zip(batch, batch_results):
                results.append({**t, 'phone_new': phone, 'website_new': website, 'email_new': email})
        
        await browser.close()
    return results

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--process-id', type=int, default=0)
    parser.add_argument('--total-processes', type=int, default=1)
    parser.add_argument('--concurrency', type=int, default=10)
    args = parser.parse_args()
    
    print(f"=== 详情页补抓 (进程 {args.process_id}/{args.total_processes}) ===")
    
    # 收集没电话但有 place_url 的公司
    all_tasks = []
    for d in sorted(os.listdir(BASE)):
        dp = os.path.join(BASE, d)
        if not os.path.isdir(dp) or d.startswith('_'): continue
        csvp = os.path.join(dp, d + '_energy.csv')
        if not os.path.exists(csvp): continue
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            r = csv.DictReader(f)
            for row in r:
                if not row.get('phone','').strip() and row.get('place_url','').strip():
                    all_tasks.append({
                        'country': d,
                        'city': row.get('city',''),
                        'company': row.get('company',''),
                        'place_url': row['place_url'],
                        'csv_path': csvp,
                    })
    
    # 分给多进程
    my_tasks = all_tasks[args.process_id::args.total_processes]
    
    print(f"总需补抓: {len(all_tasks):,} | 本进程: {len(my_tasks):,}")
    
    if not my_tasks:
        print("✅ 没任务了！")
        return
    
    # 跑！
    BATCH = 50
    FOUND = 0; TOTAL = 0
    
    for i in range(0, len(my_tasks), BATCH):
        batch = my_tasks[i:i+BATCH]
        results = asyncio.run(run_batch(batch, conc=args.concurrency))
        
        # 写回 CSV
        from collections import defaultdict
        by_csv = defaultdict(list)
        for r in results:
            by_csv[r['csv_path']].append(r)
        
        for csv_path, items in by_csv.items():
            # 读 → 更新 → 写
            rows = []
            with open(csv_path, 'r', encoding='utf-8-sig', errors='replace') as f:
                reader = csv.DictReader(f)
                fieldnames = reader.fieldnames
                for row in reader:
                    rows.append(row)
            
            # 更新
            for item in items:
                for row in rows:
                    if row.get('place_url') == item['place_url']:
                        if item['phone_new'] and not row.get('phone','').strip():
                            row['phone'] = item['phone_new']
                            FOUND += 1
                        if item['website_new'] and not row.get('website','').strip():
                            row['website'] = item['website_new']
                        if item['email_new'] and not row.get('email','').strip():
                            row['email'] = item['email_new']
                        break
            
            # 写回
            with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)
        
        TOTAL += len(results)
        print(f"  [{TOTAL}/{len(my_tasks)}] Found phone: {FOUND} ({FOUND*100//max(TOTAL,1)}%)", flush=True)
        
        # 反爬休息
        time.sleep(random.uniform(0.5, 1.5))
    
    print(f"\n✅ 详情页补抓完成！")
    print(f"   总处理: {TOTAL:,}")
    print(f"   成功补到电话: {FOUND:,} ({FOUND*100//max(TOTAL,1)}%)")

if __name__ == '__main__':
    main()
