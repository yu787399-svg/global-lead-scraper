import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from _phone_enrich import find_show_records_no_phone, save_search_list, generate_browser_search_tasks

records = find_show_records_no_phone(limit=60)
save_search_list(records, '_phone_search_list2.json')
tasks = generate_browser_search_tasks(records, batch_size=20)
with open('_phone_tasks2.json', 'w', encoding='utf-8') as f:
    json.dump(tasks, f, ensure_ascii=False, indent=2)
print(f'\nNext batch companies (first 20):')
for r in records[:20]:
    print(f"  {r['country']}: {r['company']}")
