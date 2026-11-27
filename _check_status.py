import csv
from collections import Counter

with open('_whatsapp_validated.csv','r',encoding='utf-8-sig') as f:
    r = csv.DictReader(f)
    results = list(r)

print('状态分布:')
for k, v in Counter(x['status'] for x in results).most_common():
    print(f'  {v:>4}  {k}')

print()
print('有 WhatsApp 的（前 10）:')
cnt = 0
for x in results:
    if x['valid'] == 'True':
        cname = x["company"][:28]
        print(f'  {cname:28s} | {x["phone"]}')
        cnt += 1
        if cnt >= 10: break

print()
errors = [x for x in results if 'error' in x['status']]
if errors:
    print(f'错误样本（前 5）:')
    for x in errors[:5]:
        cname = x["company"][:28]
        print(f'  {cname:28s} | {x["phone"]} | {x["status"]}')

print()
valid_cnt = sum(1 for x in results if x['valid']=='True')
invalid_cnt = sum(1 for x in results if x['valid']=='False')
print(f'汇总:')
print(f'  总检测: {len(results)}')
print(f'  有效: {valid_cnt}')
print(f'  无效: {invalid_cnt}')
print(f'  错误: {len(errors)}')
