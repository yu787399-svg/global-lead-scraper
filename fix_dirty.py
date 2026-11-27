"""
修正 fuzzy 匹配引入的脏数据：
1. 公司名含 "|" 导致 parse_pipe 错切
2. 错误子串匹配
"""
import os, csv, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import OUTPUT_DIR

def is_valid_phone(p):
    """判断字符串是否像电话（而不是公司名或描述）"""
    p = p.strip()
    if not p:
        return False
    # 必须包含至少 5 位数字
    digits = re.findall(r'\d', p)
    return len(digits) >= 5 and len(digits) <= 15

def fix_country(country, fixes):
    """
    fixes: list of (company_name_substr, new_phone_or_None)
    如果 new_phone_or_None 是 None，则清空 phone
    """
    csv_path = os.path.join(OUTPUT_DIR, country, f"{country}_ebike_energy.csv")
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        rows = list(reader)
    
    fixes_applied = 0
    for r in rows:
        name = r.get("company", "")
        old_phone = r.get("phone", "")
        
        # 检查 phone 是否脏
        if old_phone and not is_valid_phone(old_phone):
            print(f"  🧹 DIRTY: [{name[:50]:50s}] phone={old_phone}")
            r["phone"] = ""
            fixes_applied += 1
            continue
        
        # 应用手动修复
        for substr, new_phone in fixes:
            if substr.lower() in name.lower():
                if new_phone is None:
                    if old_phone:
                        print(f"  🧹 CLEAR: [{name[:50]:50s}] was={old_phone} → cleared")
                        r["phone"] = ""
                        fixes_applied += 1
                else:
                    if old_phone != new_phone:
                        print(f"  🔧 FIX: [{name[:50]:50s}] was={old_phone} → {new_phone}")
                        r["phone"] = new_phone
                        fixes_applied += 1
    
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    
    # 重新统计
    total = len(rows)
    with_phone = sum(1 for r in rows if r.get("phone","").strip())
    print(f"  → {country}: {total} | {with_phone} ({with_phone/total*100:.1f}%), fixes_applied={fixes_applied}\n")
    return fixes_applied

print("=== 修正 fuzzy 匹配引入的脏数据 ===\n")

total = 0

# Japan: 检查有没有脏
total += fix_country("Japan", [
    # "moto velo Tokyo" fuzzy 匹配了 motovelo，但电话是 +81 3-6277-5698 — 应该正确，let's check
])

# Australia
total += fix_country("Australia", [
    # Bikebiz 错配了 Procycles 的电话 → 清空
    ("Bikebiz", None),
])

# UAE
total += fix_country("United_Arab_Emirates", [
    # Dubai Auto Gallery 错配了 Suzuki 的电话 → 清空
    ("Dubai Auto Gallery", None),
    # 确认 Ducati Dubai 和 Sharmax 的 phone 是脏的（parse_pipe 切错了）
    ("Ducati Dubai", "+971 4 333 0085"),
    ("Sharmax Motors", "+971 4 777 6810"),
])

# 最终统计
print("\n=== 修正后全球状态 ===")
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
