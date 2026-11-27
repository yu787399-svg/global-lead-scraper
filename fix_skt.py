"""清理 fuzzy 错配 + 手动修正确的"""
import os, csv, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import OUTPUT_DIR

def is_valid_phone(p):
    p = (p or '').strip()
    if not p: return False
    digits = re.findall(r'\d', p)
    return 5 <= len(digits) <= 15

def fix_file(country, bad_clean, manual_set):
    """
    bad_clean: [(substr_in_company, None_or_bad_phone_to_clear)]
    manual_set: [(substr_in_company, correct_phone)]
    """
    csv_path = os.path.join(OUTPUT_DIR, country, f"{country}_ebike_energy.csv")
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    
    changed = 0
    for r in rows:
        name = r.get("company", "")
        old = (r.get("phone") or "").strip()
        
        # 1. 清理 fuzzy 错配
        for substr, target in bad_clean:
            if substr.lower() in name.lower():
                if target is None:
                    if old:
                        print(f"  🧹 [{country}] CLEAR [{name[:50]}] was={old}")
                        r["phone"] = ""
                        changed += 1
                elif old == target:
                    print(f"  🧹 [{country}] CLEAR bad [{name[:50]}] phone={old}")
                    r["phone"] = ""
                    changed += 1
        
        # 2. 手动设置正确值
        for substr, new_phone in manual_set:
            if substr.lower() in name.lower():
                old2 = (r.get("phone") or "").strip()
                if old2 != new_phone and is_valid_phone(new_phone):
                    print(f"  🔧 [{country}] FIX [{name[:50]}] {old2} → {new_phone}")
                    r["phone"] = new_phone
                    changed += 1
    
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    
    t = len(rows); p = sum(1 for r in rows if r.get("phone","").strip())
    print(f"  → {t} | {p} ({p/t*100:.1f}%), changed={changed}\n")
    return changed

total = 0

# Spain fuzzy 错配修正
# Zoomo Madrid ← 错配了 LaBosch 的 +34 913 50 77 86 → 清空（Madrid batch 无 Zoomo 电话）
# Santamaría Motor ← 错配了 Motor Madrid → 应该是 Santamaría 的 +34 915 93 81 25
# Eletamendi Barcelona ← 错配了 Barcelona Motos → 应该是 Eletamendi 的 +34 639 45 30 35
# Motos Trafach ← 错配了 BC Motos → 清空
# BC Motos - YAMAHA ← 错配了 Honda Control 94 → 应该是 BC Motos 的 +34 934 58 21 08
# Motor Center ← 错配了 BC Motos → 应该是 Motor Center 的 +34 933 25 20 05

spain_bad = [
    ("Zoomo Madrid", None),          # 错配了 LaBosch
    ("Santamaría Motor", None),      # 错配了 Motor Madrid
    ("Eletamendi", None),            # 错配了 Barcelona Motos
    ("Motos Trafach", None),         # 错配了 BC Motos
    ("BC Motos", None),              # 错配了 Honda Control 94
    ("Motor Center", None),          # 错配了 BC Motos
]
spain_manual = [
    ("Santamaría Motor", "+34 915 93 81 25"),
    ("Eletamendi", "+34 639 45 30 35"),
    ("BC Motos", "+34 934 58 21 08"),
    ("Motor Center", "+34 933 25 20 05"),
    # 剩余空电话尝试补
    ("Buzzmotos Madrid", "+34 912 32 07 99"),   # batch: "Buzzmotos I Motos Eléctricas..."
    ("Terrabike Barcelona", "+34 937 83 80 07"), # batch: "Terrabike Tienda de bicicletas..."
]
total += fix_file("Spain", spain_bad, spain_manual)

# Korea — batch 里没抓到 Honda/Ducati/YAMAHA Seoul
# 需要用 dealer URL 再跑一次
korea_bad = []
korea_manual = []  # 暂时没有数据
total += fix_file("South_Korea", korea_bad, korea_manual)

# Thailand — Zendrian(x2) batch 里 phone 是空的（feed 里确实没电话）
# Probike / Ebike Thailand — batch 没抓到
thailand_bad = []
thailand_manual = []
total += fix_file("Thailand", thailand_bad, thailand_manual)

print(f"本次 fix 总数: {total}")

# 最终统计
print("\n=== 最终 ===")
total_all = total_phone = 0
for c in ["Russia","Ukraine","Germany","France","Poland","Italy","Spain","Thailand","Vietnam","Indonesia","Brazil","Mexico","United_Arab_Emirates","United_States","United_Kingdom","India","Japan","South_Korea","Canada","Australia","South_Africa","Egypt"]:
    csv_path = os.path.join(OUTPUT_DIR, c, f"{c}_ebike_energy.csv")
    if not os.path.exists(csv_path):
        continue
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    t = len(rows); p = sum(1 for r in rows if r.get("phone","").strip())
    total_all += t; total_phone += p
    pct = f"{p/t*100:.1f}%"
    flag = "✅" if p/t >= 0.9 else ("⚠️" if p/t >= 0.7 else "❌")
    print(f"  {flag} {c:20s}: {t:4d} | {p:4d} ({pct})")
print(f"\n★ 全球: {total_all} shops | {total_phone} phones ({total_phone/total_all*100:.1f}%) ★")
