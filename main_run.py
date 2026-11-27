"""
main_run.py — 接收 browser_use 返回的 JSON，解析后追加写入国家 CSV。
用法: python main_run.py --country Russia --city Moscow --category electric_bike --json '[{"company":"...",...}]'
或者: python main_run.py --file extracted.json
"""
import argparse
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import append_records, get_country_stats, get_csv_path


def run(country: str, city: str, category: str, records: list):
    """处理一批记录"""
    # 补充 city 和 category 字段
    for r in records:
        r.setdefault("city", city)
        r.setdefault("category", category)
        r.setdefault("source", "google_maps")

    stats = append_records(country, records)
    total = get_country_stats(country)

    print(f"\n{'='*60}")
    print(f"  国家: {country} | 城市: {city} | 品类: {category}")
    print(f"  新增: {stats['added']} | 去重跳过: {stats['skipped_dup']} | 品牌过滤: {stats['skipped_brand']}")
    print(f"  当前 {country} 总计: {total['total']} 条 ({total['with_phone']} 有电话, {total['with_image']} 有图)")
    print(f"  输出文件: {get_csv_path(country)}")
    print(f"{'='*60}\n")

    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--country", required=True, help="国家英文名 (如 Russia)")
    parser.add_argument("--city", required=True, help="城市英文名 (如 Moscow)")
    parser.add_argument("--category", default="electric_bike", help="品类")
    parser.add_argument("--json", help="直接传入 JSON 字符串")
    parser.add_argument("--file", help="从 JSON 文件读取")
    args = parser.parse_args()

    records = []
    if args.file and os.path.exists(args.file):
        with open(args.file, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict) and "results" in data:
                records = data["results"]
            elif isinstance(data, list):
                records = data
    elif args.json:
        try:
            data = json.loads(args.json)
            if isinstance(data, dict) and "results" in data:
                records = data["results"]
            elif isinstance(data, list):
                records = data
        except json.JSONDecodeError:
            print("JSON 解析失败")
            sys.exit(1)

    run(args.country, args.city, args.category, records)
