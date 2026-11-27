"""
批量爬取编排器
- 生成全球任务 (country, city, query, url)
- 进度追踪 (progress.json), 支持断点续跑
- 导入 browser_use 返回的 pipe 文本到国家 CSV (去重 + 过滤中国品牌)
"""
import os, csv, json, re
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROGRESS_FILE = os.path.join(BASE_DIR, "progress.json")

# 复用 country_collector 的字段和过滤逻辑
from country_collector import (
    CSV_FIELDS, CHINA_BRANDS, get_csv_path, load_existing_keys,
    extract_phone
)


def load_progress():
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {"done_tasks": [], "country_counts": {}, "last_country": None}


def save_progress(progress):
    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)


def import_pipe_results(pipe_text: str, country: str, city: str, source: str = "google_maps") -> dict:
    """
    解析 browser_use 返回的 pipe 文本并入库
    每行格式: name|phone|category|address|rating|reviews
    返回 {added, skipped_dup, skipped_brand}
    """
    from country_collector import append_records
    records = []
    for line in pipe_text.strip().split("\n"):
        line = line.strip()
        if not line:
            continue
        parts = line.split("|")
        # 至少要有 name
        if len(parts) < 2:
            # 可能是格式问题, 至少取 name
            name = parts[0].strip() if parts else ""
            if name:
                records.append({"company": name, "city": city, "source": source})
            continue
        name = parts[0].strip()
        phone = parts[1].strip() if len(parts) > 1 else ""
        category = parts[2].strip() if len(parts) > 2 else ""
        address = parts[3].strip() if len(parts) > 3 else ""
        rating = parts[4].strip() if len(parts) > 4 else ""
        reviews = parts[5].strip() if len(parts) > 5 else ""
        if not name:
            continue
        # 清理 emoji
        name = re.sub(r'[\U00010000-\U0010ffff]', '', name).strip()
        records.append({
            "company": name,
            "phone": phone,
            "category": category,
            "address": address,
            "rating": rating,
            "reviews": reviews,
            "city": city,
            "source": source,
        })
    result = append_records(country, records)
    # 更新进度统计
    progress = load_progress()
    progress["country_counts"][country] = progress["country_counts"].get(country, 0) + result["added"]
    progress["last_country"] = country
    save_progress(progress)
    return result


def get_pending_batch(batch_size: int = 9):
    """获取下一批待爬任务"""
    from keyword_builder import build_all_tasks
    progress = load_progress()
    done = set(progress["done_tasks"])
    all_tasks = build_all_tasks()
    pending = [t for t in all_tasks if t["url"] not in done]
    return pending[:batch_size], len(pending), len(all_tasks)


def mark_done(urls):
    """标记任务完成"""
    progress = load_progress()
    for u in urls:
        if u not in progress["done_tasks"]:
            progress["done_tasks"].append(u)
    save_progress(progress)


def format_batch_for_browser(batch):
    """格式化批次供 browser_use 使用"""
    lines = []
    for i, t in enumerate(batch):
        lines.append(f"[{i+1}] {t['country']}/{t['city']} | {t['query']}")
        lines.append(f"    URL: {t['url']}")
    return "\n".join(lines)


def build_browser_query(batch):
    """构建 browser_use 的查询指令"""
    tasks_desc = format_batch_for_browser(batch)
    return f"""请依次访问以下 {len(batch)} 个 Google Maps 搜索 URL，对每个页面执行深度滚动并提取所有店铺信息。

任务列表:
{tasks_desc}

对每个 URL 的操作步骤:
1. 导航到该 URL
2. 等待 3 秒让页面加载
3. 在控制台执行深度滚动: 找到 [role="feed"] 容器, 连续 30 次设置 scrollTop=scrollHeight
4. 等待 3 秒让懒加载完成
5. 提取所有可见的店铺卡片 (a[href*="/place/"], 最多 200 条)
6. 对每个卡片提取: 公司名、电话、类别(根据文本判断: 储能/太阳能、批发/分销、电动自行车、电动滑板车、电动车/摩托、电动车、综合)、地址、评分、评论数
7. 每个店铺输出一行, 用 | 分隔: 公司名|电话|类别|地址|评分|评论数
8. 清理公司名中的括号补充和 emoji
9. 不要遗漏任何可见卡片, 尽量多提取

最终请把所有 URL 提取的结果合并输出, 用 "===URL序号===" 分隔不同 URL 的结果。
确保每个店铺一行, 格式严格为: 公司名|电话|类别|地址|评分|评论数
"""


def parse_browser_output(output_text: str, batch: list):
    """
    解析 browser_use 的输出, 按 ===URL序号=== 分段入库
    返回汇总结果
    """
    results = []
    # 按分隔符分段
    segments = re.split(r'={2,}\s*URL\s*(\d+)\s*={2,}', output_text, flags=re.IGNORECASE)
    # segments: [前导, '1', 内容1, '2', 内容2, ...]
    seg_map = {}
    i = 1
    while i < len(segments):
        idx = segments[i]
        content = segments[i+1] if i+1 < len(segments) else ""
        seg_map[int(idx)] = content
        i += 2

    total_added = total_dup = total_brand = 0
    for j, task in enumerate(batch):
        idx = j + 1
        content = seg_map.get(idx, "")
        # 如果没有分段, 尝试全部内容归到第一个
        if not content and j == 0 and len(seg_map) == 0:
            content = output_text
        r = import_pipe_results(content, task["country"], task["city"])
        total_added += r["added"]
        total_dup += r["skipped_dup"]
        total_brand += r["skipped_brand"]
        results.append({**task, **r})

    return {
        "results": results,
        "total_added": total_added,
        "total_dup": total_dup,
        "total_brand": total_brand,
    }


if __name__ == "__main__":
    pending, pending_n, total_n = get_pending_batch(9)
    print(f"总任务: {total_n} | 已完成: {total_n - pending_n} | 待处理: {pending_n}")
    print(f"\n下一批 {len(pending)} 个任务:")
    print(format_batch_for_browser(pending))
    print(f"\n进度文件: {PROGRESS_FILE}")
