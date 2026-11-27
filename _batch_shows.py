"""
展会参展商名录批次生成器
最高效数据源：单个展会覆盖30+国家、200-1000+企业，结构化数据
"""
import json, os

# 已发现的主要电动车/储能展会参展商目录URL
# 优先级基于数据可得性和质量
SHOWS = [
    {
        "id": "battery_show_india",
        "name": "The Battery Show India 2025",
        "location": "New Delhi, Greater Noida, India",
        "date": "2025",
        "exhibitors": "300+",
        "urls": [
            "https://www.thebatteryshowindia.com/exhibitors-list",
            "https://www.thebatteryshowindia.com/exhibitors-profile-2025",
        ],
        "priority": 1,  # 有完整可抓取纯文本列表
    },
    {
        "id": "re_plus_storage",
        "name": "RE+ Renewable Energy Storage",
        "location": "Anaheim, USA",
        "date": "2025",
        "exhibitors": "1350+ / 170+ countries",
        "urls": [
            "https://re-plus.events/storage/exhibitors/",
            "https://www.re-plus.com/pt/exhibitors/",
        ],
        "priority": 2,  # 专用储能展商页面
    },
    {
        "id": "ees_europe",
        "name": "ees Europe + Intersolar Europe",
        "location": "Munich, Germany",
        "date": "2026.06.23-25",
        "exhibitors": "1200+ / 45 countries",
        "urls": [
            "https://www.jdfair.com/d/1108.html",
            "https://meet-crux.com/expohub/guides/buyer/exp-2026-intersolar-europe-exhibitor-directory",
        ],
        "priority": 3,  # 完整展商名录含国家和展位号
    },
    {
        "id": "battery_show_na_german",
        "name": "The Battery Show North America - German Pavilion",
        "location": "Detroit, USA",
        "date": "2026.10.12-15",
        "exhibitors": "1300+",
        "urls": [
            "https://batterynorthamerica.german-pavilion.com/en/sites/exhibitors",
        ],
        "priority": 4,  # 详细德国展商列表
    },
    {
        "id": "evs36",
        "name": "EVS36 Electric Vehicle Symposium",
        "location": "Long Beach, USA",
        "date": "2026.06.21-24",
        "exhibitors": "EV industry",
        "urls": [
            "https://evs36.com/sponsors-exhibitors/",
        ],
        "priority": 5,
    },
    {
        "id": "iaa_mobility",
        "name": "IAA Mobility Munich",
        "location": "Munich, Germany",
        "date": "2025",
        "exhibitors": "748 (China 116, Korea 58)",
        "urls": [
            "https://www.iaa-mobility.com/en/exhibitors",
        ],
        "priority": 6,
    },
    {
        "id": "automechanika_frankfurt",
        "name": "Automechanika Frankfurt EV Expo",
        "location": "Frankfurt, Germany",
        "date": "2026",
        "exhibitors": "includes BYD/GEELY/CATL/AVATR/HONGQI",
        "urls": [
            "https://automechanika.messefrankfurt.com/frankfurt/en/exhibitor-products.html",
        ],
        "priority": 7,
    },
    {
        "id": "eworld_essen",
        "name": "E-world energy & water Essen",
        "location": "Essen, Germany",
        "date": "2025",
        "exhibitors": "energy & water",
        "urls": [
            "https://www.e-world-essen.com/en/Exhibitors",
        ],
        "priority": 8,
    },
]

# 国家名映射（展会可能用不同名称）
COUNTRY_ALIASES = {
    "usa": "United_States",
    "united states": "United_States",
    "america": "United_States",
    "germany": "Germany",
    "deutschland": "Germany",
    "india": "India",
    "france": "France",
    "united kingdom": "United_Kingdom",
    "uk": "United_Kingdom",
    "britain": "United_Kingdom",
    "japan": "Japan",
    "russia": "Russia",
    "russian federation": "Russia",
    "spain": "Spain",
    "italy": "Italy",
    "canada": "Canada",
    "australia": "Australia",
    "brazil": "Brazil",
    "south korea": "South_Korea",
    "korea": "South_Korea",
    "republic of korea": "South_Korea",
    "poland": "Poland",
    "thailand": "Thailand",
    "vietnam": "Vietnam",
    "indonesia": "Indonesia",
    "malaysia": "Malaysia",
    "philippines": "Philippines",
    "singapore": "Singapore",
    "netherlands": "Netherlands",
    "belgium": "Belgium",
    "switzerland": "Switzerland",
    "austria": "Austria",
    "sweden": "Sweden",
    "norway": "Norway",
    "denmark": "Denmark",
    "finland": "Finland",
    "portugal": "Portugal",
    "greece": "Greece",
    "ireland": "Ireland",
    "czech republic": "Czech_Republic",
    "czechia": "Czech_Republic",
    "turkey": "Turkey",
    "türkiye": "Turkey",
    "mexico": "Mexico",
    "argentina": "Argentina",
    "south africa": "South_Africa",
    "egypt": "Egypt",
    "uae": "United_Arab_Emirates",
    "united arab emirates": "United_Arab_Emirates",
    "saudi arabia": "Saudi_Arabia",
    "qatar": "Qatar",
    "israel": "Israel",
    "iran": "Iran",
    "ukraine": "Ukraine",
    "romania": "Romania",
    "hungary": "Hungary",
    "bulgaria": "Bulgaria",
    "croatia": "Croatia",
    "serbia": "Serbia",
    "slovakia": "Slovakia",
    "slovenia": "Slovenia",
    "lithuania": "Lithuania",
    "latvia": "Latvia",
    "estonia": "Estonia",
    "iceland": "Iceland",
    "luxembourg": "Luxembourg",
    "malta": "Malta",
    "cyprus": "Cyprus",
    "chile": "Chile",
    "colombia": "Colombia",
    "peru": "Peru",
    "venezuela": "Venezuela",
    "kenya": "Kenya",
    "nigeria": "Nigeria",
    "morocco": "Morocco",
    "ghana": "Ghana",
    "tunisia": "Tunisia",
    "algeria": "Algeria",
    "pakistan": "Pakistan",
    "bangladesh": "Bangladesh",
    "sri lanka": "Sri_Lanka",
    "nepal": "Nepal",
    "myanmar": "Myanmar",
    "cambodia": "Cambodia",
    "laos": "Laos",
    "taiwan": "Taiwan",  # 会被过滤
    "hong kong": "Hong_Kong",  # 会被过滤
    "china": "China",  # 会被过滤
}

# 中国品牌黑名单（展会可能出现）
CHINA_BRANDS_EXTENDED = [
    "yadea", "雅迪", "aima", "爱玛", "tailg", "台铃",
    "luyuan", "绿源", "xiaodao", "小刀", "xiaoniu", "小牛",
    "feige", "飞鸽", "fenghuang", "凤凰", "yongjiu", "永久",
    "byvin", "比德文", "supaq", "速派奇", "lankeleisi", "蓝克雷斯",
    # 电池/储能中国品牌（展会上常见，需过滤）
    "catl", "宁德时代", "byd", "比亚迪", "geely", "吉利",
    "guoxuan", "国轩", "calb", "中创新航", "sunwoda", "欣旺达",
    "lishen", "力神", "b&o", "reepower", "瑞浦",
    " Sungrow", "阳光电源", "huawei", "华为", "byd", "比亚迪",
    "avatar", "avatr", "阿维塔", "hongqi", "红旗", "leapmotor", "零跑",
    "xpeng", "小鹏", "nio", "蔚来", "li auto", "理想",
    "changan", "长安", "great wall", "长城", "geely", "吉利",
    "jac", "江淮", "saic", "上汽", "faw", "一汽", "gac", "广汽",
    "brilliance", "华晨", "dongfeng", "东风", "faw", "一汽",
    "cherry", "chery", "奇瑞", "jetour", "捷途",
]


def build_batches():
    """为每个展会的每个URL生成一个独立批次（每浏览器1URL降低串台）"""
    batches = []
    for show in SHOWS:
        for i, url in enumerate(show["urls"]):
            batch = {
                "show_id": show["id"],
                "show_name": show["name"],
                "show_location": show["location"],
                "show_date": show["date"],
                "expected_exhibitors": show["exhibitors"],
                "url_index": i,
                "url": url,
                "priority": show["priority"],
                "instructions": (
                    f"抓取展会【{show['name']}】参展商目录页面。"
                    f"对每个参展商提取：公司名称、国家/地区、产品类别（电动车/储能/电池/太阳能/充电桩等）、"
                    f"展位号（如有）、官方网站（如有）、邮箱（如有）、电话（如有）、地址（如有）。"
                    f"以JSON数组格式输出，每个对象包含字段：company, country, category, booth, website, email, phone, address。"
                    f"只输出数据JSON，不要任何解释文字。如页面需要滚动，请滚动到底部加载全部参展商。"
                    f"目标参展商数量：{show['exhibitors']}。"
                ),
            }
            batches.append(batch)
            # 每个URL单独存一个批次文件
            fname = f"_show_{show['id']}_{i}.json"
            with open(fname, "w", encoding="utf-8") as f:
                json.dump([batch], f, ensure_ascii=False, indent=2)
            print(f"OK [{show['priority']}] {show['id']}#{i}: {url[:70]}...")

    with open("_batch_shows_all.json", "w", encoding="utf-8") as f:
        json.dump(batches, f, ensure_ascii=False, indent=2)
    print(f"\nTotal: {len(batches)} show batches across {len(SHOWS)} exhibitions")
    return batches


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    build_batches()
