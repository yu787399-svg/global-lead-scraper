# -*- coding: utf-8 -*-
"""赎回本轮(09:47后)因网络超时被误标 done 的 URL:
基线 = _done_urls.log 前 363,532 行 (爬前可信进度)
重建 _scraped_urls.json = 基线 ∩ 队列; 截断 log 到基线。
"""
import os, json, shutil

BASE = r'.'
LOG = os.path.join(BASE, '_done_urls.log')
DONE = os.path.join(BASE, '_scraped_urls.json')
QUEUE = os.path.join(BASE, '_global_queue.json')
BASELINE = 363532

# 备份
shutil.copy2(LOG, LOG + '.bak_545k')
if os.path.exists(DONE):
    shutil.copy2(DONE, DONE + '.bak_545k')

with open(LOG, 'r', encoding='utf-8', errors='replace') as f:
    keep_lines = []
    for i, line in enumerate(f):
        if i >= BASELINE:
            break
        u = line.strip()
        if u:
            keep_lines.append(u)
keep = set(keep_lines)
print(f'基线 URL(去重): {len(keep):,}')

with open(DONE, 'w', encoding='utf-8') as f:
    json.dump(list(keep), f)
with open(LOG, 'w', encoding='utf-8') as f:
    for u in keep_lines:
        f.write(u + '\n')
print('已重建 _scraped_urls.json 并截断 _done_urls.log')
