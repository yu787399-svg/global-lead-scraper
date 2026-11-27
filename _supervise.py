# -*- coding: utf-8 -*-
"""通用看门狗 (DETACHED 运行): 子进程退出/被杀 -> 自动重启, 断点续跑。
用法: python _supervise.py <任务名> <脚本.py> [脚本参数...]
停止: 在 d:\\...\\btd_data 下建 _stop_<任务名>.flag
日志: _sup_<任务名>.log / _sup_<任务名>_err.log (子进程输出, 追加)
"""
import subprocess, sys, os, time

ROOT = r'.'
PY = r'C:\Users\Administrator\python-sdk\python3.13.2\python.exe'

def main():
    name = sys.argv[1]
    script = sys.argv[2]
    script_args = sys.argv[3:]
    stop_flag = os.path.join(ROOT, f'_stop_{name}.flag')
    out_log = os.path.join(ROOT, f'_sup_{name}.log')
    err_log = os.path.join(ROOT, f'_sup_{name}_err.log')
    if not os.path.isabs(script):
        script = os.path.join(ROOT, script)
    env = dict(os.environ)
    env['PLAYWRIGHT_BROWSERS_PATH'] = os.path.join(env.get('LOCALAPPDATA', ''), 'ms-playwright')

    restart = 0
    while restart < 200:
        if os.path.exists(stop_flag):
            print(f'[sup {name}] 发现 stop flag, 退出', flush=True)
            return
        with open(out_log, 'a', encoding='utf-8') as fo, open(err_log, 'a', encoding='utf-8') as fe:
            fo.write(f'\n[sup {name}] launch #{restart+1} {time.strftime("%Y-%m-%d %H:%M:%S")}\n'); fo.flush()
            p = subprocess.Popen([PY, script] + script_args, cwd=ROOT, env=env,
                                 stdout=fo, stderr=fe,
                                 creationflags=0x00000008 | 0x00000200, close_fds=True)
            rc = p.wait()
        print(f'[sup {name}] 子进程退出 rc={rc} {time.strftime("%H:%M:%S")}', flush=True)
        if os.path.exists(stop_flag):
            return
        restart += 1
        time.sleep(min(15 + restart * 2, 60))
    print(f'[sup {name}] 超过重启上限', flush=True)

if __name__ == '__main__':
    main()
