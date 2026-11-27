# -*- coding: utf-8 -*-
"""
英国海关官方贸易商数据 (uktradeinfo.com, HMRC, 免费公开)
纯 HTTP 下载 CSV API, 无需浏览器/登录。
HS code 覆盖: 锂电池/蓄电池/光伏/逆变器/电动两轮/电动汽车
输出: _trade_uk_traders.csv  (公司级聚合, Import/Export 标注)
抓一条存一批(flush), 公司去重。
"""
import os, csv, io, time, sys, json, urllib.request, urllib.error, gzip, zipfile
from urllib.parse import quote

BASE2 = r'.\whatsapp-chatgpt-master\客户数据'
OUT_CSV = os.path.join(BASE2, '_trade_uk_traders.csv')
RAW_DIR = os.path.join(BASE2, '_trade_uk_raw')
os.makedirs(RAW_DIR, exist_ok=True)

# 用户行业相关 HS 编码 (8位CN8, 兼容6位查询)
HS_CODES = {
    '850760': '锂离子蓄电池 (lithium-ion batteries)',
    '850780': '其他蓄电池 (other accumulators: nickel/flow/sodium etc.)',
    '850710': '铅酸起动电池 (lead-acid starter)',
    '850720': '铅酸其他电池 (lead-acid other)',
    '854143': '光伏电池组件 (photovoltaic modules, 2022+)',
    '854142': '光伏电池单片 (photovoltaic cells, 2022+)',
    '854140': '光伏电池组件旧编码 (PV, pre-2022)',
    '850440': '静止式变流器/逆变器 (static converters/inverters)',
    '871160': '电动两轮车 (electric motorcycles/bicycles with motor)',
    '870380': '纯电动汽车 (battery electric vehicles, 2022+)',
}
YEARS = [2026, 2025, 2024]  # API 可能支持年参数, 逐年试; 失败则用默认

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36')

def http_get(url, timeout=60):
    req = urllib.request.Request(url, headers={
        'User-Agent': UA,
        'Accept': 'text/csv,application/csv,text/plain,*/*',
        'Accept-Language': 'en-GB,en;q=0.9',
        'Referer': 'https://www.uktradeinfo.com/find-uk-traders/',
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
        if r.headers.get('Content-Encoding') == 'gzip':
            data = gzip.decompress(data)
        return data

def download(hs, year=None):
    fn = f'{hs} trader search results.csv'
    url = (f'https://www.uktradeinfo.com/umbraco/api/searchdownload/traders'
           f'?q={hs}&t=Traders%3a%3acommodity-code&filename={quote(fn)}')
    if year:
        url += f'&year={year}'
    raw = http_get(url)
    return raw

def norm_name(n):
    import re
    s = (n or '').upper()
    s = re.sub(r'[^A-Z0-9]+', '', s)
    s = s.replace('LIMITED', 'LTD').replace('COMPANY', 'CO').replace('PUBLICLTDCO', 'PLC')
    return s

def main():
    # 公司级聚合
    companies = {}   # key=norm(name+postcode) -> dict
    n_rows = 0; n_files = 0
    for hs, desc in HS_CODES.items():
        got = False
        for year in YEARS:
            try:
                raw = download(hs, year)
                if len(raw) < 200:
                    print(f'[uk] {hs} year={year}: 空 ({len(raw)}B)', flush=True)
                    continue
                # 校验是 CSV 而不是挑战页
                head = raw[:200].decode('utf-8', 'replace')
                if 'CompanyName' not in head:
                    print(f'[uk] {hs} year={year}: 非CSV ({len(raw)}B) {head[:80]}', flush=True)
                    continue
                rawp = os.path.join(RAW_DIR, f'{hs}_{year}.csv')
                with open(rawp, 'wb') as f:
                    f.write(raw)
                n_files += 1
                rows = parse_csv(raw, hs, desc, companies)
                n_rows += rows
                print(f'[uk] {hs} ({desc}) {year}: {rows} 行, 累计公司 {len(companies):,}', flush=True)
                got = True
                time.sleep(1.5)
                break  # 一个 HS 成功一次即可 (CSV 含多年?)
            except urllib.error.HTTPError as e:
                print(f'[uk] {hs} year={year}: HTTP {e.code}', flush=True)
                time.sleep(3)
            except Exception as e:
                print(f'[uk] {hs} year={year}: ERR {type(e).__name__} {e}', flush=True)
                time.sleep(3)
        if not got:
            print(f'[uk] {hs}: 全部年份失败, 跳过', flush=True)

    # 写输出
    fields = ['company', 'address', 'postcode', 'country', 'trade_types',
              'hs_codes', 'shipment_months', 'years', 'phone', 'website',
              'email', 'social_media', 'source']
    tmp = OUT_CSV + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for c in sorted(companies.values(), key=lambda x: (-x['_n'], x['company'])):
            w.writerow({
                'company': c['company'],
                'address': c['address'],
                'postcode': c['postcode'],
                'country': 'United Kingdom',
                'trade_types': '/'.join(sorted(c['types'])),
                'hs_codes': '|'.join(sorted(c['hs'])),
                'shipment_months': c['_n'],
                'years': f"{min(c['years'])}-{max(c['years'])}" if c['years'] else '',
                'phone': '', 'website': '', 'email': '', 'social_media': '',
                'source': 'UK_HMRC',
            })
            f.flush()
    os.replace(tmp, OUT_CSV)
    print(f'\n[uk] 完成: 读 {n_rows} 行 / {n_files} 个CSV -> {len(companies):,} 家英国公司', flush=True)
    print(f'[uk] 输出: {OUT_CSV}', flush=True)
    n_imp = sum(1 for c in companies.values() if 'Import' in c['types'])
    n_exp = sum(1 for c in companies.values() if 'Export' in c['types'])
    print(f'[uk] 进口商 {n_imp:,} / 出口商 {n_exp:,} (有重叠)', flush=True)

def parse_csv(raw, hs, desc, companies):
    import re
    text = raw.decode('utf-8-sig', 'replace')
    rd = csv.DictReader(io.StringIO(text))
    n = 0
    for row in rd:
        name = (row.get('CompanyName') or '').strip()
        if not name:
            continue
        tt = (row.get('TradeTypeDescription') or '').strip()
        pc = (row.get('PostCode') or '').strip()
        key = norm_name(name) + '|' + pc.replace(' ', '').upper()
        c = companies.get(key)
        if c is None:
            addr_parts = [row.get(f'Address{i}') or '' for i in range(1, 6)]
            addr = ', '.join(p.strip() for p in addr_parts if p and p.strip())
            c = {
                'company': name, 'address': addr, 'postcode': pc,
                'types': set(), 'hs': set(), 'years': set(), '_n': 0,
            }
            companies[key] = c
        if tt:
            c['types'].add(tt)
        c['hs'].add(hs)
        try:
            c['years'].add(int(row.get('Year')))
        except Exception:
            pass
        c['_n'] += 1
        n += 1
    return n

if __name__ == '__main__':
    main()
