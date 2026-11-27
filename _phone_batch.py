"""
批量搜索展会参展商联系方式（电话、邮箱、官网）
昨日展会数据里有约 500+ 公司没有联系方式，需要批量搜索
"""
import json, os, glob, re, time, sys

# ============ 第1步：收集待搜索公司 ============
def collect_targets():
    all_companies = []
    show_dir = '_show_results'
    
    for f in sorted(glob.glob(os.path.join(show_dir, '*.json'))):
        fname = os.path.basename(f)
        with open(f, encoding='utf-8') as fp:
            data = json.load(fp)
        for item in data:
            co = (item.get('company') or '').strip()
            if not co:
                continue
            all_companies.append({
                'company': co,
                'country': item.get('country', ''),
                'source': fname,
                'phone': item.get('phone', '') or '',
                'email': item.get('email', '') or '',
                'website': item.get('website', '') or '',
                'category': item.get('category', '') or '',
                'booth': item.get('booth', '') or '',
            })
    
    # 去重（公司名+国家）
    seen = set()
    unique = []
    for c in all_companies:
        key = (c['company'].lower(), c['country'].lower())
        if key not in seen:
            seen.add(key)
            unique.append(c)
    
    no_contact = [c for c in unique if not c['phone'] and not c['email'] and not c['website']]
    
    print(f'昨日展会公司总数(去重): {len(unique)}')
    print(f'已有联系方式: {len(unique) - len(no_contact)}')
    print(f'缺失联系方式: {len(no_contact)}')
    
    with open('_phone_search_targets.json', 'w', encoding='utf-8') as f:
        json.dump(no_contact, f, ensure_ascii=False, indent=2)
    
    # 按国家分组看分布
    by_country = {}
    for c in no_contact:
        cc = c['country'] or 'Unknown'
        by_country.setdefault(cc, []).append(c)
    
    print(f'\n=== 待搜索公司按国家分布 (TOP 15) ===')
    for cc, lst in sorted(by_country.items(), key=lambda x: -len(x[1]))[:15]:
        print(f'  {cc:20s}: {len(lst):3d}')
    
    return no_contact


# ============ 第2步：生成搜索查询 ============
def make_search_queries(company, country=''):
    """为每家公司生成多个搜索查询"""
    queries = []
    # 基础搜索：公司名 + country + phone/contact
    if country:
        queries.append(f'"{company}" {country} phone contact')
        queries.append(f'"{company}" {country} official website')
    else:
        queries.append(f'"{company}" phone contact email')
        queries.append(f'"{company}" official website')
    # 简化搜索
    short = re.sub(r'\s*(Inc|Ltd|LLC|Co|GmbH|AG|SA|NV|Ltda|Corp|Group|Corp\.|Holding)\.?$', '', company, flags=re.I)
    if short != company:
        queries.append(f'"{short}" {country} contact')
    return list(dict.fromkeys(queries))  # 去重保序


# ============ 第3步：从WebSearch结果中提取联系信息 ============
PHONE_PATTERNS = [
    re.compile(r'\+?\d[\d\s\-\(\)\.]{6,}\d'),  # 通用电话
    re.compile(r'phone[:\s]*(\+?\d[\d\s\-\(\)\.]{6,}\d)', re.I),
    re.compile(r'tel[:\s]*(\+?\d[\d\s\-\(\)\.]{6,}\d)', re.I),
    re.compile(r'telephone[:\s]*(\+?\d[\d\s\-\(\)\.]{6,}\d)', re.I),
    re.compile(r'call\s+us[:\s]*(\+?\d[\d\s\-\(\)\.]{6,}\d)', re.I),
]

EMAIL_PATTERN = re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+')
WEBSITE_PATTERN = re.compile(r'https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')


def extract_contacts(text):
    """从文本中提取电话、邮箱、网站"""
    phones = set()
    for pat in PHONE_PATTERNS:
        matches = pat.findall(text) if pat.groups() else pat.findall(text)
        for m in matches:
            if isinstance(m, tuple):
                m = m[0] if m else ''
            # 过滤太短/太长
            cleaned = re.sub(r'[^\d+]', '', m)
            if len(cleaned) >= 7 and len(cleaned) <= 20:
                phones.add(m.strip())
    
    emails = set(EMAIL_PATTERN.findall(text))
    # 过滤明显的垃圾邮箱
    emails = {e for e in emails if not any(kw in e.lower() for kw in ['example', 'test@', 'placeholder', 'domain.com'])}
    
    websites = set(WEBSITE_PATTERN.findall(text))
    # 过滤社交媒体和图片
    skip_domains = ['facebook.com', 'linkedin.com', 'twitter.com', 'instagram.com', 
                    'youtube.com', 'aka.doubaocdn.com', 'wikipedia.org', 'github.com']
    websites = {w for w in websites if not any(d in w.lower() for d in skip_domains)}
    
    return list(phones), list(emails), list(websites)


if __name__ == '__main__':
    targets = collect_targets()
    print(f'\n准备好 {len(targets)} 家公司待搜索。')
    print('运行搜索: python _phone_batch.py search [start_idx] [count]')
    print('导出结果: python _phone_batch.py export')
