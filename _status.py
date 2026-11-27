# -*- coding: utf-8 -*-
"""检查6个详情进程真实状态: 日志进度/done增长/内存/进程存活"""
import os, time, ctypes, subprocess
from datetime import datetime

ROOT = r'.'
BASE2 = r'.\whatsapp-chatgpt-master\客户数据'

# 内存
class M(ctypes.Structure):
    _fields_ = [('dwLength',ctypes.c_ulong),('dwMemoryLoad',ctypes.c_ulong),
                ('ullTotalPhys',ctypes.c_ulonglong),('ullAvailPhys',ctypes.c_ulonglong),
                ('ullTotalPageFile',ctypes.c_ulonglong),('ullAvailPageFile',ctypes.c_ulonglong),
                ('ullTotalVirtual',ctypes.c_ulonglong),('ullAvailVirtual',ctypes.c_ulonglong),
                ('ullAvailExtendedVirtual',ctypes.c_ulonglong)]
m=M(); m.dwLength=ctypes.sizeof(m)
ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
print(f"内存: 空闲 {m.ullAvailPhys/1073741824:.1f}G / 总 {m.ullTotalPhys/1073741824:.1f}G")
print(f"时间: {datetime.now():%H:%M:%S}")

# done总数 (采样2次看增长)
def count_done():
    p = os.path.join(BASE2, '_enriched_done.log')
    n = 0
    with open(p,'r',encoding='utf-8',errors='replace') as f:
        for l in f:
            if l.strip(): n += 1
    return n

d1 = count_done()
t1 = time.time()

print(f"\n各分片日志最新行:")
for i in range(6):
    log = os.path.join(ROOT, f'_enricher_p{i}.log')
    errlog = os.path.join(ROOT, f'_enricher_p{i}_err.log')
    try:
        with open(log,'r',encoding='utf-8',errors='replace') as f:
            lines = f.read().splitlines()
        # 找最后一行进度行
        prog = ''
        for line in reversed(lines):
            if 'pid' in line and ('/' in line):
                prog = line.strip()
                break
        mt = datetime.fromtimestamp(os.path.getmtime(log)).strftime('%H:%M:%S')
        print(f"  p{i} [日志{mt}]: {prog}")
    except Exception as e:
        print(f"  p{i}: {e}")
    # 错误日志
    try:
        sz = os.path.getsize(errlog)
        if sz > 0:
            with open(errlog,'r',encoding='utf-8',errors='replace') as f:
                el = f.read().splitlines()
            print(f"      错误({sz}B): {el[-1][:100]}")
    except: pass

# 进程
print(f"\npython进程:")
out = subprocess.check_output('tasklist /FI "IMAGENAME eq python.exe" /FO CSV /NH',shell=True).decode('gbk',errors='replace')
for line in out.splitlines():
    if 'python' in line.lower():
        parts = line.split('","')
        if len(parts)>=5:
            pid = parts[1].strip('"')
            rss = int(parts[4].strip('"').replace(',','').replace(' K',''))//1024
            print(f"  PID {pid:>6} RSS {rss}MB")

# 等20秒看done增长
print(f"\n采样20秒测真实速度...")
time.sleep(20)
d2 = count_done()
t2 = time.time()
speed = (d2-d1)/(t2-t1)
print(f"done: {d1:,} -> {d2:,} (20秒增 {d2-d1} 条 = {speed:.1f} 条/秒)")
remain = 212434 - d2
print(f"剩余: {remain:,} 条")
print(f"按当前速度 ETA: {remain/speed/3600:.1f} 小时" if speed > 0 else "速度为0,可能卡住!")
