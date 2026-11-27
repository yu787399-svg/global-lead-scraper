import json
q=json.load(open('_global_queue.json','r',encoding='utf-8'))
r=[x for x in q if x['status']=='failed']
for x in r: x['status']='pending'
json.dump(q, open('_global_queue.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
d=sum(1 for x in q if x['status']=='done')
p=sum(1 for x in q if x['status']!='done')
print(f'reset {len(r)} failed -> pending; done={d}; pending={p}')
