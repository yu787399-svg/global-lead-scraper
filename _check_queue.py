import json
q = json.load(open(r'.\_global_queue.json','r',encoding='utf-8'))
done = set()
for l in open(r'.\_done_urls.log','r',encoding='utf-8',errors='replace'):
    l = l.strip()
    if l: done.add(l)
pending = [x for x in q if x['url'] not in done]
print(f'Queue total: {len(q):,}')
print(f'Done log:    {len(done):,}')
print(f'Pending:     {len(pending):,}')
print(f'First 3 pending URLs:')
for x in pending[:3]:
    u = x['url'][:100]
    print('  ' + u)
print()

# 算 v2 的两个 slice
total_processes = 2
for pid in range(total_processes):
    slice_size = max(100, len(pending) // total_processes)
    start = pid * slice_size
    end = start + slice_size if pid < total_processes - 1 else len(pending)
    print(f'PID {pid}: slice {start:,}-{end:,} = {end-start:,} URLs')
