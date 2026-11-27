"""Full pipeline: browser_use returns JSON → parse → append CSV with COMPLETE phones.
NO manual number editing — ever again!

Usage: 
  python bulk_import.py --city "Saint Petersburg" --json_file spb.json
  # or pipe JSON directly
  echo '{"count":10,"results":[...]}' | python bulk_import.py --city Moscow
"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import append_records, get_country_stats

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--country", default="Russia")
    parser.add_argument("--city", required=True)
    parser.add_argument("--category", default="electric_bike")
    parser.add_argument("--json_file", default=None)
    args = parser.parse_args()

    # Read JSON from file OR stdin
    if args.json_file:
        with open(args.json_file, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        raw = sys.stdin.read()
        data = json.loads(raw)

    results = data.get("results", [])
    print(f"\n[IMPORT] {args.city}: {len(results)} records from JSON")

    records = []
    for r in results:
        # COMPLETE phone — directly from browser_use, NO truncation, NO xx!
        phone = (r.get("phone") or "").strip()
        digits = phone.replace(/\D/g, "")
        if len(digits) < 7:
            phone = ""  # too short — skip garbage

        records.append({
            "company": (r.get("company") or "").strip()[:120],
            "phone": phone,
            "email": "",
            "website": "",
            "category": args.category,
            "image_url": (r.get("image_url") or "").strip(),
            "address": "",
            "rating": (r.get("rating") or "").strip(),
            "reviews": (r.get("reviews") or "").strip(),
            "source": "google_maps_russian_keywords",
            "first_seen": "",
        })

    res = append_records(args.country, records)
    s = get_country_stats(args.country)
    pct = round(100 * s["with_phone"] / s["total"], 1) if s["total"] else 0
    print(f"  → Added: {res['added']}, Dupes: {res['skipped_dup']}, Filtered: {res['skipped_brand']}")
    print(f"  → TOTAL Russia: {s['total']} | phone: {s['with_phone']} ({pct}%) | img: {s['with_image']}")

if __name__ == "__main__":
    main()
