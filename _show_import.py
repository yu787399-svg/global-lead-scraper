"""
展会参展商数据导入器
读取browser_use抓取的JSON数据，自动识别参展商国家，写入对应国家CSV
"""
import json, os, sys, csv
from country_collector import append_records, CSV_FIELDS

# 国家名映射（与_batch_shows.py保持一致）
COUNTRY_ALIASES = {
    "usa": "United_States", "united states": "United_States", "america": "United_States",
    "germany": "Germany", "deutschland": "Germany",
    "india": "India", "france": "France",
    "united kingdom": "United_Kingdom", "uk": "United_Kingdom", "britain": "United_Kingdom",
    "japan": "Japan", "russia": "Russia", "russian federation": "Russia",
    "spain": "Spain", "italy": "Italy", "canada": "Canada", "australia": "Australia",
    "brazil": "Brazil", "south korea": "South_Korea", "korea": "South_Korea", "republic of korea": "South_Korea",
    "poland": "Poland", "thailand": "Thailand", "vietnam": "Vietnam",
    "indonesia": "Indonesia", "malaysia": "Malaysia", "philippines": "Philippines",
    "singapore": "Singapore", "netherlands": "Netherlands", "belgium": "Belgium",
    "switzerland": "Switzerland", "austria": "Austria", "sweden": "Sweden",
    "norway": "Norway", "denmark": "Denmark", "finland": "Finland",
    "portugal": "Portugal", "greece": "Greece", "ireland": "Ireland",
    "czech republic": "Czech_Republic", "czechia": "Czech_Republic",
    "turkey": "Turkey", "türkiye": "Turkey", "mexico": "Mexico",
    "argentina": "Argentina", "south africa": "South_Africa", "egypt": "Egypt",
    "uae": "United_Arab_Emirates", "united arab emirates": "United_Arab_Emirates",
    "saudi arabia": "Saudi_Arabia", "qatar": "Qatar", "israel": "Israel", "iran": "Iran",
    "ukraine": "Ukraine", "romania": "Romania", "hungary": "Hungary",
    "bulgaria": "Bulgaria", "croatia": "Croatia", "serbia": "Serbia",
    "slovakia": "Slovakia", "slovenia": "Slovenia", "lithuania": "Lithuania",
    "latvia": "Latvia", "estonia": "Estonia", "iceland": "Iceland",
    "luxembourg": "Luxembourg", "malta": "Malta", "cyprus": "Cyprus",
    "chile": "Chile", "colombia": "Colombia", "peru": "Peru", "venezuela": "Venezuela",
    "kenya": "Kenya", "nigeria": "Nigeria", "morocco": "Morocco", "ghana": "Ghana",
    "tunisia": "Tunisia", "algeria": "Algeria", "pakistan": "Pakistan",
    "bangladesh": "Bangladesh", "sri lanka": "Sri_Lanka", "nepal": "Nepal",
    "myanmar": "Myanmar", "cambodia": "Cambodia", "laos": "Laos",
    "new zealand": "New_Zealand", "taiwan": "Taiwan", "hong kong": "Hong_Kong",
    "china": "China", "macau": "Macau",
}

# 排除的国家（中国相关）
EXCLUDED_COUNTRIES = {"china", "hong kong", "macau", "taiwan", "中国", "香港", "澳门", "台湾"}

# 中国品牌黑名单
CHINA_BRANDS = [
    "yadea", "雅迪", "aima", "爱玛", "tailg", "台铃",
    "luyuan", "绿源", "xiaodao", "小刀", "xiaoniu", "小牛",
    "feige", "飞鸽", "fenghuang", "凤凰", "yongjiu", "永久",
    "byvin", "比德文", "supaq", "速派奇", "lankeleisi", "蓝克雷斯",
    "catl", "宁德时代", "byd", "比亚迪", "geely", "吉利",
    "guoxuan", "国轩", "calb", "中创新航", "sunwoda", "欣旺达",
    "lishen", "力神", "reepower", "瑞浦", "sungrow", "阳光电源",
    "huawei", "华为", "avatar", "avatr", "阿维塔", "hongqi", "红旗",
    "leapmotor", "零跑", "xpeng", "小鹏", "nio", "蔚来", "li auto", "理想",
    "changan", "长安", "great wall", "长城", "jac", "江淮", "saic", "上汽",
    "faw", "一汽", "gac", "广汽", "brilliance", "华晨", "dongfeng", "东风",
    "chery", "奇瑞", "jetour", "捷途",
]


def normalize_country(raw: str) -> str:
    """标准化国家名"""
    if not raw:
        return ""
    c = raw.strip().lower()
    # 直接匹配别名
    if c in COUNTRY_ALIASES:
        return COUNTRY_ALIASES[c]
    # 尝试包含匹配
    for alias, std in COUNTRY_ALIASES.items():
        if alias in c:
            return std
    # 如果raw本身就是标准格式（下划线）
    return raw.strip().replace(" ", "_")


def is_excluded_country(country_raw: str) -> bool:
    """是否为排除国家"""
    if not country_raw:
        return False
    c = country_raw.strip().lower()
    return any(ex in c for ex in EXCLUDED_COUNTRIES)


def is_china_brand(company: str) -> bool:
    """是否为中国品牌"""
    if not company:
        return False
    c = company.strip().lower()
    return any(b in c for b in CHINA_BRANDS)


def extract_json(text: str):
    """从文本中提取JSON数组"""
    import re
    # 尝试找 [ ... ] 数组
    # 先找第一个 [ 和最后一个 ]
    start = text.find("[")
    end = text.rfind("]")
    if start >= 0 and end > start:
        try:
            return json.loads(text[start:end + 1])
        except:
            pass
    # 尝试找 { ... } 单个对象
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        try:
            obj = json.loads(text[start:end + 1])
            if isinstance(obj, list):
                return obj
            return [obj]
        except:
            pass
    return None


def import_show_data(data, show_name="", source_file=""):
    """
    导入展会数据
    data: list of dict 或 单个dict
    """
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        return {"error": "data must be list or dict", "added": 0}

    # 按国家分组
    country_records = {}
    stats = {
        "total": len(data),
        "parsed": 0,
        "excluded_country": 0,
        "excluded_brand": 0,
        "no_country": 0,
        "by_country": {},
    }

    for item in data:
        if not isinstance(item, dict):
            continue
        company = (item.get("company") or item.get("name") or "").strip()
        if not company:
            continue

        country_raw = (item.get("country") or item.get("country_name") or item.get("nation") or "").strip()

        # 排除中国相关
        if is_excluded_country(country_raw):
            stats["excluded_country"] += 1
            continue
        if is_china_brand(company):
            stats["excluded_brand"] += 1
            continue

        country = normalize_country(country_raw)
        if not country:
            stats["no_country"] += 1
            # 尝试从公司网站推断？暂时跳过
            continue

        # 构建记录
        record = {
            "city": item.get("city", "") or item.get("city_name", "") or "",
            "company": company,
            "phone": item.get("phone", "") or item.get("tel", "") or "",
            "email": item.get("email", "") or item.get("mail", "") or "",
            "website": item.get("website", "") or item.get("url", "") or item.get("web", "") or "",
            "category": item.get("category", "") or item.get("product", "") or item.get("products", "") or "",
            "address": item.get("address", "") or "",
            "source": f"show:{show_name}" if show_name else "show_exhibitor",
        }
        # 如果有展位号，附加到address或category
        booth = item.get("booth", "") or item.get("booth_number", "") or item.get("stand", "")
        if booth:
            if record["address"]:
                record["address"] = f"{record['address']} | Booth: {booth}"
            else:
                record["address"] = f"Booth: {booth}"

        country_records.setdefault(country, []).append(record)
        stats["parsed"] += 1

    # 按国家写入CSV
    total_added = total_dup = total_brand = 0
    for country, records in country_records.items():
        result = append_records(country, records)
        added = result["added"]
        total_added += added
        total_dup += result["skipped_dup"]
        total_brand += result["skipped_brand"]
        stats["by_country"][country] = {
            "added": added,
            "skipped_dup": result["skipped_dup"],
            "input": len(records),
        }
        print(f"  {country}: +{added} (dup:{result['skipped_dup']}) from {len(records)} exhibitors")

    stats["added"] = total_added
    stats["skipped_dup"] = total_dup
    stats["skipped_brand"] = total_brand
    print(f"\nShow Import Summary [{show_name}]:")
    print(f"  Total input: {stats['total']}")
    print(f"  Parsed: {stats['parsed']}")
    print(f"  Added: {stats['added']}")
    print(f"  Skipped (dup): {stats['skipped_dup']}")
    print(f"  Skipped (brand): {stats['skipped_brand']}")
    print(f"  Excluded country: {stats['excluded_country']}")
    print(f"  No country: {stats['no_country']}")
    print(f"  Countries covered: {len(stats['by_country'])}")
    return stats


def import_from_file(filepath, show_name=""):
    """从文件导入展会数据（JSON或文本）"""
    print(f"\n=== Importing from {filepath} ===")
    with open(filepath, "r", encoding="utf-8") as f:
        text = f.read()
    data = extract_json(text)
    if data is None:
        print(f"ERROR: No JSON found in {filepath}")
        return {"error": "no json", "added": 0}
    if not show_name:
        show_name = os.path.basename(filepath)
    return import_show_data(data, show_name=show_name, source_file=filepath)


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    # 支持命令行参数：python _show_import.py <file1> <file2> ...
    if len(sys.argv) > 1:
        files = sys.argv[1:]
    else:
        # 默认导入 _show_results 目录下所有文件
        show_dir = "_show_results"
        if os.path.exists(show_dir):
            files = [os.path.join(show_dir, f) for f in os.listdir(show_dir)
                     if f.endswith(".json") or f.endswith(".txt")]
        else:
            # 查找根目录下的 _show_*.txt 或 _show_*.json
            files = [f for f in os.listdir(".")
                     if f.startswith("_show_") and (f.endswith(".txt") or f.endswith(".json"))]

    if not files:
        print("No show result files found. Place results in _show_results/ or as _show_*.txt")
        sys.exit(0)

    print(f"Found {len(files)} files to import")
    grand_added = 0
    for f in sorted(files):
        result = import_from_file(f)
        grand_added += result.get("added", 0)

    print(f"\n{'='*60}")
    print(f"GRAND TOTAL ADDED: {grand_added}")
    print(f"{'='*60}")
