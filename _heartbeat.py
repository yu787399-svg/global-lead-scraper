# -*- coding: utf-8 -*-
"""心跳看门狗 v3 - 用 PID 文件避免重复启动
每个进程启动时写 PID 到 _pid_{name}.flag
心跳检查 PID 文件 + 进程是否存活
"""
import os, sys, subprocess, time, ctypes

ROOT = r'.'
PY = r'C:\Users\Administrator\python-sdk\python3.13.2\python.exe'
LOG = os.path.join(ROOT, '_heartbeat.log')
PIDDIR = ROOT
env = dict(os.environ)
env['PLAYWRIGHT_BROWSERS_PATH'] = os.path.join(env.get('LOCALAPPDATA', ''), 'ms-playwright')

# 任务定义: (名称, 脚本, 参数列表)
TASKS = []
BASE2 = os.path.join(ROOT, 'whatsapp-chatgpt-master', '客户数据')

for i in range(3):
    # 直接跑 crawl_fast (launch_crawler 启动后自退会导致心跳误判重复拉起, 造成进程泄漏)
    TASKS.append((f'crawler{i}', '_crawl_fast.py',
                  ['--process-id', str(i), '--total-processes', '3',
                   '--concurrency', '4', '--base', ROOT, '--out', ROOT]))

for i in range(3):
    TASKS.append((f'enr{i}', '_enrich_details.py',
                  ['--base', BASE2, '--process-id', str(i),
                   '--total-processes', '3', '--concurrency', '4']))

def is_pid_alive(pid):
    """检查 PID 是否在运行且是 python 进程"""
    try:
        import psutil
        p = psutil.Process(pid)
        return p.is_running() and 'python' in (p.name() or '').lower()
    except:
        return False

def is_running(name):
    """检查 PID 文件"""
    pidfile = os.path.join(PIDDIR, f'_pid_{name}.txt')
    if not os.path.exists(pidfile):
        return False
    try:
        pid = int(open(pidfile, 'r').read().strip())
        return is_pid_alive(pid)
    except:
        return False

def log(msg):
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] {msg}\n')
        f.flush()

def main():
    started = []
    for name, script, args in TASKS:
        sf = os.path.join(ROOT, f'_stop_{name}.flag')
        if os.path.exists(sf):
            continue
        if is_running(name):
            continue
        # 进程不在, 启动
        # 写 PID 文件 (用 wrapper)
        full_script = os.path.join(ROOT, script)
        cmd = [PY, full_script] + args
        try:
            p = subprocess.Popen(cmd, cwd=ROOT, env=env,
                                 creationflags=0x00000008 | 0x00000200,
                                 close_fds=True,
                                 stdout=open(os.path.join(ROOT, f'_{name}.log'), 'a', encoding='utf-8'),
                                 stderr=open(os.path.join(ROOT, f'_{name}_err.log'), 'a', encoding='utf-8'))
            # 写 PID 文件
            with open(os.path.join(PIDDIR, f'_pid_{name}.txt'), 'w') as f:
                f.write(str(p.pid))
            started.append(f'{name}(PID={p.pid})')
            time.sleep(3)
        except Exception as e:
            log(f'启动失败 {name}: {e}')
    if started:
        log(f'启动: {", ".join(started)}')
    else:
        log('全部存活')

if __name__ == '__main__':
    main()
