# -*- coding: utf-8 -*-
"""启动 8 个详情抓取(补全)进程 (8进程 x 16并发 = 128标签页)
每个进程处理总表的一个分片, 断点续跑(_enriched_done.log), 独立输出文件。
超时已缩短: Maps 10s/h1 4s/官网6s/单条24s
"""
import os, subprocess, time, ctypes

PY = r'C:\Users\Administrator\python-sdk\python3.13.2\python.exe'
SCRIPT = r'.\_enrich_details.py'
DATA = r'.\whatsapp-chatgpt-master\客户数据'
CWD = r'.'
LOGDIR = CWD

os.environ['PLAYWRIGHT_BROWSERS_PATH'] = os.path.join(
    os.environ.get('LOCALAPPDATA', ''), 'ms-playwright')

DETACHED = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
creationflags = DETACHED | CREATE_NEW_PROCESS_GROUP

N_PROC = 8
CONC = 16
print(f"启动详情抓取: {N_PROC}进程 x {CONC}并发 = {N_PROC*CONC}标签页", flush=True)
print(f"数据目录(base/out): {DATA}", flush=True)

pids = []
for i in range(N_PROC):
    log = os.path.join(LOGDIR, f'_enricher_p{i}.log')
    errlog = os.path.join(LOGDIR, f'_enricher_p{i}_err.log')
    for p in (log, errlog):
        try:
            open(p, 'w').close()
        except Exception:
            pass
    args = [PY, SCRIPT,
            '--base', DATA,
            '--out', DATA,
            '--concurrency', str(CONC),
            '--total-processes', str(N_PROC),
            '--process-id', str(i),
            '--limit', '0']
    try:
        with open(log, 'w', encoding='utf-8') as fout, open(errlog, 'w', encoding='utf-8') as ferr:
            p = subprocess.Popen(args, stdout=fout, stderr=ferr, cwd=CWD,
                                 env=os.environ.copy(), creationflags=creationflags)
        pids.append(p.pid)
        print(f"  enricher pid{i} PID={p.pid}", flush=True)
    except Exception as e:
        print(f"  enricher pid{i} FAILED: {e}", flush=True)
    time.sleep(3)

print(f"\nenricher PIDs={pids}, 等待20秒后检查存活...", flush=True)
time.sleep(20)
k = ctypes.windll.kernel32
print("\n=== 进程存活状态 ===", flush=True)
for i, pid in enumerate(pids):
    h = k.OpenProcess(0x1000, False, int(pid))
    if h:
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        alive = bool(ok) and code.value == 259
        print(f"  enricher pid{i} PID={pid}: {'ALIVE' if alive else 'DEAD code=' + str(code.value)}",
              flush=True)
    else:
        print(f"  enricher pid{i} PID={pid}: OpenProcess 失败(可能已退出)", flush=True)
