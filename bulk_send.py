# -*- coding: utf-8 -*-
"""
YAZIN 电动车开发信 - 批量发送脚本 (Python + Gmail SMTP)
========================================================
⚠️  前置条件（必须先做！）：
    1. 注册 Gmail Workspace 企业邮箱 ($5/月) 或至少是个人 Gmail 开启 "应用专用密码"
       → https://myaccount.google.com/apppasswords 生成 App Password
    2. 新邮箱先 warm-up 7天！每天发 5-10 封正常邮件给朋友/同事
       绝对不能刚注册就批量发，会被标记为垃圾发送者
    3. 不要用 QQ 邮箱！QQ SMTP 发海外邮件 100% 进垃圾箱

⚠️  发送节奏（反垃圾关键）：
    - 黄金 8 封：逐封手工，每封间隔 30 秒 → 模板已高度定制
    - 中型 8 封：半批量，每封间隔 60 秒（脚本自动）
    - 小档口 98 封：分 7 天发，每天最多 15 封，分上午 8 封 + 下午 7 封

运行方法：
    1. 填 SMTP_EMAIL 和 SMTP_PASSWORD（Gmail App Password）
    2. python bulk_send.py          → 模拟运行（不真发，只预览）
    3. python bulk_send.py --send   → 真实发送
"""

import smtplib, csv, time, random, argparse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr, formatdate
from email import encoders

# ==============================================
# 🔴 必须修改：你的 Gmail 邮箱 + App Password
# ==============================================
SMTP_EMAIL    = "你的Gmail地址@gmail.com"   # 例如: sales.yazin@gmail.com
SMTP_PASSWORD = "aaaa bbbb cccc dddd"       # Gmail App Password (16位，不用空格)
SMTP_SERVER   = "smtp.gmail.com"
SMTP_PORT     = 587
FROM_NAME     = "YAZIN Technology Team"     # 对方收到显示的发件人

# ==============================================
# 发件节奏配置（按黄金→中型→小档口分层）
# ==============================================
SEND_PLAN = {
    "high":   {"batch": 1,  "interval": 30},   # 黄金：逐封，间隔30秒
    "medium": {"batch": 4,  "interval": 60},   # 中型：4封一批，间隔60秒
    "low":    {"batch": 15, "interval": 90},   # 小档口：15封/天，间隔90秒
}

# 每天最大发送量（防 Gmail 限流）
DAILY_LIMIT = 30  # 冷开发信别超过30封/天


def load_records(csv_path):
    """加载已生成的 bulk_send_ready.csv"""
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def build_email(recipient, template_version="standard"):
    """
    根据收件人置信度选择模板 + 个性化变量替换
    template_version: "high" (黄金定制) / "medium" (中型标准) / "low" (小档口短)
    """
    company  = recipient['company']
    fname    = recipient['first_name'] or recipient['full_name'] or "there"
    city     = recipient['city'] or ""
    country  = recipient['country'] or ""
    email    = recipient['email']
    
    # ========= 黄金级模板（按不同公司定制）=========
    if template_version == "high":
        subject_map = {
            "aventon":   "Aventon vertical integration — YAZIN self-owned battery = 8% cost cut",
            "rad power": "Rad Power 2026 sourcing — Foshan factory, self-owned battery line, OEM ready",
            "ride1up":   "Ride1Up US e-bike leader — YAZIN Foshan factory direct, 10% lower FOB",
            "lectric":   "Lectric Phoenix HQ — YAZIN 500 MOQ, fast lead time, custom colors",
            "super73":   "Super73 retro e-bike — YAZIN OEM/ODM frames, Foshan factory direct",
            "yandex":    "Предложение — электросамокаты и велосипеды YAZIN | Yandex Micromobility",
            "urentbike": "Предложение — электровелосипеды YAZIN, Фошань, MOQ от 50 ед",
            "minako":    "Электровелосипеды из Фошани — YAZIN, цены FOB от $385",
        }
        
        # 匹配公司名（模糊匹配）
        subject = None
        for key, s in subject_map.items():
            if key in company.lower():
                subject = s
                break
        if not subject:
            subject = f"{company} — YAZIN Foshan e-bike factory direct supply"
        
        body = f"""Hi {fname},

I’m reaching out from YAZIN Technology — e-bike factory + lithium battery manufacturer based in Foshan, Guangdong.

We noticed {company} has been importing e-bikes from China, and unlike most factories that just assemble frames, we build our own LiFePO4 battery packs in-house. This cuts out the middleman and typically saves importers 8-10% on their total cost.

Quick facts about us:
- 📍 Foshan factory (established 2021, 20-99 staff)
- 🔋 Self-owned LiFePO4 battery production
- ✅ CE, RoHS, MSDS, EAC certification (EU + Russia ready)
- 🔧 OEM/ODM customization: frame geometry, colors, logo
- 🚢 MOQ from 50 units, 10-14 day lead time
- 🌐 Website: https://yazintech.com

FOB pricing examples (Guangzhou port, closest to Foshan):
- 250W hub-drive city bike: $385
- 350W mid-drive: $510
- 350W cargo bike: $545

Want to check our product catalog online? Visit yazintech.com — or I can send a PDF catalog + detailed price sheet to your inbox.

Have 15 minutes this week? We can jump on a quick call to chat custom design options or sample order.

Cheers,
YAZIN Technology Team
Foshan, China
WhatsApp: +86 13564875823
WeChat: 787399052
Website: https://yazintech.com

---
Unsubscribe: reply "STOP" and we'll never email you again."""
    
    # ========= 中等级模板 =========
    elif template_version == "medium":
        subject = f"{company} — YAZIN Foshan e-bike factory, OEM/ODM ready"
        body = f"""Hi {fname},

I’m from YAZIN Technology in Foshan — we manufacture e-bikes + lithium batteries in-house and supply to importers worldwide.

Your company came up in our research on electric bike distributors in {country}, and we thought you might appreciate knowing there’s a factory direct option that saves 8-10% vs. trading middlemen.

Key benefits:
- Self-owned battery production (no markup)
- MOQ from 50 units, 10-day lead time
- CE/RoHS certified, OEM/ODM available
- FOB Guangzhou from $385 (250W hub-drive)

Catalog: https://yazintech.com
WhatsApp: +86 13564875823

Want a price sheet? Just reply and I’ll send it over.

Cheers,
YAZIN Team | Foshan, China
---
Unsubscribe: reply "STOP" to opt out."""
    
    # ========= 小档口短模板 =========
    else:
        subject = f"Cheaper e-bikes for {company} — $385 FOB, 50 MOQ"
        body = f"""Hi {fname},

Saw {company} in {city}. We’re YAZIN (Foshan) — make e-bikes + batteries in-house, 10-15% cheaper than most distributors.

MOQ 50 units, 10-day lead time. FOB Guangzhou from $385.

Text WhatsApp +86 13564875823 or WeChat 787399052 for price list.
https://yazintech.com

Cheers,
YAZIN Team
---
Reply "STOP" to unsubscribe."""
    
    return subject, body


def send_email(smtp, to_email, subject, body):
    """发送单封邮件"""
    msg = MIMEMultipart()
    msg['From']    = formataddr((FROM_NAME, SMTP_EMAIL))
    msg['To']      = to_email
    msg['Subject'] = subject
    msg['Date']    = formatdate(localtime=True)
    
    msg.attach(MIMEText(body, 'plain', 'utf-8'))
    
    smtp.sendmail(SMTP_EMAIL, to_email, msg.as_string())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--send', action='store_true', help='真实发送（默认模拟）')
    parser.add_argument('--max', type=int, default=30, help='本次最多发送数量')
    parser.add_argument('--only-gold', action='store_true', help='只发黄金级')
    parser.add_argument('--only-medium', action='store_true', help='只发中等级')
    args = parser.parse_args()
    
    records = load_records(r'.\bulk_send_ready.csv')
    print(f"📋 加载 {len(records)} 条收件人\n")
    
    # 分层
    tiers = {'high': [], 'medium': [], 'low': []}
    for r in records:
        c = r.get('confidence', 'low')
        if c in tiers:
            tiers[c].append(r)
    
    if args.only_gold:
        send_list = tiers['high']
    elif args.only_medium:
        send_list = tiers['high'] + tiers['medium']
    else:
        send_list = tiers['high'] + tiers['medium'] + tiers['low']
    
    send_list = send_list[:args.max]
    
    mode = "真实发送" if args.send else "🔍 模拟模式（不真发）"
    print(f"📤 模式: {mode}")
    print(f"🎯 本次发送: {len(send_list)} 封")
    print(f"   黄金: {len(tiers['high'])} | 中型: {len(tiers['medium'])} | 小档口: {len(tiers['low'])}")
    
    if args.send and SMTP_EMAIL == "你的Gmail地址@gmail.com":
        print("\n❌ 请先在脚本顶部填入 SMTP_EMAIL 和 SMTP_PASSWORD！")
        return
    
    # 预览前3封
    print("\n" + "=" * 70)
    print("📨 前3封邮件预览")
    print("=" * 70)
    for i, r in enumerate(send_list[:3]):
        tier = r.get('confidence', 'low')
        subject, body = build_email(r, template_version=tier)
        print(f"\n  #{i+1} [{tier.upper()}] → {r['email']}")
        print(f"     To: {r['full_name']} @ {r['company']}")
        print(f"     Subject: {subject[:80]}")
        print(f"     Body前100字: {body[:100]}...")
    
    if not args.send:
        print("\n✅ 模拟完成。确认无误后加 --send 参数真实发送。")
        print("   建议先 --only-gold 黄金8封 → 确认送达 → 再发中型 → 最后小档口")
        return
    
    # 真实发送
    print(f"\n🚀 开始发送...")
    smtp = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
    smtp.starttls()
    smtp.login(SMTP_EMAIL, SMTP_PASSWORD)
    
    sent, failed = 0, 0
    for i, r in enumerate(send_list):
        tier = r.get('confidence', 'low')
        plan = SEND_PLAN[tier]
        interval = plan['interval'] + random.randint(5, 20)  # 随机抖动防检测
        
        subject, body = build_email(r, template_version=tier)
        try:
            send_email(smtp, r['email'], subject, body)
            sent += 1
            print(f"  ✅ #{sent} [{tier.upper()}] {r['email']} → {r['company'][:25]}")
        except Exception as e:
            failed += 1
            print(f"  ❌ FAILED {r['email']}: {e}")
        
        if i < len(send_list) - 1:
            time.sleep(interval)
    
    smtp.quit()
    print(f"\n🎉 完成! 成功 {sent} | 失败 {failed}")


if __name__ == "__main__":
    main()
