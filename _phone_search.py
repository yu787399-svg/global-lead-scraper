"""批量搜索展会参展商联系方式 - 实际执行版"""
import json, re, os, sys, time

# 加载目标公司
with open('_phone_search_targets.json', 'r', encoding='utf-8') as f:
    targets = json.load(f)

print(f"共 {len(targets)} 家公司待搜索\n")

# 加载已有搜索结果（断点续搜）
result_file = '_phone_results_shows.json'
if os.path.exists(result_file):
    with open(result_file, 'r', encoding='utf-8') as f:
        results = json.load(f)
    done = {r['company'].lower() for r in results}
    print(f"已搜索 {len(results)} 家，断点续搜")
else:
    results = []
    done = set()

# 过滤已完成
pending = [t for t in targets if t['company'].lower() not in done]
print(f"剩余 {len(pending)} 家待搜索\n")

# ============ 电话/邮箱/官网提取 ============
PHONE_PATTERNS = [
    re.compile(r'\+?[1-9][\d\s\-\(\)\.]{7,18}\d'),
    re.compile(r'(?:phone|tel|telephone|call us|contact)[^\d+]*(\+?\d[\d\s\-\(\)\.]{6,}\d)', re.I),
]
EMAIL_PATTERN = re.compile(r'[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}')
WEBSITE_PATTERN = re.compile(r'https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(?:/[\w\-./?=&]*)?')

SKIP_DOMAINS = ['facebook.com', 'linkedin.com', 'twitter.com', 'instagram.com', 
                'youtube.com', 'wikipedia.org', 'github.com', 'aka.doubaocdn.com',
                'm.facebook.com', 'maps.google', 'google.com/search']

def extract_from_text(text):
    if not text:
        return set(), set(), set()
    
    phones = set()
    for pat in PHONE_PATTERNS:
        for m in pat.findall(text):
            if isinstance(m, tuple):
                m = m[0] if m else ''
            cleaned = re.sub(r'[^\d+]', '', m)
            if 7 <= len(cleaned) <= 20:
                phones.add(m.strip())
    
    emails = set(e.lower() for e in EMAIL_PATTERN.findall(text) 
                 if not any(kw in e.lower() for kw in ['example', 'test@', 'placeholder', '@domain', 'yourcompany']))
    
    websites = set()
    for w in WEBSITE_PATTERN.findall(text):
        if not any(d in w.lower() for d in SKIP_DOMAINS):
            # 去掉路径，保留域名
            match = re.match(r'(https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})', w)
            if match:
                websites.add(match.group(1))
    
    return phones, emails, websites


def search_one(company, country=''):
    """返回搜索查询词"""
    short = re.sub(r'\s*(?:Inc|Ltd|LLC|Co|GmbH|AG|SA|NV|Ltda|Corp|Group|Corp\.|Holding|BV|AB|Oy|SAU)\.?$', '', company, flags=re.I).strip()
    
    queries = []
    if country:
        queries.append(f'"{company}" {country} phone email contact')
        if short != company:
            queries.append(f'"{short}" {country} contact details')
    else:
        queries.append(f'"{company}" phone email website')
        if short != company:
            queries.append(f'"{short}" contact phone')
    
    return queries[:2]  # 每家最多2次搜索


# ============ 主循环 ============
def save_results():
    with open(result_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

# 输出接下来要搜索的公司列表，让主进程分批搜索
BATCH_SIZE = 30
batch = pending[:BATCH_SIZE]

print(f"=== 本批次要搜索的 {len(batch)} 家公司 ===\n")
for i, t in enumerate(batch):
    qs = search_one(t['company'], t.get('country', ''))
    print(f"[{i+1:2d}] {t['company'][:55]:55s} | {t.get('country',''):15s}")
    for q in qs:
        print(f"      Q: {q}")
    t['_queries'] = qs

print(f"\n共 {len(batch)} 家待搜索。开始 WebSearch...")
