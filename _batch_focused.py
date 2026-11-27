import json, os, random
from batch_runner import load_progress
from global_countries import COUNTRIES

# Focus: EV shops/dealers/companies + Energy storage/battery warehouses (NO charging stations)
# High-value dimensions: dealer, distributor, wholesale, manufacturer, warehouse, storage, battery

def build_focused_queries(lang, city, country):
    """Build queries focused on EV shops + energy storage/battery warehouses"""
    queries = []

    # Dimension 1: EV shops/dealers/stores
    ev_terms = {
        'en': [
            f'electric vehicle dealer {city}',
            f'ebike shop store {city}',
            f'electric scooter dealer {city}',
            f'electric bicycle warehouse {city}',
            f'ev importer distributor {city}',
        ],
        'de': [
            f'elektrofahrzeug handler {city}',
            f'ebike geschaft laden {city}',
            f'elektro scooter handler {city}',
            f'elektrofahrrad lager {city}',
            f'elektroimporteur distributor {city}',
        ],
        'ru': [
            f'дилер электромобилей {city}',
            f'магазин электровелосипедов {city}',
            f'дилер электросамокатов {city}',
            f'склад электровелосипедов {city}',
            f'импортер электротранспорта {city}',
        ],
        'es': [
            f'concesionario vehiculos electricos {city}',
            f'tienda bicicleta electrica {city}',
            f'distribuidor patinete electrico {city}',
            f'almacen bicicleta electrica {city}',
            f'importador vehiculos electricos {city}',
        ],
        'fr': [
            f'concessionnaire vehicule electrique {city}',
            f'magasin velo electrique {city}',
            f'distributeur trottinette electrique {city}',
            f'entrepot velo electrique {city}',
            f'importateur vehicule electrique {city}',
        ],
        'it': [
            f'concessionario veicolo elettrico {city}',
            f'negozio bici elettrica {city}',
            f'distributore monopattino elettrico {city}',
            f'magazzino bici elettrica {city}',
            f'importatore veicolo elettrico {city}',
        ],
        'ja': [
            f'電動車 販売店 {city}',
            f'電動自転車 店 {city}',
            f'電動スクーター 販売 {city}',
            f'電動自転車 倉庫 {city}',
            f'電動車 輸入業者 {city}',
        ],
        'ko': [
            f'전기자동차 딜러 {city}',
            f'전기자전거 매장 {city}',
            f'전기스쿠터 대리점 {city}',
            f'전기자전거 창고 {city}',
            f'전기차 수입업체 {city}',
        ],
    }

    # Dimension 2: Energy storage / battery warehouses
    storage_terms = {
        'en': [
            f'energy storage company {city}',
            f'battery warehouse distributor {city}',
            f'solar battery storage business {city}',
            f'lithium battery wholesale {city}',
            f'energy storage system integrator {city}',
        ],
        'de': [
            f'energiespeicher unternehmen {city}',
            f'batterie großhandel lager {city}',
            f'solar batterie speicher firma {city}',
            f'lithium batterie großhandel {city}',
            f'energiespeicher system integrator {city}',
        ],
        'ru': [
            f'компания хранения энергии {city}',
            f'склад батарей опт {city}',
            f'солнечные батареи хранение {city}',
            f'литиевые батареи опт {city}',
            f'интегратор систем хранения энергии {city}',
        ],
        'es': [
            f'empresa almacenamiento energia {city}',
            f'almacen baterias mayorista {city}',
            f'energia solar almacenamiento {city}',
            f'baterias litio mayorista {city}',
            f'integrador sistemas almacenamiento {city}',
        ],
        'fr': [
            f'entreprise stockage energie {city}',
            f'entrepot batteries grossiste {city}',
            f'energie solaire stockage {city}',
            f'batteries lithium grossiste {city}',
            f'integrateur systeme stockage {city}',
        ],
        'it': [
            f'azienda accumulo energia {city}',
            f'magazzino batterie ingrosso {city}',
            f'energia solare accumulo {city}',
            f'batterie litio ingrosso {city}',
            f'integratore sistema accumulo {city}',
        ],
        'ja': [
            f'蓄電池 企業 {city}',
            f'バッテリー 倉庫 卸売 {city}',
            f'太陽光 蓄電 ビジネス {city}',
            f'リチウム電池 卸売 {city}',
            f'蓄電システム インテグレーター {city}',
        ],
        'ko': [
            f'에너지 저장 기업 {city}',
            f'배터리 창고 도매 {city}',
            f'태양광 배터리 저장 {city}',
            f'리튬 배터리 도매 {city}',
            f'에너지 저장 시스템 통합업체 {city}',
        ],
    }

    ev = ev_terms.get(lang, ev_terms['en'])
    storage = storage_terms.get(lang, storage_terms['en'])
    return ev + storage

# 10 countries, 1 URL each - focused single URL per browser
COUNTRIES_10 = [
    'United_States', 'Russia', 'Germany', 'India', 'Spain',
    'Japan', 'France', 'United_Kingdom', 'Italy', 'South_Korea'
]
progress = load_progress()
done = set(progress.get('done_tasks', []))

batches = []
for country in COUNTRIES_10:
    info = COUNTRIES[country]
    lang = info.get('lang', 'en')
    cities = info['cities']
    random.shuffle(cities)

    selected = None
    for city in cities:
        queries = build_focused_queries(lang, city, country)
        for q in queries:
            url = f'https://www.google.com/maps/search/{q.replace(" ","+")}'
            if url not in done:
                selected = {'country': country, 'city': city, 'query': q, 'url': url}
                break
        if selected:
            break

    if selected:
        batches.append(selected)
        json.dump([selected], open(f'_batch_f_{country}.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)

        import glob, csv
        try:
            files = glob.glob(f'{country}/*.csv')
            count = sum(len(list(csv.reader(open(f,encoding='utf-8-sig'))))-1 for f in files)
        except:
            count = 0
        dim = '储能' if any(k in q.lower() for k in ['storage','battery','speicher','батаре','almacen','stockage','accumulo','蓄電','저장']) else '电动车'
        print(f'OK {country} ({dim}): {city} - {q[:55]}... | current: {count}')

json.dump(batches, open('_batch_focused_all.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
print(f'\nTotal: {len(batches)} focused single-URL batches (EV shops + storage warehouses, NO charging)')
