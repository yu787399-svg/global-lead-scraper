"""
智能批处理助手
用法:
  python batch_assistant.py next       # 获取下一批7URL + 精确browser prompt
  python batch_assistant.py import <result_file>  # 导入browser结果并mark_done
"""
import sys, os, json
from batch_runner import get_pending_batch, mark_done, parse_browser_output, format_batch_for_browser

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 精确滚动JS
SCROLL_JS = """var f = document.querySelector('[role="feed"]') || document.querySelector('#searchbox'); if (f) { for (var i = 0; i < 30; i++) { f.scrollTop = f.scrollHeight; } return 'OK'; } else { return 'NO_FEED'; }"""

# 精确提取JS
EXTRACT_JS = """var feed = document.querySelector('[role="feed"]'); var out = ''; var seen = new Set(); var count = 0; if (feed) { var items = feed.querySelectorAll('a[href*="/place/"]'); for (var i = 0; i < items.length && count < 200; i++) { var a = items[i]; var name = (a.getAttribute('aria-label') || a.innerText || '').trim(); if (!name) continue; var key = name.substring(0,40).toLowerCase(); if (seen.has(key)) continue; seen.add(key); var card = a.closest('article') || a.parentElement || a; var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim(); var phone = ''; var pm = text.match(/(?:\\+?\\d[\\d\\s\\.\\-\\(\\)]{6,}\\d)/); if (pm) { var pd = pm[0].replace(/[^\\d+]/g,''); if (pd.length>=7 && pd.length<=15) phone = pm[0].trim(); } var cat = '综合'; var lower = text.toLowerCase(); if (lower.indexOf('battery')>=0||lower.indexOf('storage')>=0||lower.indexOf('solar')>=0||lower.indexOf('lithium')>=0||lower.indexOf('energiespeicher')>=0||lower.indexOf('photovoltaik')>=0||lower.indexOf('photovoltaic')>=0||lower.indexOf('inverter')>=0||lower.indexOf('solar panel')>=0) cat='储能/太阳能'; else if (lower.indexOf('wholesale')>=0||lower.indexOf('distributor')>=0||lower.indexOf('importer')>=0||lower.indexOf('supplier')>=0||lower.indexOf('großhandel')>=0||lower.indexOf('grosshandel')>=0||lower.indexOf('handel')>=0||lower.indexOf('mayorista')>=0||lower.indexOf('grossiste')>=0) cat='批发/分销'; else if (lower.indexOf('motorcycle')>=0||lower.indexOf('moto')>=0) cat='电动车/摩托'; else if (lower.indexOf('scooter')>=0) cat='电动滑板车'; else if (lower.indexOf('bike')>=0||lower.indexOf('bicycle')>=0||lower.indexOf('ebike')>=0||lower.indexOf('fahrrad')>=0||lower.indexOf('velo')>=0||lower.indexOf('bicicleta')>=0) cat='电动自行车'; else if (lower.indexOf('vehicle')>=0||lower.indexOf('car')>=0||lower.indexOf('auto')>=0||lower.indexOf('ev ')>=0||lower.indexOf('electric vehicle')>=0) cat='电动车'; var rating=''; var rm=text.match(/(\\d\\.\\d)\\s*\\(?(\\d+)\\)?/); if(rm) rating=rm[1]; var reviews=''; if(rm) reviews=rm[2]; var addr=''; var lines=(card.innerText||'').split('\\n').filter(function(l){return l.trim();}); for(var li=0;li<lines.length;li++){var ll=lines[li].toLowerCase(); if(ll.indexOf('·')>=0||ll.indexOf('straße')>=0||ll.indexOf('strasse')>=0||ll.indexOf('ave')>=0||ll.indexOf('st ')>=0||(/\\d/.test(ll)&&ll.length>8)){if(lines[li].length<120&&lines[li].length>5){addr=lines[li].trim();break;}}} name=name.replace(/\\s*[\\(（].*$/,'').trim().substring(0,150); out+=[name,phone,cat,addr,rating,reviews].join('|')+'\\n'; count++; } } return out;"""


def build_exact_browser_prompt(batch):
    """构建包含精确JS的browser_use prompt"""
    urls_desc = "\n".join([f"URL{i+1}: {t['url']}  ({t['country']}/{t['city']} - {t['query'][:50]})" for i, t in enumerate(batch)])

    prompt = f"""请依次处理以下 {len(batch)} 个 Google Maps URL，每个 URL 完成：导航 → 等待4秒 → 执行滚动JS → 等待3秒 → 执行提取JS → 收集结果。全部处理完后一次性输出。

滚动JS:
{SCROLL_JS}

提取JS:
{EXTRACT_JS}

{len(batch)} 个 URL:
{urls_desc}

输出格式: ===URL1=== ===URL2=== ... 分隔, 每店一行 公司名|电话|类别|地址|评分|评论数
只输出数据, 不要解释。"""
    return prompt


def cmd_next():
    """获取下一批并输出prompt"""
    batch, pending_n, total_n = get_pending_batch(7)
    if not batch:
        print("✅ 所有任务已完成！")
        return
    print(f"总任务: {total_n} | 已完成: {total_n - pending_n} | 待处理: {pending_n}")
    print(f"\n=== 下一批 {len(batch)} 个任务 ===")
    print(format_batch_for_browser(batch))
    print(f"\n=== browser_use prompt (直接复制使用) ===")
    prompt = build_exact_browser_prompt(batch)
    print(prompt)
    # 保存batch信息供import使用
    with open(os.path.join(BASE_DIR, "_current_batch.json"), "w", encoding="utf-8") as f:
        json.dump(batch, f, ensure_ascii=False, indent=2)
    print(f"\n✅ 批次信息已保存到 _current_batch.json")
    print(f"   browser_use返回结果后运行: python batch_assistant.py import _result.txt")


def cmd_import(result_file):
    """导入结果并mark_done"""
    batch_file = os.path.join(BASE_DIR, "_current_batch.json")
    if not os.path.exists(batch_file):
        print("❌ 未找到 _current_batch.json，请先运行 next")
        return
    with open(batch_file, encoding="utf-8") as f:
        batch = json.load(f)
    with open(result_file, encoding="utf-8") as f:
        result_text = f.read()

    result = parse_browser_output(result_text, batch)
    print(f"\n=== 导入结果 ===")
    for r in result["results"]:
        print(f"  {r['country']}/{r['city']} | {r['query'][:40]}... | 新增:{r['added']} 去重:{r['skipped_dup']}")
    print(f"\n本批合计: 新增 {result['total_added']}, 去重 {result['total_dup']}")

    mark_done([t["url"] for t in batch])
    print(f"✅ 已标记 {len(batch)} 个URL完成")

    # 更新progress.json统计
    from batch_runner import load_progress, save_progress
    progress = load_progress()
    print(f"进度: {len(progress['done_tasks'])}/{29048} ({len(progress['done_tasks'])*100//29048}%)")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python batch_assistant.py [next|import <result_file>]")
        sys.exit(1)
    cmd = sys.argv[1]
    if cmd == "next":
        cmd_next()
    elif cmd == "import" and len(sys.argv) > 2:
        cmd_import(sys.argv[2])
    else:
        print("用法: python batch_assistant.py [next|import <result_file>]")
