"""统计当前精准数据量 (同 _status.py 口径)"""
import os, csv, json
BASE = os.path.dirname(os.path.abspath(__file__))
BLACKLIST = ['charging','charger','supercharger','shopping','mall','retail store',
             'computer store','car dealership','auto repair','gas station',
             'restaurant','cafe','hotel','hospital','pharmacy','bank','school','recycl']
WHITELIST = ['battery','lithium','lfp','energy storage','electric vehicle','ev ',
             'electric motorcycle','e-bike','ebike','e-scooter','solar energy','solar panel']
total = 0; phone = 0; precise = 0; wa = 0
for d in os.listdir(BASE):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'): continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if not os.path.exists(csvp): continue
    try:
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            for row in csv.DictReader(f):
                total += 1
                p = (row.get('phone') or '').strip()
                c = (row.get('category') or '').strip()
                if p: phone += 1
                if (row.get('whatsapp_link') or '').strip(): wa += 1
                t = ((row.get('company') or '') + ' ' + c + ' ' + (row.get('query') or '')).lower()
                if p and c and any(g in t for g in WHITELIST) and not any(b in t for b in BLACKLIST):
                    precise += 1
    except Exception: pass
print(f"total={total:,} phone={phone:,} ({phone*100//max(total,1)}%) wa_link={wa:,} precise={precise:,}")
q = json.load(open(os.path.join(BASE, '_global_queue.json'), encoding='utf-8'))
done = set(json.load(open(os.path.join(BASE, '_scraped_urls.json'), encoding='utf-8')))
print(f"queue={len(q):,} done={len(done):,} pending={sum(1 for x in q if x['url'] not in done):,}")
