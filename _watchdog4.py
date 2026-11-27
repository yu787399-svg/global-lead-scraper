# -*- coding: utf-8 -*-
"""看门狗 v4: 7小时超时 + 320GB流量限制 + 内存守护
每2分钟检查, 超时或超流量则杀所有爬虫/详情进程
"""
import os, time, subprocess, ctypes

ROOT = r'.'
LOG = os.path.join(ROOT, '_watchdog4.log')
START_FILE = os.path.join(ROOT, '_wd4_start.txt')
START_BYTES_FILE = os.path.join(ROOT, '_wd4_bytes.txt')
MAX_HOURS = 7
MAX_GB = 320.0
MIN_RAM_GB = 2.0

def log(msg):
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] {msg}\n')
        f.flush()

def get_net_bytes():
    """获取所有网卡接收字节总数"""
    try:
        import psutil
        total = 0
        for v in psutil.net_io_counters(pernic=True).values():
            total += v.bytes_recv + v.bytes_sent
        return total
    except:
        return 0

def get_free_ram_gb():
    try:
        import psutil
        return psutil.virtual_memory().available / (1024**3)
    except:
        return 999

def kill_all():
    """杀所有 crawler + enrich 进程"""
    killed = []
    try:
        import psutil
        for p in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                if p.info['name'] and 'python' in p.info['name'].lower():
                    cmd = ' '.join(p.info['cmdline'] or [])
                    if '_crawl_fast' in cmd or '_enrich_details' in cmd or '_launch_crawler' in cmd:
                        p.kill()
                        killed.append(p.info['pid'])
            except:
                pass
    except:
        pass
    # 清理 PID 文件
    for pat in ['_pid_crawler*.txt', '_pid_enr*.txt']:
        import glob
        for f in glob.glob(os.path.join(ROOT, pat)):
            try: os.remove(f)
            except: pass
    return killed

def main():
    now = time.time()
    # 初始化起始时间和流量
    if not os.path.exists(START_FILE):
        with open(START_FILE, 'w') as f:
            f.write(str(now))
        with open(START_BYTES_FILE, 'w') as f:
            f.write(str(get_net_bytes()))
        log('看门狗启动: 7小时 + 320GB限制')
        return

    start = float(open(START_FILE).read().strip())
    start_bytes = int(open(START_BYTES_FILE).read().strip())
    elapsed_h = (now - start) / 3600
    cur_bytes = get_net_bytes()
    used_gb = (cur_bytes - start_bytes) / (1024**3)
    free_ram = get_free_ram_gb()

    log(f'运行={elapsed_h:.1f}h/7h, 流量={used_gb:.1f}GB/320GB, 内存={free_ram:.1f}GB')

    # 检查超时
    if elapsed_h >= MAX_HOURS:
        k = kill_all()
        log(f'!!! 7小时到, 杀掉 {len(k)} 个进程: {k}')
        # 清除起始文件以便下次手动重启
        try: os.remove(START_FILE)
        except: pass
        return

    # 检查流量
    if used_gb >= MAX_GB:
        k = kill_all()
        log(f'!!! 320GB流量到, 杀掉 {len(k)} 个进程: {k}')
        try: os.remove(START_FILE)
        except: pass
        return

    # 内存守护: 清理 chrome 僵尸
    if free_ram < MIN_RAM_GB:
        try:
            import psutil
            for p in psutil.process_iter(['pid', 'name', 'memory_info']):
                try:
                    if p.info['name'] == 'chrome.exe':
                        mb = p.info['memory_info'].rss / (1024*1024)
                        if mb > 400:
                            p.kill()
                except: pass
        except: pass
        log(f'内存不足 {free_ram:.1f}GB, 清理chrome僵尸')

if __name__ == '__main__':
    main()
