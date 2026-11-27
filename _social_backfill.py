# -*- coding: utf-8 -*-
"""社媒专项补抓: 历史已补全记录中无社媒的公司 → DuckDuckGo/Bing 搜索补社媒
抓一条存一条(flush+fsync), 已补跳过(_social_done.log)
用法: python _social_backfill.py --process-id 0 --total-processes 1 --concurrency 3
"""
import os, re, sys, gc, csv, time, ctypes, asyncio, random, argparse

BASE = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, BASE)
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright'))

from _enrich_details import (pick_social_from_html, search_social, free_ram_gb,
                             mem_guard, UAS, LAUNCH)

DONE_LOG = os.path.join(BASE, '_social_done.log')
OUT_CSV = os.path.join(BASE, '_social_backfill_p{}.csv')
FIELDS = ['company', 'country', 'place_url', 'website', 'social_media', 'source']


def log(msg):
    print(msg, flush=True)


def load_todo(process_id, total_processes):
    """读所有详情分片, 取 social_media 为空的记录, 有官网的优先"""
    import glob
    done = set()
    if os.path.exists(DONE_LOG):
        try:
            with open(DONE_LOG, 'r', encoding='utf-8', errors='replace') as f:
                done = {l.split('|')[0].strip() for l in f if l.strip()}
        except Exception:
            pass
    todo_with_site, todo_no_site = [], []
    for enr in sorted(glob.glob(os.path.join(BASE, '_details_enriched_p*.csv'))):
        try:
            with open(enr, 'r', encoding='utf-8-sig', errors='replace') as f:
                for r in csv.DictReader(f):
                    pu = (r.get('place_url') or '').strip()
                    co = (r.get('company') or '').strip()
                    if not pu or not co or pu in done:
                        continue
                    if (r.get('social_media') or '').strip():
                        continue
                    item = {'company': co, 'country': (r.get('country') or '').strip(),
                            'place_url': pu, 'website': (r.get('website') or '').strip()}
                    if item['website'].startswith('http'):
                        todo_with_site.append(item)
                    else:
                        todo_no_site.append(item)
        except Exception as e:
            log(f'  读取失败 {enr}: {e}')
    # 去重 (place_url)
    seen = set(); w, n = [], []
    for x in todo_with_site:
        if x['place_url'] not in seen:
            seen.add(x['place_url']); w.append(x)
    for x in todo_no_site:
        if x['place_url'] not in seen:
            seen.add(x['place_url']); n.append(x)
    # 有官网优先, 再分片
    all_items = w + n
    sharded = all_items[process_id::total_processes]
    return sharded


def write_row(pid, row):
    path = OUT_CSV.format(pid)
    new = not os.path.exists(path) or os.path.getsize(path) == 0
    with open(path, 'a', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)
        f.flush()
        try: os.fsync(f.fileno())
        except Exception: pass


def mark_done(pu):
    try:
        with open(DONE_LOG, 'a', encoding='utf-8') as f:
            f.write(pu + '\n')
    except Exception:
        pass


async def run(concurrency, process_id, total_processes, base):
    global BASE, DONE_LOG, OUT_CSV
    BASE = os.path.abspath(base)
    DONE_LOG = os.path.join(BASE, '_social_done.log')
    OUT_CSV = os.path.join(BASE, '_social_backfill_p{}.csv')
    from playwright.async_api import async_playwright
    targets = load_todo(process_id, total_processes)
    total = len(targets)
    log(f"[social pid{process_id}/{total_processes}] 待补社媒: {total:,} 条 | 并发 {concurrency}")
    if total == 0:
        return
    n_hit = n_done = 0
    t0 = time.time()
    BROWSER_RESTART = 100
    async with async_playwright() as p:
        browser = None
        for bi in range(0, total, BROWSER_RESTART):
            if browser:
                try: await browser.close()
                except Exception: pass
                browser = None; gc.collect(); mem_guard(2.5)
            browser = await p.chromium.launch(headless=True, args=LAUNCH)
            ctx = await browser.new_context(
                viewport={'width': 1100, 'height': 850},
                user_agent=random.choice(UAS), locale='en-US')
            await ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
            await ctx.route('**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf,mp4,webm,mp3,ico,css}',
                            lambda r: r.abort())
            sem = asyncio.Semaphore(concurrency)
            chunk = targets[bi:bi + BROWSER_RESTART]

            async def one(t):
                nonlocal n_hit, n_done
                async with sem:
                    sm = ''
                    try:
                        sm = await search_social(ctx, t['company'])
                    except Exception:
                        pass
                    if sm:
                        n_hit += 1
                        write_row(process_id, {'company': t['company'], 'country': t['country'],
                                               'place_url': t['place_url'], 'website': t['website'],
                                               'social_media': sm, 'source': 'search_backfill'})
                    mark_done(t['place_url'])
                    n_done += 1
                    if n_done % 50 == 0:
                        el = time.time() - t0
                        rate = n_done / el if el > 0 else 0
                        log(f"  pid{process_id} {n_done:,}/{total:,} | 命中 {n_hit:,} "
                            f"({n_hit*100//max(n_done,1)}%) | {rate:.1f}/s "
                            f"| RAM {free_ram_gb():.1f}G")

            for ci in range(0, len(chunk), concurrency * 2):
                batch = chunk[ci:ci + concurrency * 2]
                await asyncio.gather(*[asyncio.wait_for(one(t), timeout=25) for t in batch],
                                     return_exceptions=True)
    log(f"[social pid{process_id}] 完成: {n_done:,} | 命中 {n_hit:,}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default=BASE)
    ap.add_argument('--concurrency', type=int, default=3)
    ap.add_argument('--process-id', type=int, default=0)
    ap.add_argument('--total-processes', type=int, default=1)
    args = ap.parse_args()
    asyncio.run(run(args.concurrency, args.process_id, args.total_processes, args.base))


if __name__ == '__main__':
    main()
