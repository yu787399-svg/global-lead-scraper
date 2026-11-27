# -*- coding: utf-8 -*-
"""B2B 爬虫看门狗启动器 (DETACHED):
子进程崩溃/退出且未写 alldone.flag 时自动重启 (CSV/done.log 增量续跑)。
用法: python _launch_b2b.py g4|iy
"""
import subprocess, sys, os, time

ROOT = r'.'
BASE2 = os.path.join(ROOT, 'whatsapp-chatgpt-master', '客户数据')
PY = r'C:\Users\Administrator\python-sdk\python3.13.2\python.exe'
SCRIPT = os.path.join(ROOT, '_crawl_b2b.py')
FLAGS = {
    'g4': os.path.join(BASE2, '_trade_g4_alldone.flag'),
    'iy': os.path.join(BASE2, '_trade_iy_alldone.flag'),
}
LOGS = {
    'g4': ('_b2b_g4.log', '_b2b_g4_err.log'),
    'iy': ('_b2b_iy.log', '_b2b_iy_err.log'),
}

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else 'g4'
    flag = FLAGS[src]
    out_log, err_log = (os.path.join(ROOT, x) for x in LOGS[src])
    if os.path.exists(flag):
        os.remove(flag)
    env = dict(os.environ)
    env['PLAYWRIGHT_BROWSERS_PATH'] = os.path.join(env.get('LOCALAPPDATA', ''), 'ms-playwright')
    restart = 0
    while restart < 40:
        if os.path.exists(flag):
            print(f'[watchdog {src}] 完成标记存在, 全部结束', flush=True)
            return
        print(f'[watchdog {src}] 第 {restart+1} 次启动 {time.strftime("%H:%M:%S")}', flush=True)
        with open(out_log, 'a', encoding='utf-8') as fo, \
             open(err_log, 'a', encoding='utf-8') as fe:
            fo.write(f'\n[watchdog] launch #{restart+1} {time.strftime("%H:%M:%S")}\n'); fo.flush()
            p = subprocess.Popen(
                [PY, SCRIPT, src], cwd=ROOT, env=env,
                stdout=fo, stderr=fe,
                creationflags=0x00000008 | 0x00000200,  # DETACHED_PROCESS|CREATE_NEW_PROCESS_GROUP
                close_fds=True)
            rc = p.wait()
        print(f'[watchdog {src}] 子进程退出 rc={rc} {time.strftime("%H:%M:%S")}', flush=True)
        if os.path.exists(flag):
            print(f'[watchdog {src}] 全部完成', flush=True)
            return
        restart += 1
        time.sleep(20)
    print(f'[watchdog {src}] 超过最大重启次数, 停止', flush=True)

if __name__ == '__main__':
    main()
