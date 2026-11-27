import psutil, os, csv

r = psutil.virtual_memory()
print(f'RAM: {r.percent}% ({r.used//1024//1024}MB/{r.total//1024//1024}MB)')

procs = list(psutil.process_iter(['pid','name','cmdline']))
py_procs = [p for p in procs if p.info['name'] and 'python' in p.info['name'].lower()]
print(f'Python procs: {len(py_procs)}')
for p in py_procs:
    ram = p.memory_info().rss // 1024 // 1024
    cmd = ''
    if p.info.get('cmdline'):
        cmd = ' '.join(p.info['cmdline'][:3])
    print(f'  PID {p.info["pid"]} | {ram}MB | {cmd[:80]}')

BASE = r"."
total = 0; with_phone = 0
for d in os.listdir(BASE):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'): continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if not os.path.exists(csvp) or os.path.getsize(csvp) == 0: continue
    with open(csvp,'r',encoding='utf-8-sig',errors='replace') as f:
        r = csv.DictReader(f)
        for row in r:
            total += 1
            if row.get('phone','').strip(): with_phone += 1
print(f'\nCSV: {total:,} | 有电话: {with_phone:,} ({with_phone*100//max(total,1)}%)')

if os.path.exists(os.path.join(BASE, '_whatsapp_validated.csv')):
    with open(os.path.join(BASE, '_whatsapp_validated.csv'),'r',encoding='utf-8-sig',errors='replace') as f:
        wa_total = sum(1 for _ in f) - 1
    print(f'WhatsApp 已验证: {wa_total:,}')
