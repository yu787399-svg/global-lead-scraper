import requests, re, json, time, os

# 从浏览器复制的详情链接（当前页10条）
urls = [
    'https://cn7.bigtradedata.com/details/RussiaImp22.aspx?dataid=qhX0Xm%252frZLpr%252f9XyrsFHyfxLTlE%252f238ocbJu9q4gN9g%253d&code=VSqrY9SXAZk2RHbKa%2fysVg%3d%3d&sid=lpg3S251ddBjWDu%2fS2WKZw%3d%3d',
    'https://cn7.bigtradedata.com/details/RussiaImp22.aspx?dataid=qhX0Xm%252frZLpr%252f9XyrsFHyTil16It6SFPCrOOVdx4XCw%253d&code=VSqrY9SXAZk2RHbKa%2fysVg%3d%3d&sid=lpg3S251ddBjWDu%2fS2WKZw%3d%3d',
    'https://cn7.bigtradedata.com/details/RussiaImp22.aspx?dataid=qhX0Xm%252frZLpr%252f9XyrsFHydNyyTnQ%252bA6MFGmQmqCXxGk%253d&code=VSqrY9SXAZk2RHbKa%2fysVg%3d%3d&sid=lpg3S251ddBjWDu%2fS2WKZw%3d%3d',
    'https://cn7.bigtradedata.com/details/RussiaImp22.aspx?dataid=qhX0Xm%252frZLpr%252f9XyrsFHySoPRAQtXiNOXrGJhAKIHBc%253d&code=VSqrY9SXAZk2RHbKa%2fysVg%3d%3d&sid=lpg3S251ddBjWDu%2fS2WKZw%3d%3d',
    'https://cn7.bigtradedata.com/details/RussiaImp22.aspx?dataid=qhX0Xm%252frZLpr%252f9XyrsFHybT0JxcQQk5Z7X6NsNy2rF0%253d&code=VSqrY9SXAZk2RHbKa%2fysVg%3d%3d&sid=lpg3S251ddBjWDu%2fS2WKZw%3d%3d',
    'https://cn7.bigtradedata.com/details/RussiaImp22.aspx?dataid=qhX0Xm%252frZLpr%252f9XyrsFHyTNbxk0m8vp1BT39k1ODB6k%253d&code=VSqrY9SXAZk2RHbKa%2fysVg%3d%3d&sid=lpg3S251ddBjWDu%2fS2WKZw%3d%3d',
    'https://cn7.bigtradedata.com/details/RussiaImp22.aspx?dataid=qhX0Xm%252frZLpr%252f9XyrsFHyS9NoMaFdthAYs75DEli9ps%253d&code=VSqrY9SXAZk2RHbKa%2fysVg%3d%3d&sid=lpg3S251ddBjWDu%2fS2WKZw%3d%3d',
    'https://cn7.bigtradedata.com/details/RussiaImp22.aspx?dataid=qhX0Xm%252frZLpr%252f9XyrsFHyVSaUY6lHhdtZcZD2AARujo%253d&code=VSqrY9SXAZk2RHbKa%2fysVg%3d%3d&sid=lpg3S251ddBjWDu%2fS2WKZw%3d%3d',
    'https://cn7.bigtradedata.com/details/RussiaImp22.aspx?dataid=qhX0Xm%252frZLpr%252f9XyrsFHycCGXdwVqyzlm0xJX2EYDPo%253d&code=VSqrY9SXAZk2RHbKa%2fysVg%3d%3d&sid=lpg3S251ddBjWDu%2fS2WKZw%3d%3d',
    'https://cn7.bigtradedata.com/details/RussiaImp22.aspx?dataid=qhX0Xm%252frZLpr%252f9XyrsFHyVg5AftfMS%252flBT39k1ODB6k%253d&code=VSqrY9SXAZk2RHbKa%2fysVg%3d%3d&sid=lpg3S251ddBjWDu%2fS2WKZw%3d%3d',
]

# 用浏览器直接打开这些URL，复制返回的文本
# 这里只是模板，实际抓取由浏览器完成

# 已验证的样本数据（从详情页手动提取）
sample_data = [
    {
        "date": "2025-03-31",
        "hs_code": "8711609000",
        "product_ru": "ЭЛЕКТРОСАМОКАТЫ В ЧАСТИЧНО РАЗОБРАННОМ ВИДЕ, БЕЗ БАТАРЕИ, МАКСИМАЛЬНАЯ СКОРОСТЬ 25 КМ/Ч",
        "importer_ru": "ООО \"ЮРЕНТБАЙК.РУ\"",
        "importer_en": "URENTBIKE.RU, LLC",
        "importer_inn": "2626047344",
        "importer_phone": "8 (903) 4424214, +79615118410, +7 (962) 008-95-68",
        "importer_email": "barbolin@urent.ru, d.khomutov@urent.city, massage26buh@yandex.ru",
        "importer_address": "108820, г. Москва, вн.тер.г. поселение Мосрентген, п завода Мосрентген, проезд Институтский, д. 26",
        "importer_director": "Туринге Иван Олегович",
        "exporter": "HUAI AN PX INTELLIGENT MANUFACTURING CO LTD BY ORDER OF LLC ELEVEN BY",
        "exporter_country": "China (CN)",
        "manufacturer": "HUAIN PX INTELLIGENT MANUFACTURING CO.,LTD",
        "trade_terms": "EXW",
        "amount_usd": "377,982.53",
        "weight_kg": "21,187.2",
        "quantity": "600 PC",
        "url": urls[0]
    },
    {
        "date": "2025-03-28",
        "hs_code": "8711601000",
        "importer_ru": "ООО <МИНАКО ТРЕЙД>",
        "importer_en": "MINAKO TREID, OOO",
        "importer_inn": "7726415505",
        "importer_phone": "+7 (929) 5839787",
        "importer_email": "info@joni.ru",
        "importer_address": "115088, Г.МОСКВА, УЛ. 2-Я МАШИНОСТРОЕНИЯ, Д. 17, СТР. 1",
        "importer_director": "МАЛЕГА ВАЛЕРИЙ КОНСТАНТИНОВИЧ",
        "exporter": "FOSHAN DISIYUAN ELECTRIC VEHICLE CO LTD",
        "exporter_country": "China (CN)",
        "manufacturer": "GUANGDONG MARATI TECHNOLOGY CO., LTD",
        "trade_terms": "EXW",
        "amount_usd": "94,252.89",
        "weight_kg": "19,403.55",
        "url": urls[9]
    },
]

os.makedirs(r'.', exist_ok=True)

# 保存样本
with open(r'.\russia_ev_sample.json', 'w', encoding='utf-8') as f:
    json.dump(sample_data, f, ensure_ascii=False, indent=2)

print(f"保存了 {len(sample_data)} 条样本到 russia_ev_sample.json")
print("\n已识别的俄罗斯电动车进口商:")
for d in sample_data:
    print(f"  - {d['importer_en']} | {d['importer_ru']}")
    print(f"    电话: {d['importer_phone']}")
    print(f"    邮箱: {d['importer_email']}")
    print(f"    中国供应商: {d['exporter']}")
    print()
