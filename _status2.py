# -*- coding: utf-8 -*-
"""8进程稳态测速: 60秒采样"""
import os, time, ctypes, subprocess
from datetime import datetime

ROOT = r'.'
BASE2 = r'.\whatsapp-chatgpt-master\客户数据'

def count_done():
    with open(os.path.join(BASE2,'_enriched_done.log'),'r',encoding='utf-8',errors='replace') as f:
        return sum(1 for l in f if l.strip())

def ram():
    class M(ctypes.Structure):
        _fields_ = [('dwLength',ctypes.c_ulong),('dwMemoryLoad',ctypes.c_ulong),
                    ('ullTotalPhys',ctypes.c_ulonglong),('ullAvailPhys',ctypes.c_ulonglong),
                    ('ullTotalPageFile',ctypes.c_ulonglong),('ullAvailPageFile',ctypes.c_ulonglong),
                    ('ullTotalVirtual',ctypes.c_ulonglong),('ullAvailVirtual',ctypes.c_ulonglong),
                    ('ullAvailExtendedVirtual',ctypes.c_ulonglong)]
    m=M(); m.dwLength=ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys/1073741824

print(f"时间 {datetime.now():%H:%M:%S} | 采样60秒测真实完成速度...")
d1 = count_done(); t1 = time.time(); r1 = ram()
time.sleep(60)
d2 = count_done(); t2 = time.time(); r2 = ram()
speed = (d2-d1)/(t2-t1)
remain = 212434 - d2
print(f"done: {d1:,} -> {d2:,} (60秒 +{d2-d1} = {speed:.1f} 条/秒)")
print(f"内存空闲: {r1:.1f}G -> {r2:.1f}G")
print(f"剩余: {remain:,} 条")
if speed > 0:
    print(f"ETA: {remain/speed/3600:.1f} 小时")

# 各分片状态
print(f"\n各分片:")
for i in range(8):
    log = os.path.join(ROOT, f'_enricher_p{i}.log')
    try:
        with open(log,'r',encoding='utf-8',errors='replace') as f:
            lines = f.read().splitlines()
        for line in reversed(lines):
            if 'pid' in line and '/' in line:
                print(f"  {line.strip()[:110]}")
                break
        else:
            print(f"  p{i}: {lines[-1][:100] if lines else '(空)'}")
    except Exception as e:
        print(f"  p{i}: {e}")

# chrome进程数和总内存
out = subprocess.check_output('tasklist /FI "IMAGENAME eq chrome.exe" /FO CSV /NH',shell=True).decode('gbk',errors='replace')
chrome = [l for l in out.splitlines() if 'chrome' in l.lower()]
tot_kb = 0
for l in chrome:
    parts = l.split('","')
    if len(parts) >= 5:
        try: tot_kb += int(parts[4].strip('"').replace(',','').replace(' K',''))
        except: pass
print(f"\nchrome进程: {len(chrome)} 个, 合计 {tot_kb/1048576:.1f} GB")
