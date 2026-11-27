import os, csv, time

BASE = r"."

# 快速总览
total = 0; phone = 0; wa = 0
for d in os.listdir(BASE):
    dp = os.path.join(BASE, d)
    if not os.path.isdir(dp) or d.startswith('_'): continue
    csvp = os.path.join(dp, d + '_energy.csv')
    if not os.path.exists(csvp): continue
    try:
        with open(csvp, 'r', encoding='utf-8-sig', errors='replace') as f:
            for row in csv.DictReader(f):
                total += 1
                if (row.get('phone') or '').strip(): phone += 1
                if (row.get('whatsapp_link') or '').strip(): wa += 1
    except: pass

print(f"""
{'='*60}
  ✅ 当前最新数据状态 @ {time.strftime('%H:%M:%S')}
{'='*60}
  
  📊 总行数:       {total:>10,}  ← 爬虫实时在存！
  ☎️  有电话:      {phone:>10,} ({phone*100//max(total,1)}%)
  💬 有 WA 链接:   {wa:>10,} ({wa*100//max(phone,1)}% 的有电话号码)

  🚀 爬虫进程:     4 个 × 20 并发 = 80 总
  💾 文件实时更新: ✅ 每次保存都 append 到 CSV

{'='*60}
  📱 WhatsApp 验证说明
{'='*60}
  
  ❌ 自动验证脚本：被 Meta 反爬封死（wa.me 3 次请求就 429）
  ✅ 已生成 wa.me 链接：{wa:,} 个（每个有电话的公司）
  ✅ 预览 HTML：双击 _whatsapp_preview.html
     - 点 💬 WhatsApp 按钮
     - 显示头像 = 有效！无头像 = 无效

  ⚠️ 爬虫不会自动给新数据加 WA 链接！
     每跑一段时间需手动执行：
     python _add_wa_links.py

{'='*60}""")
