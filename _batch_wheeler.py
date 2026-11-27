import json, os, random
from batch_runner import load_progress
from global_countries import COUNTRIES

# 2-WHEELER ONLY + Energy storage/battery warehouses
# NO cars/4-wheelers, NO charging stations

def build_2w_queries(lang, city):
    """Build queries focused on 2-wheelers + energy storage/battery warehouses"""
    queries = []

    # Dimension 1: 2-wheeler shops/dealers
    w2_terms = {
        'en': [
            f'electric bike shop {city}',
            f'ebike dealer store {city}',
            f'electric scooter shop {city}',
            f'electric motorcycle dealer {city}',
            f'electric bicycle warehouse {city}',
            f'escoter rental shop {city}',
        ],
        'de': [
            f'elektrofahrrad geschaft {city}',
            f'ebike handler laden {city}',
            f'elektro scooter shop {city}',
            f'elektromotorrad handler {city}',
            f'elektrofahrrad lager {city}',
            f'elektro scooter vermietung {city}',
        ],
        'ru': [
            f'магазин электровелосипедов {city}',
            f'дилер электросамокатов {city}',
            f'магазин электросамокатов {city}',
            f'электромотоцикл дилер {city}',
            f'склад электровелосипедов {city}',
            f'аренда электросамокатов {city}',
        ],
        'es': [
            f'tienda bicicleta electrica {city}',
            f'distribuidor ebike {city}',
            f'tienda patinete electrico {city}',
            f'concesionario moto electrica {city}',
            f'almacen bicicleta electrica {city}',
            f'alquiler patinete electrico {city}',
        ],
        'fr': [
            f'magasin velo electrique {city}',
            f'distributeur ebike {city}',
            f'magasin trottinette electrique {city}',
            f'concessionnaire moto electrique {city}',
            f'entrepot velo electrique {city}',
            f'location trottinette electrique {city}',
        ],
        'it': [
            f'negozio bici elettrica {city}',
            f'distributore ebike {city}',
            f'negozio monopattino elettrico {city}',
            f'concessionario moto elettrica {city}',
            f'magazzino bici elettrica {city}',
            f'noleggio monopattino elettrico {city}',
        ],
        'ja': [
            f'電動自転車 店 {city}',
            f'電動アシスト自転車 販売 {city}',
            f'電動スクーター 店 {city}',
            f'電動バイク 販売店 {city}',
            f'電動自転車 倉庫 {city}',
            f'電動スクーター レンタル {city}',
        ],
        'ko': [
            f'전기자전거 매장 {city}',
            f'전기자전거 대리점 {city}',
            f'전기스쿠터 매장 {city}',
            f'전기오토바이 딜러 {city}',
            f'전기자전거 창고 {city}',
            f'전기스쿠터 렌탈 {city}',
        ],
        'pt': [
            f'loja bicicleta eletrica {city}',
            f'distribuidor ebike {city}',
            f'loja patinete eletrico {city}',
            f'concessionaria moto eletrica {city}',
            f'armazem bicicleta eletrica {city}',
            f'aluguel patinete eletrico {city}',
        ],
        'pl': [
            f'sklep rower elektryczny {city}',
            f'dystrybutor ebike {city}',
            f'sklep hulajnoga elektryczna {city}',
            f'diler motocykl elektryczny {city}',
            f'magazyn rower elektryczny {city}',
            f'wynajem hulajnoga elektryczna {city}',
        ],
        'uk': [
            f'магазин електровелосипедів {city}',
            f'дилер електросамокатів {city}',
            f'магазин електросамокатів {city}',
            f'електромотоцикл дилер {city}',
            f'склад електровелосипедів {city}',
            f'оренда електросамокатів {city}',
        ],
        'hi': [
            f'इलेक्ट्रिक बाइक शॉप {city}',
            f'ईबाइक डीलर {city}',
            f'इलेक्ट्रिक स्कूटर शॉप {city}',
            f'इलेक्ट्रिक मोटरसाइकिल डीलर {city}',
            f'इलेक्ट्रिक साइकिल गोदाम {city}',
            f'इलेक्ट्रिक स्कूटर रेंटल {city}',
        ],
        'th': [
            f'ร้านจักรยานไฟฟ้า {city}',
            f'ตัวแทนจำหน่าย ebike {city}',
            f'ร้านสกู๊ตเตอร์ไฟฟ้า {city}',
            f'ตัวแทนจำหน่ายมอเตอร์ไซค์ไฟฟ้า {city}',
            f'โกดังจักรยานไฟฟ้า {city}',
            f'เช่าสกู๊ตเตอร์ไฟฟ้า {city}',
        ],
        'vi': [
            f'cửa hàng xe đạp điện {city}',
            f'dai ly ebike {city}',
            f'cửa hàng xe máy điện {city}',
            f'dai ly xe moto dien {city}',
            f'kho xe đạp điện {city}',
            f'thue xe máy điện {city}',
        ],
        'tr': [
            f'elektrikli bisiklet magazasi {city}',
            f'ebike bayii {city}',
            f'elektrikli scooter magazasi {city}',
            f'elektrikli motosiklet bayii {city}',
            f'elektrikli bisiklet depo {city}',
            f'elektrikli scooter kiralama {city}',
        ],
        'id': [
            f'toko sepeda listrik {city}',
            f'distributor ebike {city}',
            f'toko skuter listrik {city}',
            f'dealer motor listrik {city}',
            f'gudang sepeda listrik {city}',
            f'rental skuter listrik {city}',
        ],
        'ms': [
            f'kedai basikal elektrik {city}',
            f'pengedar ebike {city}',
            f'kedai skuter elektrik {city}',
            f'peniaga motosikal elektrik {city}',
            f'gudang basikal elektrik {city}',
            f'penyewaan skuter elektrik {city}',
        ],
        'fa': [
            f'فروشگاه دوچرخه برقی {city}',
            f'نمایندگی ebike {city}',
            f'فروشگاه اسکوتر برقی {city}',
            f'نمایندگی موتور برقی {city}',
            f'انبار دوچرخه برقی {city}',
            f'اجاره اسکوتر برقی {city}',
        ],
        'ar': [
            f'متجر دراجة كهربائية {city}',
            f'موزع ebike {city}',
            f'متجر سكوتر كهربائي {city}',
            f'تاجر دراجة نارية كهربائية {city}',
            f'مستودع دراجة كهربائية {city}',
            f'ايجار سكوتر كهربائي {city}',
        ],
    }

    # Dimension 2: Energy storage / battery warehouses (keep as user confirmed)
    storage_terms = {
        'en': [
            f'energy storage company {city}',
            f'battery warehouse distributor {city}',
            f'lithium battery wholesale {city}',
            f'solar battery storage business {city}',
            f'energy storage system integrator {city}',
        ],
        'de': [
            f'energiespeicher unternehmen {city}',
            f'batterie großhandel lager {city}',
            f'lithium batterie großhandel {city}',
            f'solar batterie speicher firma {city}',
            f'energiespeicher system integrator {city}',
        ],
        'ru': [
            f'компания хранения энергии {city}',
            f'склад батарей опт {city}',
            f'литиевые батареи опт {city}',
            f'солнечные батареи хранение {city}',
            f'интегратор систем хранения энергии {city}',
        ],
        'es': [
            f'empresa almacenamiento energia {city}',
            f'almacen baterias mayorista {city}',
            f'baterias litio mayorista {city}',
            f'energia solar almacenamiento {city}',
            f'integrador sistemas almacenamiento {city}',
        ],
        'fr': [
            f'entreprise stockage energie {city}',
            f'entrepot batteries grossiste {city}',
            f'batteries lithium grossiste {city}',
            f'energie solaire stockage {city}',
            f'integrateur systeme stockage {city}',
        ],
        'it': [
            f'azienda accumulo energia {city}',
            f'magazzino batterie ingrosso {city}',
            f'batterie litio ingrosso {city}',
            f'energia solare accumulo {city}',
            f'integratore sistema accumulo {city}',
        ],
        'ja': [
            f'蓄電池 企業 {city}',
            f'バッテリー 倉庫 卸売 {city}',
            f'リチウム電池 卸売 {city}',
            f'太陽光 蓄電 ビジネス {city}',
            f'蓄電システム インテグレーター {city}',
        ],
        'ko': [
            f'에너지 저장 기업 {city}',
            f'배터리 창고 도매 {city}',
            f'리튬 배터리 도매 {city}',
            f'태양광 배터리 저장 {city}',
            f'에너지 저장 시스템 통합업체 {city}',
        ],
    }

    w2 = w2_terms.get(lang, w2_terms['en'])
    storage = storage_terms.get(lang, storage_terms['en'])
    return w2 + storage

# Top 15 countries, 1 URL each
COUNTRIES_15 = [
    'United_States', 'Russia', 'Germany', 'India', 'Spain',
    'Japan', 'France', 'United_Kingdom', 'Italy', 'South_Korea',
    'Brazil', 'Poland', 'Thailand', 'Canada', 'Australia'
]
progress = load_progress()
done = set(progress.get('done_tasks', []))

batches = []
for country in COUNTRIES_15:
    info = COUNTRIES[country]
    lang = info.get('lang', 'en')
    cities = info['cities']
    random.shuffle(cities)

    selected = None
    for city in cities:
        queries = build_2w_queries(lang, city)
        for q in queries:
            url = f'https://www.google.com/maps/search/{q.replace(" ","+")}'
            if url not in done:
                selected = {'country': country, 'city': city, 'query': q, 'url': url}
                break
        if selected:
            break

    if selected:
        batches.append(selected)
        json.dump([selected], open(f'_batch_w2_{country}.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)

        import glob, csv
        try:
            files = glob.glob(f'{country}/*.csv')
            count = sum(len(list(csv.reader(open(f,encoding='utf-8-sig'))))-1 for f in files)
        except:
            count = 0
        dim = '储能' if any(k in q.lower() for k in ['storage','battery','speicher','батаре','almacen','stockage','accumulo','蓄電','저장']) else '两轮车'
        print(f'OK {country} ({dim}): {city} - {q[:55]}... | current: {count}')

json.dump(batches, open('_batch_w2_all.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
print(f'\nTotal: {len(batches)} 2-wheeler focused batches (NO cars, NO charging stations)')
