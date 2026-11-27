import psutil
r = psutil.virtual_memory()
procs = [p for p in psutil.process_iter(['name']) if p.info['name'] and 'python' in p.info['name'].lower()]
print(f"RAM: {r.percent}% ({r.used//1024//1024}MB)")
print(f"Python processes: {len(procs)}")
for p in procs:
    print(f"  PID {p.pid} | {p.memory_info().rss//1024//1024}MB")
