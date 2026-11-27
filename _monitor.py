# -*- coding: utf-8 -*-
"""综合监控: 爬虫+详情 实际产出/内存/进程"""
import os, glob, time, ctypes, subprocess
from datetime import datetime

ROOT = r'.'

def ram():
    class M(ctypes.Structure):
        _fields_ = [('dwLength',ctypes.c_ulong),('dwMemoryLoad',ctypes.c_ulong),
                    ('ullTotalPhys',ctypes.c_ulonglong),('ullAvailPhys',ctypes.c_ulonglong),
                    ('ullTotalPageFile',ctypes.c_ulonglong),('ullAvailPageFile',ctypes.c_ulonglong),
                    ('ullTotalVirtual',ctypes.c_ulonglong),('ullAvailVirtual',ctypes.c_ulonglong),
                    ('ullAvailExtendedVirtual',ctypes.c_ulonglong)]
    m=M(); m.dwLength=ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys/1073741824, m.ullTotalPhys/1073741824

free,total = ram()
print(f"=== {datetime.now():%H:%M:%S} 内存: 空闲 {free:.1f}G / 总 {total:.1f}G ===")

# done_urls 行数 + 最后修改
done = os.path.join(ROOT, '_done_urls.log')
if os.path.isfile(done):
    n = 0
    with open(done, 'r', encoding='utf-8', errors='replace') as f:
        for _ in f: n += 1
    mt = datetime.fromtimestamp(os.path.getmtime(done)).strftime('%H:%M:%S')
    print(f"\n【爬虫】_done_urls.log: {n:,} 行 | 最后写入 {mt}")

# 最近修改的国家CSV (前8)
print("\n【爬虫】最近写入的国家CSV (爬一条存一条证据):")
csvs = glob.glob(os.path.join(ROOT, '*', '*_energy.csv'))
csvs = [(os.path.getmtime(f), f) for f in csvs]
csvs.sort(reverse=True)
for mt, f in csvs[:8]:
    age = time.time() - mt
    with open(f, 'r', encoding='utf-8-sig', errors='replace') as fh:
        rows = sum(1 for _ in fh) - 1
    print(f"  {datetime.fromtimestamp(mt):%H:%M:%S} ({int(age)}秒前) {os.path.basename(os.path.dirname(f)):18s} {rows:>7,}行")

# 爬虫日志最新
print("\n【爬虫】各进程日志:")
for i in range(3):
    log = os.path.join(ROOT, f'_crawler_p{i}.log')
    try:
        with open(log, 'r', encoding='utf-8', errors='replace') as f:
            lines = f.read().splitlines()
        last = lines[-1] if lines else '(空-缓冲中)'
        print(f"  p{i}: {last}")
    except Exception as e:
        print(f"  p{i}: {e}")

# 详情进度
print("\n【详情】各分片最新:")
BASE2 = r'.\whatsapp-chatgpt-master\客户数据'
dlog = os.path.join(BASE2, '_enriched_done.log')
if os.path.isfile(dlog):
    n2 = sum(1 for l in open(dlog,'r',encoding='utf-8',errors='replace') if l.strip())
    print(f"  已完成详情: {n2:,} 条")
for i in range(6):
    log = os.path.join(ROOT, f'_enricher_p{i}.log')
    try:
        with open(log, 'r', encoding='utf-8', errors='replace') as f:
            lines = f.read().splitlines()
        for line in reversed(lines):
            if 'pid' in line:
                print(f"  详情p{i}: {line.strip()}")
                break
    except: pass

# python 进程
print("\n【进程】python:")
out = subprocess.check_output('tasklist /FI "IMAGENAME eq python.exe" /FO CSV /NH', shell=True).decode('gbk',errors='replace')
cnt = 0
for line in out.splitlines():
    if 'python' in line.lower():
        parts = line.split('","')
        if len(parts) >= 5:
            try:
                rss = int(parts[4].strip('"').replace(',','').replace(' K',''))//1024
                print(f"  PID {parts[1].strip(chr(34)):>6} RSS {rss}MB", end='  ')
                cnt += 1
                if cnt % 3 == 0: print()
            except: pass
print(f"\n  共 {cnt} 个python进程")
