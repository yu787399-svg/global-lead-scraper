"""
Global Company Collector — Per-Country CSV with Images
每抓一条立即 append 写入对应国家 CSV，支持增量续跑。
"""
import csv
import json
import os
import re
from datetime import datetime

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

# === 搜索词库 ===
SEARCH_CATEGORIES = {
    "electric_bike": [
        "electric bike shop", "ebike store", "electric bicycle dealer",
        "pedelec shop", "electric bike repair", "ebike rental",
    ],
    "escooter": [
        "electric scooter shop", "escooter dealer", "electric scooter repair",
        "e-scoter store",
    ],
    "energy_storage": [
        "energy storage company", "battery storage dealer",
        "solar battery shop", "lithium battery distributor",
        "储能 battery dealer", "energy storage system integrator",
    ],
    "solar": [
        "solar panel installer", "solar energy company", "solar dealer",
        "photovoltaic installer",
    ],
    "ev": [
        "electric vehicle dealer", "EV charging station", "electric car shop",
        "ev battery dealer",
    ],
}

# === 国家城市映射 ===
# 俄罗斯 — 首批重点城市
CITY_MAP = {
    "Russia": [
        "Moscow", "Saint Petersburg", "Novosibirsk", "Yekaterinburg",
        "Kazan", "Nizhny Novgorod", "Chelyabinsk", "Samara",
        "Omsk", "Rostov-on-Don", "Ufa", "Krasnoyarsk",
        "Voronezh", "Perm", "Volgograd", "Krasnodar",
        "Saratov", "Tyumen", "Tolyatti", "Izhevsk",
        "Barnaul", "Ulyanovsk", "Irkutsk", "Khabarovsk",
    ],
    "Ukraine": [
        "Kyiv", "Kharkiv", "Odesa", "Dnipro", "Donetsk",
        "Zaporizhzhia", "Lviv", "Kryvyi Rih",
    ],
    "Germany": [
        "Berlin", "Hamburg", "Munich", "Cologne", "Frankfurt",
        "Stuttgart", "Düsseldorf", "Leipzig", "Dortmund", "Essen",
    ],
    "France": [
        "Paris", "Marseille", "Lyon", "Toulouse", "Nice",
        "Nantes", "Strasbourg", "Montpellier", "Bordeaux", "Lille",
    ],
    "USA": [
        "New York", "Los Angeles", "Chicago", "Houston", "Phoenix",
        "Philadelphia", "San Antonio", "San Diego", "Dallas", "San Jose",
        "Austin", "Jacksonville", "Fort Worth", "Columbus", "Charlotte",
        "San Francisco", "Seattle", "Denver", "Boston", "Washington DC",
    ],
    "Brazil": [
        "Sao Paulo", "Rio de Janeiro", "Brasilia", "Salvador", "Fortaleza",
        "Belo Horizonte", "Manaus", "Curitiba", "Recife", "Porto Alegre",
    ],
    "India": [
        "Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai",
        "Kolkata", "Ahmedabad", "Pune", "Jaipur", "Lucknow",
    ],
    "Japan": [
        "Tokyo", "Osaka", "Kyoto", "Yokohama", "Nagoya",
        "Fukuoka", "Kawasaki", "Saitama", "Hiroshima", "Sendai",
    ],
    "Korea": [
        "Seoul", "Busan", "Incheon", "Daegu", "Daejeon",
        "Gwangju", "Suwon", "Ulsan", "Jeonju", "Jeju",
    ],
    "UAE": [
        "Dubai", "Abu Dhabi", "Sharjah", "Al Ain", "Ajman",
    ],
    "Australia": [
        "Sydney", "Melbourne", "Brisbane", "Perth", "Adelaide",
        "Gold Coast", "Canberra", "Newcastle",
    ],
    "Mexico": [
        "Mexico City", "Guadalajara", "Monterrey", "Puebla", "Tijuana",
        "León", "Juárez", "Cancún", "Mérida",
    ],
    "Indonesia": [
        "Jakarta", "Surabaya", "Bandung", "Medan", "Makassar",
        "Palembang", "Semarang", "Denpasar",
    ],
    "Thailand": [
        "Bangkok", "Chiang Mai", "Pattaya", "Phuket", "Hat Yai",
        "Nakhon Ratchasima",
    ],
    "Vietnam": [
        "Ho Chi Minh City", "Hanoi", "Da Nang", "Hai Phong", "Can Tho",
    ],
    "Philippines": [
        "Manila", "Quezon City", "Davao City", "Cebu City", "Zamboanga",
    ],
    "Egypt": [
        "Cairo", "Alexandria", "Giza", "Port Said", "Suez",
        "Luxor", "Aswan",
    ],
    "South Africa": [
        "Johannesburg", "Cape Town", "Durban", "Pretoria", "Port Elizabeth",
        "Bloemfontein",
    ],
    "Nigeria": [
        "Lagos", "Abuja", "Kano", "Ibadan", "Port Harcourt",
    ],
    "Kenya": [
        "Nairobi", "Mombasa", "Kisumu", "Nakuru", "Eldoret",
    ],
}

# 已排除: China (用户明确排除中国国内企业)
EXCLUDED_COUNTRIES = {"China", "Hong Kong", "Macau", "Taiwan"}

# 中国国内品牌黑名单
CHINA_BRANDS = [
    "yadea", "雅迪", "aima", "爱玛", "tailg", "台铃",
    "luyuan", "绿源", "xiaodao", "小刀", "xiaoniu", "小牛",
    "feige", "飞鸽", "fenghuang", "凤凰", "yongjiu", "永久",
    "byvin", "比德文", "supaq", "速派奇", "lankeleisi", "蓝克雷斯",
]

# === CSV 字段 ===
CSV_FIELDS = [
    "country", "city", "company", "phone", "email",
    "website", "category", "image_url", "address",
    "rating", "reviews", "source", "first_seen",
]


def get_csv_path(country_en: str) -> str:
    """获取某国家的 CSV 路径（国家子文件夹 + 自动创建目录）"""
    safe = re.sub(r'[^\w]', '_', country_en)
    country_dir = os.path.join(OUTPUT_DIR, safe)
    os.makedirs(country_dir, exist_ok=True)
    return os.path.join(country_dir, f"{safe}_ebike_energy.csv")


def csv_exists(country_en: str) -> bool:
    return os.path.exists(get_csv_path(country_en))


def load_existing_keys(country_en: str) -> set:
    """加载已有记录的去重键集合 (country, city, company, phone)"""
    keys = set()
    path = get_csv_path(country_en)
    if not os.path.exists(path):
        return keys
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                k = (
                    row.get("country", "").lower().strip(),
                    row.get("city", "").lower().strip(),
                    row.get("company", "").lower().strip(),
                    row.get("phone", "").strip(),
                )
                keys.add(k)
    except Exception:
        pass
    return keys


def append_records(country_en: str, records: list) -> dict:
    """
    追加记录到国家 CSV，自动去重 + 过滤中国品牌。
    返回 {"added": N, "skipped_dup": M, "skipped_brand": K}
    """
    if not records:
        return {"added": 0, "skipped_dup": 0, "skipped_brand": 0}

    path = get_csv_path(country_en)
    existing = load_existing_keys(country_en)
    file_exists = os.path.exists(path) and os.path.getsize(path) > 0

    added = skipped_dup = skipped_brand = 0
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(path, "a", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        if not file_exists:
            writer.writeheader()

        for r in records:
            company = (r.get("company") or "").strip()
            phone = (r.get("phone") or "").strip()

            # 1. 过滤空公司名
            if not company:
                continue

            # 2. 过滤中国国内品牌
            company_lower = company.lower()
            if any(b in company_lower for b in CHINA_BRANDS):
                skipped_brand += 1
                continue

            # 3. 去重
            key = (
                country_en.lower(),
                (r.get("city") or "").lower(),
                company_lower,
                phone,
            )
            if key in existing:
                skipped_dup += 1
                continue

            # 4. 写入
            row = {
                "country": country_en,
                "city": r.get("city", ""),
                "company": company,
                "phone": phone,
                "email": r.get("email", ""),
                "website": r.get("website", ""),
                "category": r.get("category", ""),
                "image_url": r.get("image_url", ""),
                "address": r.get("address", ""),
                "rating": r.get("rating", ""),
                "reviews": r.get("reviews", ""),
                "source": r.get("source", "google_maps"),
                "first_seen": now,
            }
            writer.writerow(row)
            existing.add(key)
            added += 1

    return {"added": added, "skipped_dup": skipped_dup, "skipped_brand": skipped_brand}


def get_country_stats(country_en: str) -> dict:
    """统计某国家 CSV 的条目数和电话覆盖率"""
    path = get_csv_path(country_en)
    if not os.path.exists(path):
        return {"total": 0, "with_phone": 0, "with_image": 0}
    total = with_phone = with_image = 0
    with open(path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            total += 1
            if row.get("phone", "").strip():
                with_phone += 1
            if row.get("image_url", "").strip():
                with_image += 1
    return {"total": total, "with_phone": with_phone, "with_image": with_image}


# === 电话解析正则 ===
PHONE_PATTERNS = [
    re.compile(r'[\+]?\d{1,3}[\s\.\-]?\(?\d{1,4}\)?[\s\.\-]?\d{1,4}[\s\.\-]?\d{3,9}'),
    re.compile(r'\(\d{2,5}\)\s*\d{3,4}[\s\.\-]?\d{4}'),
    re.compile(r'\+\d{10,15}'),
]


def extract_phone(text: str) -> str:
    """从文本中提取第一个有效电话号码"""
    if not text:
        return ""
    for pat in PHONE_PATTERNS:
        m = pat.search(text)
        if m:
            num = m.group().strip()
            digits = re.sub(r'\D', '', num)
            if len(digits) >= 7:
                return num
    return ""


if __name__ == "__main__":
    # 快速测试
    print("=== 国家城市 ===")
    for c, cities in CITY_MAP.items():
        print(f"  {c}: {len(cities)} 城")

    print(f"\n排除: {EXCLUDED_COUNTRIES}")
    print(f"CSV 输出目录: {OUTPUT_DIR}")

    # 检查已有 CSV
    for c in CITY_MAP:
        stats = get_country_stats(c)
        if stats["total"] > 0:
            print(f"  ✅ {c}: {stats['total']} 条 ({stats['with_phone']} 有电话, {stats['with_image']} 有图)")
        else:
            print(f"  ⏳ {c}: 尚未开始")
