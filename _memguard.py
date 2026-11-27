# -*- coding: utf-8 -*-
"""内存守卫 - 每 2 分钟检查内存, 低于 2GB 自动清理 chrome 进程"""
import os, sys, subprocess, time, ctypes

ROOT = r'.'
LOG = os.path.join(ROOT, '_memguard.log')
MIN_FREE_GB = 3.0  # 最低空闲内存阈值

def get_free_ram_gb():
    import psutil
    return psutil.virtual_memory().available / (1024**3)

def kill_zombie_chrome():
    """杀掉 chrome 僵尸进程 (Playwright 子进程)"""
    import psutil
    killed = 0
    for p in psutil.process_iter(['pid', 'name', 'memory_info']):
        try:
            if p.info['name'] and 'chrome' in p.info['name'].lower():
                mem = p.info['memory_info'].rss / (1024**2)
                # 只杀内存超过 300MB 的 chrome 进程 (僵尸标签页)
                if mem > 300:
                    p.kill()
                    killed += 1
        except:
            pass
    return killed

def log(msg):
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] {msg}\n')
        f.flush()

def main():
    free = get_free_ram_gb()
    if free < MIN_FREE_GB:
        log(f'内存低! {free:.1f}GB < {MIN_FREE_GB}GB, 清理 chrome 僵尸进程')
        killed = kill_zombie_chrome()
        time.sleep(3)
        free2 = get_free_ram_gb()
        log(f'清理了 {killed} 个 chrome 进程, 内存恢复到 {free2:.1f}GB')

        # 如果清理后仍然低, 杀掉最新的 enrich 进程 (心跳会自动重启)
        if free2 < MIN_FREE_GB:
            import psutil
            # 找内存最大的 enrich 进程杀掉
            targets = []
            for p in psutil.process_iter(['pid', 'name', 'cmdline', 'memory_info']):
                try:
                    if p.info['name'] and 'python' in p.info['name'].lower():
                        cl = ' '.join(p.info['cmdline'] or [])
                        if '_enrich_details' in cl or '_enrich_uk' in cl:
                            mem = p.info['memory_info'].rss / (1024**2)
                            targets.append((p.info['pid'], mem))
                except:
                    pass
            targets.sort(key=lambda x: -x[1])  # 按内存降序
            # 只杀内存最大的 1 个
            if targets:
                pid, mem = targets[0]
                try:
                    psutil.Process(pid).kill()
                    log(f'杀掉内存最大进程 PID={pid} ({mem:.0f}MB), 心跳会自动重启')
                except:
                    pass
    else:
        log(f'内存正常: {free:.1f}GB')

if __name__ == '__main__':
    main()
