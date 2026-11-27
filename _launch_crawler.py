# -*- coding: utf-8 -*-
"""启动全球爬虫 (3进程 x 6并发 = 18标签页, 低内存防风控)
爬一条存一条(flush+fsync), 已爬URL自动跳过; 失败URL重试不丢。
"""
import os, subprocess, time, ctypes

PY = r'C:\Users\Administrator\python-sdk\python3.13.2\python.exe'
SCRIPT = r'.\_crawl_fast.py'
BASE = r'.'   # _global_queue.json/_done_urls.log 在此
OUT = BASE
LOGDIR = BASE

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright'))

DETACHED = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
creationflags = DETACHED | CREATE_NEW_PROCESS_GROUP

N_PROC = 3
CONC = 4
print(f"启动全球爬虫: {N_PROC}进程 x {CONC}并发 = {N_PROC*CONC}标签页", flush=True)
print(f"队列: {BASE}\\_global_queue.json (689k URL, 已爬自动跳过)", flush=True)
print(f"输出: {BASE}\\<国家>\\<国家>_energy.csv (爬一条存一条)", flush=True)

pids = []
for i in range(N_PROC):
    log = os.path.join(LOGDIR, f'_crawler_p{i}.log')
    errlog = os.path.join(LOGDIR, f'_crawler_p{i}_err.log')
    for p in (log, errlog):
        try: open(p, 'w').close()
        except: pass
    args = [PY, SCRIPT,
            '--process-id', str(i),
            '--total-processes', str(N_PROC),
            '--concurrency', str(CONC),
            '--base', BASE,
            '--out', OUT]
    try:
        with open(log, 'w', encoding='utf-8') as fout, open(errlog, 'w', encoding='utf-8') as ferr:
            p = subprocess.Popen(args, stdout=fout, stderr=ferr, cwd=LOGDIR,
                                 env=os.environ.copy(), creationflags=creationflags)
        pids.append(p.pid)
        print(f"  爬虫 pid{i} PID={p.pid}", flush=True)
    except Exception as e:
        print(f"  爬虫 pid{i} FAILED: {e}", flush=True)
    time.sleep(4)

print(f"\n爬虫PIDs={pids}, 等待25秒后检查...", flush=True)
time.sleep(25)
k = ctypes.windll.kernel32
for i, pid in enumerate(pids):
    h = k.OpenProcess(0x1000, False, int(pid))
    if h:
        code = ctypes.c_ulong(); ok = k.GetExitCodeProcess(h, ctypes.byref(code)); k.CloseHandle(h)
        alive = bool(ok) and code.value == 259
        print(f"  爬虫 pid{i} PID={pid}: {'ALIVE' if alive else 'DEAD code='+str(code.value)}", flush=True)
print(f"\n=== 爬虫日志最新行 ===", flush=True)
for i in range(N_PROC):
    log = os.path.join(LOGDIR, f'_crawler_p{i}.log')
    try:
        with open(log, 'r', encoding='utf-8', errors='replace') as f:
            lines = f.read().splitlines()
        print(f"  --- 爬虫 pid{i} ({len(lines)}行) ---", flush=True)
        for line in lines[-4:]:
            print(f"    {line}", flush=True)
    except Exception as e:
        print(f"  pid{i}: {e}", flush=True)
