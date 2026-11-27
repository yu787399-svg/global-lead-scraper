# -*- coding: utf-8 -*-
"""检查详情抓取进度 + 内存 + python 进程"""
import os, csv, ctypes, ctypes.wintypes as wt

BASE = r".\whatsapp-chatgpt-master\客户数据"
DONE_LOG = os.path.join(BASE, '_enriched_done.log')
MASTER = os.path.join(BASE, '总表_精准客户_去重.csv')

# 1. 总表行数
total = 0
try:
    with open(MASTER, 'r', encoding='utf-8-sig', errors='replace') as f:
        total = sum(1 for _ in csv.reader(f)) - 1
except Exception as e:
    print("读总表失败:", e)

# 2. 已完成数
done = 0
try:
    with open(DONE_LOG, 'r', encoding='utf-8', errors='replace') as f:
        done = sum(1 for _ in f if _.strip())
except Exception:
    pass

print(f"=== 详情抓取进度 (BASE={BASE}) ===")
print(f"总表: {total:,} 条")
print(f"已完成: {done:,} 条 ({done/total*100:.2f}%)" if total else "")
print(f"剩余: {total-done:,} 条" if total else "")

# 3. 各分片日志最新行 (日志在项目根目录)
print(f"\n=== 各分片进度 ===")
LOG_DIR = r"."
for i in range(6):
    p = os.path.join(LOG_DIR, f'_enricher_p{i}.log')
    if os.path.isfile(p):
        try:
            with open(p, 'rb') as f:
                f.seek(0, 2); sz = f.tell()
                f.seek(max(0, sz-600))
                tail = f.read().decode('utf-8', errors='replace').splitlines()
            last = tail[-1] if tail else '(空)'
            print(f"  pid{i}: {last}")
        except Exception as e:
            print(f"  pid{i}: 读日志失败 {e}")

# 4. 内存 + python 进程
print(f"\n=== 系统状态 ===")
class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]
m = MEMORYSTATUSEX(); m.dwLength = ctypes.sizeof(m)
ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
print(f"内存空闲: {m.ullAvailPhys/1073741824:.2f} GB / 总: {m.ullTotalPhys/1073741824:.2f} GB")

print(f"\n=== python 进程 (从 wmic 查不到详细 cmdline, 这里仅列 PID + RSS) ===")
# 用 tasklist 找 python.exe
import subprocess
try:
    out = subprocess.check_output('tasklist /FI "IMAGENAME eq python.exe" /FO CSV /NH', shell=True).decode('gbk', errors='replace')
    for line in out.splitlines():
        if 'python' in line.lower():
            parts = line.split('","')
            if len(parts) >= 5:
                pid = parts[1].strip('"')
                rss_kb = parts[4].strip('"').replace(',', '').replace(' K', '')
                try:
                    rss_mb = int(rss_kb) / 1024
                    print(f"  PID {pid} RSS={rss_mb:.0f}MB")
                except:
                    print(f"  {line}")
except Exception as e:
    print(f"  查 python 进程失败: {e}")

# 5. 速度估算
print(f"\n=== 速度估算 ===")
if total > done:
    remain = total - done
    # 当前 3 进程合计速度 (从日志算 0.7+0.5+0.7=1.9)
    cur_speed = 1.9
    sec = remain / cur_speed
    h = sec / 3600
    print(f"  按当前 {cur_speed} 条/秒: 剩 {remain:,} 条 = {h:.1f} 小时")
    # 加速后: 6 进程 x 16 并发
    new_speed = cur_speed * (6*16) / (3*14)
    sec2 = remain / new_speed
    print(f"  加速 6进程x16并发 ({new_speed:.1f} 条/秒): 剩 {remain:,} 条 = {sec2/3600:.1f} 小时")
