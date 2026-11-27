import json, os, random
from batch_runner import load_progress
from global_countries import COUNTRIES

# ENERGY STORAGE / BATTERY WAREHOUSE focused batches
# This dimension is less explored, high yield potential

def build_storage_queries(lang, city):
    queries = {
        'en': [
            f'energy storage company {city}',
            f'battery warehouse distributor {city}',
            f'lithium battery wholesale {city}',
            f'solar battery storage business {city}',
            f'energy storage system integrator {city}',
            f'battery recycling warehouse {city}',
        ],
        'de': [
            f'energiespeicher unternehmen {city}',
            f'batterie großhandel lager {city}',
            f'lithium batterie großhandel {city}',
            f'solar batterie speicher firma {city}',
            f'energiespeicher system integrator {city}',
            f'batterie recycling lager {city}',
        ],
        'ru': [
            f'компания хранения энергии {city}',
            f'склад батарей опт {city}',
            f'литиевые батареи опт {city}',
            f'солнечные батареи хранение {city}',
            f'интегратор систем хранения энергии {city}',
            f'склад переработки батарей {city}',
        ],
        'es': [
            f'empresa almacenamiento energia {city}',
            f'almacen baterias mayorista {city}',
            f'baterias litio mayorista {city}',
            f'energia solar almacenamiento {city}',
            f'integrador sistemas almacenamiento {city}',
            f'almacen reciclaje baterias {city}',
        ],
        'fr': [
            f'entreprise stockage energie {city}',
            f'entrepot batteries grossiste {city}',
            f'batteries lithium grossiste {city}',
            f'energie solaire stockage {city}',
            f'integrateur systeme stockage {city}',
            f'entrepot recyclage batteries {city}',
        ],
        'it': [
            f'azienda accumulo energia {city}',
            f'magazzino batterie ingrosso {city}',
            f'batterie litio ingrosso {city}',
            f'energia solare accumulo {city}',
            f'integratore sistema accumulo {city}',
            f'magazzino riciclo batterie {city}',
        ],
        'ja': [
            f'蓄電池 企業 {city}',
            f'バッテリー 倉庫 卸売 {city}',
            f'リチウム電池 卸売 {city}',
            f'太陽光 蓄電 ビジネス {city}',
            f'蓄電システム インテグレーター {city}',
            f'バッテリー リサイクル 倉庫 {city}',
        ],
        'ko': [
            f'에너지 저장 기업 {city}',
            f'배터리 창고 도매 {city}',
            f'리튬 배터리 도매 {city}',
            f'태양광 배터리 저장 {city}',
            f'에너지 저장 시스템 통합업체 {city}',
            f'배터리 재활용 창고 {city}',
        ],
        'pt': [
            f'empresa armazenamento energia {city}',
            f'armazem baterias atacado {city}',
            f'baterias litio atacado {city}',
            f'energia solar armazenamento {city}',
            f'integrador sistemas armazenamento {city}',
            f'armazem reciclagem baterias {city}',
        ],
        'pl': [
            f'firma magazynowanie energii {city}',
            f'magazyn baterie hurt {city}',
            f'baterie litowe hurt {city}',
            f'energia sloneczna magazynowanie {city}',
            f'integrator systemy magazynowania {city}',
            f'magazyn recykling baterii {city}',
        ],
        'uk': [
            f'компанія зберігання енергії {city}',
            f'склад батарей опт {city}',
            f'літійові батареї опт {city}',
            f'сонячні батареї зберігання {city}',
            f'інтегратор систем зберігання енергії {city}',
            f'склад переробки батарей {city}',
        ],
        'hi': [
            f'ऊर्जा भंडारण कंपनी {city}',
            f'बैटरी गोदाम थोक {city}',
            f'लिथियम बैटरी थोक {city}',
            f'सौर बैटरी भंडारण {city}',
            f'ऊर्जा भंडारण प्रणाली इंटीग्रेटर {city}',
            f'बैटरी रीसाइक्लिंग गोदाम {city}',
        ],
        'th': [
            f'บริษัทเก็บพลังงาน {city}',
            f'โกดังแบตเตอรี่ขายส่ง {city}',
            f'แบตเตอรี่ลิเธียมขายส่ง {city}',
            f'พลังงานแสงอาทิตย์เก็บแบตเตอรี่ {city}',
            f'ผู้รวมระบบเก็บพลังงาน {city}',
            f'โกดังรีไซเคิลแบตเตอรี่ {city}',
        ],
        'vi': [
            f'cong ty luu tru nang luong {city}',
            f'kho pin buon {city}',
            f'pin lithium buon {city}',
            f'pin mat troi luu tru {city}',
            f'tich hop he thong luu tru nang luong {city}',
            f'kho tai che pin {city}',
        ],
        'tr': [
            f'enerji depolama sirketi {city}',
            f'batarya toptan depo {city}',
            f'lityum batarya toptan {city}',
            f'gunes batarya depolama {city}',
            f'enerji depolama sistemi entegratoru {city}',
            f'batarya geri donusum depo {city}',
        ],
        'id': [
            f'perusahaan penyimpanan energi {city}',
            f'gudang baterai grosir {city}',
            f'baterai lithium grosir {city}',
            f'panel surya penyimpanan baterai {city}',
            f'integrator sistem penyimpanan energi {city}',
            f'gudang daur ulang baterai {city}',
        ],
        'ms': [
            f'syarikat penyimpanan tenaga {city}',
            f'gudang baterai borong {city}',
            f'bateri litium borong {city}',
            f'suriy baterai penyimpanan {city}',
            f'integrator sistem penyimpanan tenaga {city}',
            f'gudang kitar semula baterai {city}',
        ],
        'fa': [
            f'شرکت ذخیره انرژی {city}',
            f'انبار باتری عمده {city}',
            f'باتری لیتیوم عمده {city}',
            f'باتری خورشیدی ذخیره {city}',
            f'یکپارچه ساز سیستم ذخیره انرژی {city}',
            f'انبار بازیافت باتری {city}',
        ],
        'ar': [
            f'شركة تخزين الطاقة {city}',
            f'مستودع بطاريات جملة {city}',
            f'بطاريات ليثيوم جملة {city}',
            f'بطارية شمسية تخزين {city}',
            f'mدمج نظام تخزين الطاقة {city}',
            f'مستودع اعادة تدوير بطاريات {city}',
        ],
    }
    return queries.get(lang, queries['en'])

# Top 15 countries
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
        queries = build_storage_queries(lang, city)
        random.shuffle(queries)
        for q in queries:
            url = f'https://www.google.com/maps/search/{q.replace(" ","+")}'
            if url not in done:
                selected = {'country': country, 'city': city, 'query': q, 'url': url}
                break
        if selected:
            break

    if selected:
        batches.append(selected)
        json.dump([selected], open(f'_batch_s_{country}.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)

        import glob, csv
        try:
            files = glob.glob(f'{country}/*.csv')
            count = sum(len(list(csv.reader(open(f,encoding='utf-8-sig'))))-1 for f in files)
        except:
            count = 0
        print(f'OK {country} (储能): {city} - {q[:55]}... | current: {count}')

json.dump(batches, open('_batch_storage_all.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
print(f'\nTotal: {len(batches)} storage/battery warehouse focused batches')
