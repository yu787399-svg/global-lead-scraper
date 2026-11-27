"""检查展会数据现状"""
import json, os, glob, sys, importlib.util

all_shows = {}
show_dir = '_show_results'

for f in sorted(glob.glob(os.path.join(show_dir, '*.json'))):
    fname = os.path.basename(f)
    with open(f, encoding='utf-8') as fp:
        data = json.load(fp)
    
    if 'tbse26' in fname:
        key = 'tbse26'
    elif 'mapyourshow' in fname:
        key = 'mapyourshow'
    elif 'other' in fname:
        key = 'other_shows'
    else:
        key = fname.rsplit('_', 1)[0]
    
    if key not in all_shows:
        all_shows[key] = {'total': 0, 'phone': 0, 'email': 0, 'countries': set()}
    
    for item in data:
        all_shows[key]['total'] += 1
        if item.get('phone'):
            all_shows[key]['phone'] += 1
        if item.get('email'):
            all_shows[key]['email'] += 1
        c = item.get('country', '')
        if c:
            all_shows[key]['countries'].add(c)

grand = 0
for k, v in sorted(all_shows.items()):
    grand += v['total']
    print(f"{k:30s} {v['total']:4d} 条 | {len(v['countries']):3d} 国 | phone:{v['phone']:3d} email:{v['email']:3d}")
print(f"\nGRAND TOTAL: {grand}")

print("\n=== 尚未抓取的展会（有batch config无实际数据）===")
try:
    spec = importlib.util.spec_from_file_location('_batch_shows', '_batch_shows.py')
    bs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bs)
    for show in bs.SHOWS:
        found = False
        for fname in glob.glob(os.path.join(show_dir, f"{show['id']}*.json")):
            found = True
        if not found:
            print(f"  [MISSING] P{show['priority']} {show['id']:35s} {show['name']}")
            for url in show['urls']:
                print(f"            -> {url[:90]}")
except Exception as e:
    print(f"  Error: {e}")
