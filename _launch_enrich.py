# -*- coding: utf-8 -*-
"""DETACHED 启动 8 个详情补全进程 (全量_相关企业.csv 166k)
进程独立于交互会话, 会话切换不被杀。断点续跑。
"""
import os, subprocess, time

PY = r'C:\Users\Administrator\python-sdk\python3.13.2\python.exe'
ROOT = r'.'
SCRIPT = os.path.join(ROOT, '_enrich_details.py')
BASE2 = os.path.join(ROOT, 'whatsapp-chatgpt-master', '客户数据')
N = 8
CONC = 8

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',
                      os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright'))
flags = 0x00000008 | 0x00000200
pids = []
for i in range(N):
    log = os.path.join(ROOT, f'_enricher_p{i}.log')
    err = os.path.join(ROOT, f'_enricher_p{i}_err.log')
    open(log, 'w', encoding='utf-8').close()
    open(err, 'w', encoding='utf-8').close()
    args = [PY, SCRIPT, '--base', BASE2,
            '--process-id', str(i), '--total-processes', str(N),
            '--concurrency', str(CONC)]
    with open(log, 'w', encoding='utf-8') as fo, open(err, 'w', encoding='utf-8') as fe:
        p = subprocess.Popen(args, stdout=fo, stderr=fe, cwd=ROOT,
                             env=os.environ.copy(), creationflags=flags)
    pids.append(p.pid)
    print(f'enricher pid{i} PID={p.pid}', flush=True)
    time.sleep(3)
print('PIDs =', pids, flush=True)
