# -*- coding: utf-8 -*-
"""启动 6 个详情抓取子进程 (并发 16, total-processes=6)
用法: python _launch6.py
"""
import os, sys, subprocess, time

PY = r'C:\Users\Administrator\python-sdk\python3.13.2\python.exe'
SCRIPT = r'.\_enrich_details.py'
BASE = r'.\whatsapp-chatgpt-master\客户数据'
OUT = BASE
LOGDIR = r'.'

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright'))

# 用 CREATE_NEW_CONSOLE 独立进程, 不随父进程退出
DETACHED = 0x00000008  # DETACHED_PROCESS
CREATE_NEW_PROCESS_GROUP = 0x00000200
creationflags = DETACHED | CREATE_NEW_PROCESS_GROUP

print(f"启动 6 个详情抓取进程 (concurrency=16, total-processes=6)", flush=True)
print(f"断点续跑: 已完成 6,467 条会自动跳过", flush=True)

pids = []
for i in range(6):
    log = os.path.join(LOGDIR, f'_enricher_p{i}.log')
    errlog = os.path.join(LOGDIR, f'_enricher_p{i}_err.log')
    # 清空旧日志
    try:
        open(log, 'w').close()
        open(errlog, 'w').close()
    except Exception:
        pass
    args = [PY, SCRIPT,
            '--base', BASE,
            '--out', OUT,
            '--concurrency', '16',
            '--total-processes', '6',
            '--process-id', str(i),
            '--limit', '0']
    try:
        with open(log, 'w', encoding='utf-8') as fout, \
             open(errlog, 'w', encoding='utf-8') as ferr:
            p = subprocess.Popen(args, stdout=fout, stderr=ferr,
                                 cwd=LOGDIR, env=os.environ.copy(),
                                 creationflags=creationflags)
        pids.append(p.pid)
        print(f"  pid{i} started, PID={p.pid}", flush=True)
    except Exception as e:
        print(f"  pid{i} FAILED: {e}", flush=True)
    time.sleep(3)

print(f"\n全部 6 进程已启动: PIDs={pids}", flush=True)
print(f"等待 15 秒后检查状态...", flush=True)
time.sleep(15)

# 检查进程是否还活着
print(f"\n=== 进程存活检查 ===", flush=True)
import ctypes
for i, pid in enumerate(pids):
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, int(pid))
    if h:
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        alive = bool(ok) and code.value == 259
        print(f"  pid{i} PID={pid}: {'ALIVE' if alive else 'DEAD exit=' + str(code.value)}", flush=True)
    else:
        print(f"  pid{i} PID={pid}: DEAD (OpenProcess failed)", flush=True)

# 检查日志
print(f"\n=== 各分片日志最新行 ===", flush=True)
for i in range(6):
    log = os.path.join(LOGDIR, f'_enricher_p{i}.log')
    errlog = os.path.join(LOGDIR, f'_enricher_p{i}_err.log')
    try:
        with open(log, 'r', encoding='utf-8', errors='replace') as f:
            lines = f.read().splitlines()
        print(f"  --- pid{i} (stdout, {len(lines)} lines) ---", flush=True)
        for line in lines[-3:]:
            print(f"    {line}", flush=True)
    except Exception as e:
        print(f"  pid{i} stdout 读失败: {e}", flush=True)
    try:
        with open(errlog, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()
        if content.strip():
            print(f"  --- pid{i} stderr ---", flush=True)
            for line in content.splitlines()[-5:]:
                print(f"    {line}", flush=True)
    except Exception:
        pass
