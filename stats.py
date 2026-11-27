"""全局数据统计脚本 —— 随时查看爬取进度和各国数据量"""
import os, csv, json
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))

def get_all_stats():
    grand = 0
    results = []
    for d in sorted(os.listdir(BASE)):
        dp = os.path.join(BASE, d)
        if not os.path.isdir(dp):
            continue
        total = with_phone = 0
        for f in os.listdir(dp):
            if not f.endswith('.csv'):
                continue
            fp = os.path.join(dp, f)
            try:
                with open(fp, encoding='utf-8-sig') as fh:
                    reader = csv.DictReader(fh)
                    for row in reader:
                        total += 1
                        if (row.get('phone') or '').strip():
                            with_phone += 1
            except Exception:
                pass
        if total > 0:
            results.append((d, total, with_phone))
            grand += total
    return results, grand

if __name__ == "__main__":
    # 进度文件
    progress_file = os.path.join(BASE, "progress.json")
    if os.path.exists(progress_file):
        with open(progress_file, encoding='utf-8') as f:
            p = json.load(f)
        done = len(p.get("done_tasks", []))
        total_tasks = 11616
        print(f"爬取任务进度: {done}/{total_tasks} ({done*100//total_tasks}%)")
        print(f"已完成国家: {len(p.get('country_counts', {}))}")
        print()

    results, grand = get_all_stats()
    print("="*70)
    print(f"  全球数据统计 — 共 {len(results)} 个国家/地区文件夹")
    print("="*70)
    print(f"{'国家':<30s} {'总数':>6s} {'有电话':>7s} {'电话率':>7s}")
    print("-"*70)
    for d, total, phone in results:
        rate = phone*100//max(total,1)
        print(f"{d:<30s} {total:>6d} {phone:>7d} {rate:>6d}%")
    print("-"*70)
    print(f"{'总计':<30s} {grand:>6d}")

    # 目标达成
    target = 300
    reached = sum(1 for _, t, _ in results if t >= target)
    print(f"\n★ 达到 {target}+ 条目标的国家: {reached}/{len(results)}")
    below = [(d,t) for d,t,_ in results if t < target]
    if below:
        print(f"  待补充: {', '.join(f'{d}({t})' for d,t in below[:20])}")
