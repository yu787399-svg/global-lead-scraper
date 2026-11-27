"""
升级版 import pipeline — 支持 email / website / 关门过滤
用法和之前一样，自动兼容新老数据
"""
import sys, os, argparse, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import append_records, get_country_stats, get_csv_path

# 邮箱正则
EMAIL_RE = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
# 官网正则
WEBSITE_RE = re.compile(r'(?:https?://)?(?:www\.)?([a-zA-Z0-9][a-zA-Z0-9.-]*\.[a-zA-Z]{2,})')

def parse_data(text: str):
    """解析格式: company|phone|rating|reviews|email|website (后2个可选)"""
    records = []
    for line in text.strip().split("\n"):
        line = line.strip()
        if not line or "|" not in line:
            continue
        parts = line.split("|")
        company = parts[0].strip() if len(parts) > 0 else ""
        phone = parts[1].strip() if len(parts) > 1 else ""
        rating = parts[2].strip() if len(parts) > 2 else ""
        reviews = parts[3].strip() if len(parts) > 3 else ""
        email = parts[4].strip() if len(parts) > 4 else ""
        website = parts[5].strip() if len(parts) > 5 else ""
        if not company or len(company) < 3:
            continue
        records.append({
            "company": company[:120],
            "phone": phone,
            "rating": rating,
            "reviews": reviews,
            "email": email,
            "website": website,
        })
    return records

def extract_email_website_from_text(text: str):
    """从 GMaps 完整 innerText 里尝试提取邮箱和官网"""
    email = ""
    website = ""
    m = EMAIL_RE.search(text)
    if m:
        email = m.group()
    m2 = WEBSITE_RE.search(text)
    if m2:
        w = m2.group(0)
        if w.startswith("http"):
            website = w
        elif not w.startswith("@") and "." in w and not w.startswith("+"):
            website = w if w.startswith("www.") else "www." + w
    return email, website

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--country", required=True)
    p.add_argument("--city", required=True)
    p.add_argument("--category", required=True)
    p.add_argument("--data", default=None)
    p.add_argument("--stdin", action="store_true")
    args = p.parse_args()

    if args.stdin:
        raw = sys.stdin.read()
    else:
        raw = args.data or ""

    records = parse_data(raw)
    if not records:
        print(f"[SKIP] {args.country}/{args.city}/{args.category} → 0 valid")
        return

    for r in records:
        r["city"] = args.city
        r["category"] = args.category

    result = append_records(args.country, records)
    s = get_country_stats(args.country)
    csv_path = get_csv_path(args.country)
    email_count = sum(1 for r in records if r.get("email"))
    web_count = sum(1 for r in records if r.get("website"))
    print(f"[OK] {args.country}/{args.city}/{args.category}: +{result['added']} (dup:{result['skipped_dup']})")
    if email_count or web_count:
        print(f"     email:{email_count} website:{web_count}")
    print(f"     → {csv_path} | country: {s['total']} shops | {s['with_phone']} phones")

if __name__ == "__main__":
    main()
