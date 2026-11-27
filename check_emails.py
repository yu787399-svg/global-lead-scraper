# -*- coding: utf-8 -*-
"""快速检查有多少有效邮箱可发"""
import json, csv

with open(r'.\global_ev_decision_makers.json','r',encoding='utf-8') as f:
    dms = json.load(f)['decision_makers']

# 也看看 global_ev_importers 里的邮箱
with open(r'.\global_ev_importers.json','r',encoding='utf-8') as f:
    importers = json.load(f)['companies']

print("=" * 75)
print("① 决策人数据里的有效邮箱 (decision_makers.json)")
print("=" * 75)
valid_dm = []
for d in dms:
    if d['email'] and '@' in d['email'] and '.' in d['email']:
        valid_dm.append(d)
        tag = "★GOLD" if d['confidence_level']=='high' else "MED" if d['confidence_level']=='medium' else "LOW "
        print(f"  {tag}  {d['company_name'][:35]:35s} | {d['decision_maker_name'][:22]:22s} | {d['email']}")
print(f"\n  决策人有效邮箱: {len(valid_dm)}/{len(dms)}")

print("\n" + "=" * 75)
print("② 进口商数据里的额外邮箱 (global_ev_importers.json)")
print("=" * 75)
valid_imp = []
for c in importers:
    if c.get('email') and '@' in c['email']:
        # 跳过已经在 decision makers 里出现的邮箱
        already = any(d['email']==c['email'] for d in valid_dm)
        if not already:
            valid_imp.append(c)
            print(f"  {c['company_name'][:35]:35s} | {c.get('city','')[:15]:15s} | {c['email']}")
print(f"\n  进口商额外有效邮箱: {len(valid_imp)}")

# 合并去重
all_records = []
seen_emails = set()
for d in valid_dm:
    if d['email'] not in seen_emails:
        seen_emails.add(d['email'])
        all_records.append({
            'first_name': d['decision_maker_name'].split()[0] if d['decision_maker_name'] else '',
            'full_name': d['decision_maker_name'],
            'company': d['company_name'],
            'title': d['title'],
            'email': d['email'],
            'phone': d['phone'],
            'country': d['country'],
            'city': d['city'],
            'confidence': d['confidence_level'],
            'source': 'decision_makers',
        })
for c in valid_imp:
    if c['email'] not in seen_emails:
        seen_emails.add(c['email'])
        all_records.append({
            'first_name': c.get('owner_name','').split()[0] if c.get('owner_name') else '',
            'full_name': c.get('owner_name','Owner/Founder'),
            'company': c['company_name'],
            'title': 'Founder/Shop Manager',
            'email': c['email'],
            'phone': c.get('phone',''),
            'country': c.get('country',''),
            'city': c.get('city',''),
            'confidence': 'low',
            'source': 'importers',
        })

# 按黄金→中型→小档口排序
priority = {'high':0, 'medium':1, 'low':2}
all_records.sort(key=lambda x: priority.get(x['confidence'], 9))

print("\n" + "=" * 75)
print(f"③ 合并去重后: 共 {len(all_records)} 个可发邮箱")
print("=" * 75)

# 分层统计
gold = [r for r in all_records if r['confidence']=='high']
med  = [r for r in all_records if r['confidence']=='medium']
low  = [r for r in all_records if r['confidence']=='low']
print(f"  ★ 黄金级 (手工逐封发):  {len(gold)} 封 — 价值最高，每封用已写好的个性化模板")
print(f"  🟡 中等级 (半批量发):    {len(med)} 封 — 用GMass批量但插入变量")
print(f"  🟢 小档口 (批量发):      {len(low)} 封 — 超短模板，每天最多15封")

# 导出 GMass-ready CSV
out_path = r'.\bulk_send_ready.csv'
fields = ['first_name','full_name','company','title','email','phone','country','city','confidence']
with open(out_path, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
    w.writeheader()
    w.writerows(all_records)

print(f"\n✅ GMass-ready CSV 已导出: {out_path}")
print(f"   → 直接上传 Google Sheets → 用 GMass Mail Merge 批量发送")
print(f"\n📋 使用方法:")
print(f"   1. 注册 Gmail Workspace ($5/月)，不要用QQ邮箱！")
print(f"   2. Gmail 里安装 Chrome 插件 GMass")
print(f"   3. 把 bulk_send_ready.csv 内容粘贴到 Google Sheets")
print(f"   4. GMass 连接 Sheets → 写模板用 {{first_name}} {{company}} {{city}} 变量")
print(f"   5. 分3批发送：黄金9封手工 → 中型批量 → 小档口每天15封")
