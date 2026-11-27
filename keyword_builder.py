"""
模糊关键词生成器 —— 覆盖电动车 + 储能 + 批发市场
为每个国家每个城市生成多组搜索词，最大化召回率
"""

# === 精准产品词（优先使用, 减少汽修店噪声）===
TARGETED_TERMS = {
    "en": [
        "ebike dealer", "electric bicycle shop", "electric scooter store",
        "electric motorcycle dealer", "EV showroom", "EV charging station",
        "electric vehicle supplier", "lithium battery distributor",
        "solar battery installer", "solar panel dealer", "ESS energy storage",
    ],
    "es": [
        "bicicleta electrica tienda", "scooter electrico tienda", "moto electrica concesionario",
        "vehiculo electrico concesionario", "cargador EV", "bateria litio distribuidor",
        "panel solar distribuidor", "almacenamiento energia",
    ],
    "fr": [
        "velo electrique magasin", "trottinette electrique magasin", "moto electrique concessionnaire",
        "vehicule electrique concessionnaire", "borne recharge VE", "batterie lithium distributeur",
        "panneau solaire distributeur", "stockage energie",
    ],
    "de": [
        "ebike handler", "elektrofahrrad geschaft", "elektro scooter handler", "elektromotorrad handler",
        "elektroauto showroom", "ev ladestation", "litium batterie distributor", "energiespeicher system",
    ],
    "pt": [
        "bicicleta eletrica loja", "patinete eletrico loja", "moto eletrica concessionaria",
        "veiculo eletrico concessionaria", "carregador EV", "bateria litio distribuidor", "painel solar distribuidor",
    ],
    "ru": [
        "магазин электровелосипедов", "электросамокат магазин", "электромотоцикл салон",
        "электромобиль дилер", "зарядная станция EV", "литиевая батарея дистрибьютор",
    ],
    "ar": [
        "متجر دراجات كهربائية", "متجر سكوتر كهربائي", "معرض سيارات كهربائية",
        "محطة شحن سيارات كهربائية", "موزع بطاريات ليثيوم", "موزع ألواح شمسية",
    ],
    "ja": ["電動アシスト自転車 店", "電動スクーター 店", "電気自動車 販売店", "EV充電器", "リチウム電池 卸"],
    "ko": ["전기자전거 매장", "전동스쿠터 매장", "전기자동차 딜러", "EV충전소", "리튬배터리 도매"],
    "tr": ["elektrikli bisiklet mağazası", "elektrikli scooter mağazası", "elektrikli araç galerisi", "EV şarj istasyonu"],
    "id": ["sepeda listrik toko", "scooter listrik toko", "mobil listrik dealer", "stasiun pengisian EV"],
    "th": ["ร้านจักรยานไฟฟ้า", "ร้านสกู๊ตเตอร์ไฟฟ้า", "โชว์รูมรถยนต์ไฟฟ้า", "สถานีชาร์จ EV"],
    "vi": ["cửa hàng xe đạp điện", "cửa hàng xe máy điện", "showroom xe điện", "trạm sạc EV"],
    "it": ["negozio bici elettrica", "negozio scooter elettrico", "concessionaria veicoli elettrici"],
    "pl": ["sklep rowerów elektrycznych", "sklep hulajnóg elektrycznych", "dealer pojazdów elektrycznych"],
    "uk": ["магазин електровелосипедів", "магазин електросамокатів", "дилер електромобілів"],
    "hi": ["इलेक्ट्रिक बाइक दुकान", "इलेक्ट्रिक स्कूटर दुकान", "EV डीलर", "EV चार्जिंग स्टेशन"],
    "ms": ["kedai basikal elektrik", "kedai skuter elektrik", "dealer kenderaan elektrik", "stesen cas EV"],
    "fa": ["فروشگاه دوچرخه برقی", "فروشگاه اسکوتر برقی", "نمایشگاه خودرو برقی", "ایستگاه شارژ EV"],
}

# === 核心产品词（多语言, 较模糊, 用于补充召回）===
PRODUCT_TERMS = {
    "en": [
        "electric vehicle", "EV", "electric car", "electric bicycle", "ebike",
        "electric scooter", "escooter", "electric motorcycle", "e-mobility",
        "electric mobility", "green mobility", "electric bike shop", "EV dealer",
        "EV store", "electric vehicle supplier", "electric two wheeler",
    ],
    "es": [
        "vehiculo electrico", "coche electrico", "bicicleta electrica", "ebike",
        "patineta electrica", "scooter electrico", "moto electrica", "movilidad electrica",
    ],
    "fr": [
        "vehicule electrique", "voiture electrique", "velo electrique", "ebike",
        "trottinette electrique", "scooter electrique", "moto electrique", "mobilite electrique",
    ],
    "de": [
        "elektrofahrzeug", "elektroauto", "elektrofahrrad", "ebike",
        "elektro scooter", "elektromotorrad", "elektrische mobilitat",
    ],
    "pt": [
        "veiculo eletrico", "carro eletrico", "bicicleta eletrica", "ebike",
        "patinete eletrico", "scooter eletrico", "moto eletrica", "mobilidade eletrica",
    ],
    "ru": [
        "электромобиль", "электровелосипед", "электросамокат", "электромотоцикл",
        "электротранспорт", "электрический велосипед", "магазин электротехники",
    ],
    "ar": [
        "سيارة كهربائية", "دراجة كهربائية", "سكوتر كهربائي", "مركبة كهربائية",
        "متجر سيارات كهربائية", "موزع سيارات كهربائية",
    ],
    "ja": [
        "電気自動車", "電動アシスト自転車", "電動スクーター", "EV", "電気モビリティ",
    ],
    "ko": [
        "전기자동차", "전기자전거", "전동스쿠터", "EV", "전기 모빌리티",
    ],
    "tr": [
        "elektrikli araç", "elektrikli bisiklet", "elektrikli scooter", "elektrikli motosiklet",
    ],
    "id": [
        "kendaraan listrik", "mobil listrik", "sepeda listrik", "scooter listrik", "EV",
    ],
    "th": [
        "รถยนต์ไฟฟ้า", "จักรยานไฟฟ้า", "สกู๊ตเตอร์ไฟฟ้า", "EV",
    ],
    "vi": [
        "xe điện", "xe đạp điện", "xe máy điện", "xe scooter điện", "EV",
    ],
    "it": [
        "veicolo elettrico", "auto elettrica", "bici elettrica", "ebike", "scooter elettrico",
    ],
    "pl": [
        "pojazd elektryczny", "samochód elektryczny", "rower elektryczny", "hulajnoga elektryczna",
    ],
    "uk": [
        "електромобіль", "електровелосипед", "електросамокат", "електротранспорт",
    ],
    "hi": [
        "इलेक्ट्रिक वाहन", "इलेक्ट्रिक बाइक", "इलेक्ट्रिक स्कूटर", "EV",
    ],
    "ms": [
        "kenderaan elektrik", "kereta elektrik", "basikal elektrik", "skuter elektrik",
    ],
    "fa": [
        "خودرو برقی", "دوچرخه برقی", "اسکوتر برقی", "وسیله نقلیه برقی",
    ],
}

# === 批发/分销/进口商/专业市场词 (扩展版, 每国 12+ 词) ===
WHOLESALE_TERMS = {
    "en": ["wholesale", "distributor", "importer", "exporter", "supplier", "bulk",
           "trade", "dealers", "B2B", "reseller", "agent", "commercial",
           "parts supplier", "bulk buy", "trade center", "wholesale market", "import house"],
    "es": ["mayorista", "distribuidor", "importador", "exportador", "proveedor", "mayoristas",
           "comerciante", "revendedor", "agente", "mayor", "proveedor de piezas", "mercado mayorista"],
    "fr": ["grossiste", "distributeur", "importateur", "exportateur", "fournisseur", "en gros",
           "négociant", "revendeur", "agent commercial", "fournisseur de pièces", "marché de gros"],
    "de": ["großhandel", "distributor", "importeur", "exporteur", "lieferant", "großhändler",
           "handel", "wiederverkäufer", "vertreter", "teilelieferant", "großmarkt"],
    "pt": ["atacado", "distribuidor", "importador", "exportador", "fornecedor", "atacadista",
           "comerciante", "revendedor", "agente", "fornecedor de peças", "mercado atacadista"],
    "ru": ["оптом", "дистрибьютор", "импортер", "экспортер", "поставщик", "оптовый",
           "торговец", "перепродавец", "агент", "поставщик запчастей", "оптовый рынок"],
    "ar": ["بالجملة", "موزع", "مستورد", "مصدر", "مورد", "تجار الجملة",
           "تاجر", "موزع معتمد", "وكيل", "مورد قطع غيار", "سوق الجملة"],
    "ja": ["卸売", "ディストリビューター", "輸入業者", "輸出業者", "サプライヤー",
           "商社", "再販業者", "代理店", "部品供应商", "卸売市場"],
    "ko": ["도매", "유통업체", "수입업체", "수출업체", "공급업체",
           "상사", "재판매업자", "대리점", "부품공급업체", "도매시장"],
    "tr": ["toptan", "distribütör", "ithalatçı", "ihracatçı", "tedarikçi",
           "tüccar", "bayi", "acente", "yedek parça tedarikçisi", "toptancılar çarşısı"],
    "id": ["grosir", "distributor", "importir", "eksportir", "pemasok",
           "pedagang", "reseller", "agen", "pemasok suku cadang", "pasar grosir"],
    "th": ["ขายส่ง", "ผู้จัดจำหน่าย", "ผู้นำเข้า", "ผู้ส่งออก", "ผู้ผลิต",
           "พ่อค้า", "ตัวแทนจำหน่าย", "ผู้แทน", "ผู้จัดจำหน่ายอะไหล่", "ตลาดขายส่ง"],
    "vi": ["bán buôn", "nhà phân phối", "nhà nhập khẩu", "nhà xuất khẩu", "nhà cung cấp",
           "thương gia", "đại lý", "nhà phân phối phụ tùng", "chợ đầu mối"],
    "it": ["ingrosso", "distributore", "importatore", "esportatore", "fornitore",
           "commerciante", "rivenditore", "agente", "fornitore di ricambi", "mercato all'ingrosso"],
    "pl": ["hurtownia", "dystrybutor", "importer", "eksporter", "dostawca",
           "handlowiec", "sprzedawca", "agent", "dostawca części", "rynki hurtowe"],
    "uk": ["оптова", "дистриб'ютор", "імпортер", "експортер", "постачальник",
           "торговець", "перепродавець", "агент", "постачальник запчастин", "оптовий ринок"],
    "hi": ["थोक", "वितरक", "आयातकर्ता", "निर्यातक", "आपूर्तिकर्ता",
           "व्यापारी", "पुनर्विक्रेता", "एजेंट", "पार्ट्स सप्लायर", "थोक बाजार"],
    "ms": ["borong", "pengedar", "pengimport", "pengeksport", "pembekal",
           "pedagang", "pengedar semula", "ejen", "pembekal alat ganti", "pasar borong"],
    "fa": ["عمده", "توزیع کننده", "وارد کننده", "صادر کننده", "تامین کننده",
           "بازرگان", "نمایندگی", "عامل", "تامین کننده قطعات", "بازار عمده فروشی"],
}

# === 制造商/品牌词 ===
MANUFACTURER_TERMS = {
    "en": ["manufacturer", "factory", "producer", "brand", "OEM", "assembly plant"],
    "es": ["fabricante", "fábrica", "productor", "marca", "planta ensamblaje"],
    "fr": ["fabricant", "usine", "producteur", "marque", "assemblage"],
    "de": ["hersteller", "fabrik", "produzent", "marke", "montagewerk"],
    "pt": ["fabricante", "fábrica", "produtor", "marca", "montagem"],
    "ru": ["производитель", "завод", "бренд", "сборочный цех"],
    "ar": ["شركة تصنيع", "مصنع", "منتج", "علامة تجارية"],
    "ja": ["メーカー", "工場", "ブランド", "組立工場"],
    "ko": ["제조업체", "공장", "브랜드", "조립공장"],
    "tr": ["üretici", "fabrika", "marka", "montaj"],
    "id": ["produsen", "pabrik", "merek", "perakitan"],
    "th": ["ผู้ผลิต", "โรงงาน", "แบรนด์", "ประกอบ"],
    "vi": ["nhà sản xuất", "nhà máy", "thương hiệu", "lắp ráp"],
    "it": ["produttore", "fabbrica", "marchio", "assemblaggio"],
    "pl": ["producent", "fabryka", "marka", "montownia"],
    "uk": ["виробник", "завод", "бренд", "складання"],
    "hi": ["निर्माता", "फैक्ट्री", "ब्रांड", "असेंबली"],
    "ms": ["pengeluar", "kilang", "jenama", "pemasangan"],
    "fa": ["تولید کننده", "کارخانه", "برند", "مونتاژ"],
}

# === 租赁/维修/改装词 ===
SERVICE_TERMS = {
    "en": ["rental", "repair", "maintenance", "service center", "conversion", "custom build", "workshop"],
    "es": ["alquiler", "reparación", "mantenimiento", "centro servicio", "conversión", "taller"],
    "fr": ["location", "réparation", "entretien", "centre service", "conversion", "atelier"],
    "de": ["miete", "reparatur", "wartung", "service center", "umbau", "werkstatt"],
    "pt": ["aluguel", "reparo", "manutenção", "centro serviço", "conversão", "oficina"],
    "ru": ["аренда", "ремонт", "обслуживание", "сервисный центр", "тюнинг", "мастерская"],
    "ar": ["إيجار", "إصلاح", "صيانة", "مركز خدمة", "تعديل", "ورشة"],
    "ja": ["レンタル", "修理", "メンテナンス", "サービスセンター", "改造", "工房"],
    "ko": ["렌탈", "수리", "정비", "서비스센터", "개조", "공방"],
    "tr": ["kiralama", "tamir", "bakım", "servis merkezi", "dönüşüm", "atölye"],
    "id": ["sewa", "perbaikan", "perawatan", "pusat layanan", "konversi", "bengkel"],
    "th": ["เช่า", "ซ่อม", "บำรุงรักษา", "ศูนย์บริการ", "ดัดแปลง", "โรงงาน"],
    "vi": ["thuê", "sửa chữa", "bảo trì", "trung tâm dịch vụ", "độ xe", "xưởng"],
    "it": ["noleggio", "riparazione", "manutenzione", "centro servizi", "conversione", "officina"],
    "pl": ["wynajem", "naprawa", "konserwacja", "centrum serwisowe", "przeróbka", "warsztat"],
    "uk": ["оренда", "ремонт", "обслуговування", "сервісний центр", "переобладнання", "майстерня"],
    "hi": ["किराया", "मरम्मत", "रखरखाव", "सर्विस सेंटर", "कन्वर्जन", "वर्कशॉप"],
    "ms": ["sewa", "pembaikan", "penyelenggaraan", "pusat khidmat", "penukaran", "bengkel"],
    "fa": ["اجاره", "تعمیر", "نگهداری", "مرکز خدمات", "تبدیل", "کارگاه"],
}

# === 储能关键词 ===
ENERGY_STORAGE_TERMS = {
    "en": [
        "energy storage", "battery storage", "solar battery", "lithium battery",
        "energy storage system", "ESS", "solar panel", "photovoltaic", "PV panel",
        "inverter", "solar inverter", "battery pack", "solar energy company",
    ],
    "es": [
        "almacenamiento de energia", "bateria solar", "bateria de litio",
        "panel solar", "fotovoltaica", "inversor solar", "sistema de almacenamiento",
    ],
    "fr": [
        "stockage d'energie", "batterie solaire", "batterie lithium",
        "panneau solaire", "photovoltaique", "onduleur solaire", "systeme de stockage",
    ],
    "de": [
        "energiespeicher", "batteriespeicher", "solarmodul", "photovoltaik",
        "wechselrichter", "litiumbatterie", "energiespeichersystem",
    ],
    "pt": [
        "armazenamento de energia", "bateria solar", "bateria de litio",
        "painel solar", "fotovoltaico", "inversor solar", "sistema de armazenamento",
    ],
    "ru": [
        "хранение энергии", "солнечная батарея", "литиевая батарея",
        "солнечная панель", "фотоэлектрика", "инвертор", "система хранения",
    ],
    "ar": [
        "تخزين الطاقة", "بطارية شمسية", "بطارية ليثيوم", "لوحة شمسية",
        "عاكس شمسي", "نظام تخزين الطاقة",
    ],
    "ja": [
        "蓄電池", "エネルギー貯蔵", "ソーラーパネル", "太陽光発電", "リチウム電池",
        "パワーコンディショナー",
    ],
    "ko": [
        "에너지 저장", "태양광 패널", "리튬 배터리", "태양광 인버터", "ESS",
    ],
    "tr": [
        "enerji depolama", "güneş paneli", "lityum pil", "güneş inverteri",
    ],
    "id": [
        "penyimpanan energi", "panel surya", "baterai lithium", "inverter surya",
    ],
    "th": [
        "การเก็บพลังงาน", "แผงโซลาร์", "แบตเตอรี่ลิเธียม", "อินเวอร์เตอร์",
    ],
    "vi": [
        "lưu trữ năng lượng", "tấm pin mặt trời", "pin lithium", "inverter mặt trời",
    ],
    "it": [
        "accumulo energia", "pannello solare", "batteria al litio", "inverter solare",
    ],
    "pl": [
        "magazyn energii", "panel słoneczny", "bateria litowa", "inwerter słoneczny",
    ],
    "uk": [
        "зберігання енергії", "сонячна батарея", "літійова батарея", "сонячна панель",
    ],
}


def build_queries(lang: str, city: str, country: str, max_per_city: int = 24, simple: bool = False):
    """
    为一个城市生成搜索查询组合 (目标 24+ 查询/城市, 最大化召回)
    策略 (按优先级, 全维度覆盖):
    1. 精准产品词 + 城市 (4 个)
    2. 产品词 + 批发/分销/进口商 + 城市 (6 个, 重点批发市场)
    3. 产品词 + 制造商/品牌 + 城市 (3 个)
    4. 产品词 + 租赁/维修/改装 + 城市 (3 个)
    5. 储能词 + 城市 (3 个)
    6. 储能词 + 批发/分销 + 城市 (3 个)
    7. 储能词 + 安装/服务 + 城市 (2 个)
    返回去重后的查询列表

    simple=True: 只用最简单的4个查询 (electric bike/scooter/motorcycle/battery + 城市)
    适合小国家/地区, 复杂多词查询在小国几乎返回0结果
    """
    targeted = TARGETED_TERMS.get(lang, TARGETED_TERMS["en"])
    products = PRODUCT_TERMS.get(lang, PRODUCT_TERMS["en"])
    wholesale = WHOLESALE_TERMS.get(lang, WHOLESALE_TERMS["en"])
    storage = ENERGY_STORAGE_TERMS.get(lang, ENERGY_STORAGE_TERMS["en"])
    manufacturer = MANUFACTURER_TERMS.get(lang, MANUFACTURER_TERMS["en"])
    service = SERVICE_TERMS.get(lang, SERVICE_TERMS["en"])

    queries = []
    seen = set()

    def add(q):
        q = ' '.join(q.split())
        key = q.lower()
        if key not in seen:
            seen.add(key)
            queries.append(q)

    # 简单模式：只4个最核心查询，适合小国家
    if simple:
        simple_terms = [
            targeted[0] if targeted else "electric bike",
            targeted[1] if len(targeted) > 1 else "electric scooter",
            "electric motorcycle",
            storage[0] if storage else "battery storage"
        ]
        for t in simple_terms:
            add(f"{t} {city}")
        return queries[:max_per_city]

    # 1. 精准产品词 + 城市 (4 个)
    for p in targeted[:4]:
        add(f"{p} {city}")

    # 2. 产品词 + 批发词 + 城市 (6 个, 重点: 批发市场)
    w_idx = [0, 1, 2, 4, 8, 9]
    for i, p in enumerate(targeted[:6]):
        w = wholesale[w_idx[i % len(w_idx)] % len(wholesale)]
        add(f"{p} {w} {city}")

    # 3. 产品词 + 制造商/品牌 + 城市 (3 个)
    m_idx = [0, 1, 3]
    for i, p in enumerate(targeted[:3]):
        m = manufacturer[m_idx[i % len(m_idx)] % len(manufacturer)]
        add(f"{p} {m} {city}")

    # 4. 产品词 + 租赁/维修/改装 + 城市 (3 个)
    s_idx = [0, 1, 4]  # rental, repair, conversion
    for i, p in enumerate(targeted[:3]):
        s = service[s_idx[i % len(s_idx)] % len(service)]
        add(f"{p} {s} {city}")

    # 5. 储能词 + 城市 (3 个)
    for s in storage[:3]:
        add(f"{s} {city}")

    # 6. 储能词 + 批发/分销 + 城市 (3 个)
    sw_idx = [1, 2, 4]
    for i, s in enumerate(storage[:3]):
        w = wholesale[sw_idx[i % len(sw_idx)] % len(wholesale)]
        add(f"{s} {w} {city}")

    # 7. 储能词 + 安装/服务 + 城市 (2 个) — 安全访问
    s0 = storage[0] if storage else "battery"
    s1 = storage[1] if len(storage) > 1 else s0
    add(f"{s0} {service[3 % len(service)]} {city}")  # service center
    add(f"{s1} {service[1 % len(service)]} {city}")  # repair

    return queries[:max_per_city]


# === 优先国家队列 (按市场规模, 先攻这些国家到 300+) ===
PRIORITY_COUNTRIES = [
    "United_States", "China_EXCLUDED", "Germany", "France", "United_Kingdom",
    "Italy", "Spain", "Netherlands", "Poland", "Brazil", "Mexico", "Argentina",
    "India", "Indonesia", "Vietnam", "Thailand", "Malaysia", "Philippines",
    "Japan", "South_Korea", "Australia", "New_Zealand", "Canada",
    "United_Arab_Emirates", "Saudi_Arabia", "Turkey", "Egypt", "South_Africa",
    "Nigeria", "Morocco", "Russia", "Ukraine",
]


def maps_url(query: str) -> str:
    """构建 Google Maps 搜索 URL"""
    from urllib.parse import quote_plus
    return f"https://www.google.com/maps/search/{quote_plus(query)}"


def build_all_tasks(priority_first: bool = True):
    """构建全球所有爬取任务 (country, city, query, url)
    priority_first=True 时优先国家排在前面
    """
    from global_countries import COUNTRIES
    # 排序: 优先国家在前
    country_keys = list(COUNTRIES.keys())
    if priority_first:
        prio = [c for c in PRIORITY_COUNTRIES if c in COUNTRIES]
        rest = [c for c in country_keys if c not in PRIORITY_COUNTRIES]
        country_keys = prio + rest

    tasks = []
    for country in country_keys:
        info = COUNTRIES[country]
        lang = info["lang"]
        for city in info["cities"]:
            for q in build_queries(lang, city, country):
                tasks.append({
                    "country": country,
                    "city": city,
                    "query": q,
                    "url": maps_url(q),
                    "cc": info["cc"],
                    "lang": lang,
                })
    return tasks


if __name__ == "__main__":
    tasks = build_all_tasks()
    print(f"全球爬取任务总数: {len(tasks)}")
    print(f"按每任务平均提取 20 条店铺估算: {len(tasks)*20:,} 条")
    print(f"按每任务平均提取 40 条店铺估算: {len(tasks)*40:,} 条")

    # 每国任务数统计
    from collections import Counter
    cc = Counter(t["country"] for t in tasks)
    print(f"\n=== 每国任务数(前20) ===")
    for c, n in cc.most_common(20):
        print(f"  {c}: {n} 任务")
    print(f"\n=== 每国任务数(后10) ===")
    for c, n in cc.most_common()[-10:]:
        print(f"  {c}: {n} 任务")
