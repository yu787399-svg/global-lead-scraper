# -*- coding: utf-8 -*-
"""DETACHED 拉起全部看门狗: 3 全球爬虫 + 8 UK 贸易商补全
由 schtasks 调用, 进程归 Windows Task Scheduler 管理, 不随 Shell 退出被杀。
"""
import os, subprocess, sys, time

ROOT = r'.'
PY = r'C:\Users\Administrator\python-sdk\python3.13.2\python.exe'
SUP = os.path.join(ROOT, '_supervise.py')
BASE2 = os.path.join(ROOT, 'whatsapp-chatgpt-master', '客户数据')
env = dict(os.environ)
env['PLAYWRIGHT_BROWSERS_PATH'] = os.path.join(env.get('LOCALAPPDATA', ''), 'ms-playwright')
FLAGS = 0x00000008 | 0x00000200

jobs = []
# 全球爬虫 3 分片 (各 6 并发)
for i in range(3):
    jobs.append((f'crawl{i}', [os.path.join(ROOT, '_crawl_fast.py'),
        '--process-id', str(i), '--total-processes', '3', '--concurrency', '6',
        '--base', ROOT, '--out', ROOT]))
# UK 贸易商 Maps 补全 4 分片 (降并发省内存)
for i in range(4):
    jobs.append((f'uk{i}', [os.path.join(ROOT, '_enrich_uk.py'), str(i), '4]))

# 先清旧 stop flag
for name, _ in jobs:
    sf = os.path.join(ROOT, f'_stop_{name}.flag')
    if os.path.exists(sf):
        os.remove(sf)

pids = []
for name, args in jobs:
    p = subprocess.Popen([PY, SUP, name] + args, cwd=ROOT, env=env,
                         creationflags=FLAGS, close_fds=True)
    pids.append((name, p.pid))
    print(f'{name} supervisor PID={p.pid}', flush=True)
    time.sleep(2)
print('全部看门狗已启动:', pids, flush=True)
# 保持运行 60s 确保子进程全部起来
time.sleep(60)
print('启动完成, 退出', flush=True)
