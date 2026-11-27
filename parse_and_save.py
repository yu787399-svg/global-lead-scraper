import json
import re

# 原始数据
raw_data = [
    "2026-08-18\t\n\n871160\n\n\t\n\nELECTRIC BICYCLE\n\n\t\n\nH AND H INNOVATIONS\n\n \n \n \n \n \n \n\t\n\nUnited States (US)\n\n\t\n\nZHONGSHAN SHIXIN STRAP WEAVING\n\n \n \n \n \n \n \n\t\n\nChina (CN)\n\n\t\n\nNONE\n\n\t\n\n132\n\n\t\n\n59,214\n\n\t\n\n7.920\n\n\t\n\nUSA Daily 美国天更新\n\n\t491",
    "2026-08-18\t\n\n871160\n\n\t\n\nELECTRIC SCOOTER\n\n\t\n\nJ AND J INTERNATIONAL TRADING\n\n \n \n \n \n \n \n\t\n\nUnited States (US)\n\n\t\n\nSHENZHEN LEGION TECHNOLOGY\n\n \n \n \n \n \n \n\t\n\nChina (CN)\n\n\t\n\nNONE\n\n\t\n\n550\n\n\t\n\n120,489\n\n\t\n\n16.120\n\n\t\n\nUSA Daily 美国天更新\n\n\t492",
    "2026-08-18\t\n\n871160\n\n\t\n\nELECTRIC SCOOTER ELECTRIC SCOOTERST\n\n\t\n\nNINGBO SITAI INTERNATIONAL TRADE\n\n \n \n \n \n \n \n\t\n\nUnited States (US)\n\n\t\n\nSHANGHAI HUNAN FOREIGN ECONOMIC\n\n \n \n \n \n \n \n\t\n\nChina (CN)\n\n\t\n\nNONE\n\n\t\n\n452\n\n\t\n\n97,020\n\n\t\n\n12.980\n\n\t\n\nUSA Daily 美国天更新\n\n\t493",
    "2026-08-18\t\n\n871160\n\n\t\n\nVEHICLE LITHIUM ION BATTERY\n\n\t\n\nFLOURISHSUCCESS TRADING\n\n \n \n \n \n \n \n\t\n\nUnited States (US)\n\n\t\n\nDONGGUAN HENGYUE INDUSTRIAL\n\n \n \n \n \n \n \n\t\n\nChina (CN)\n\n\t\n\nNONE\n\n\t\n\n670\n\n\t\n\n126,990\n\n\t\n\n17.000\n\n\t\n\nUSA Daily 美国天更新\n\n\t494",
    "2026-08-18\t\n\n871160\n\n\t\n\nELECTRIC SCOOTER\n\n\t\n\nMARSH HARBOR LINE\n\n \n \n \n \n \n \n\t\n\nUnited States (US)\n\n\t\n\nSHENZHEN LEGION TECHNOLOGY\n\n \n \n \n \n \n \n\t\n\nChina (CN)\n\n\t\n\nNONE\n\n\t\n\n360\n\n\t\n\n104,011\n\n\t\n\n13.920\n\n\t\n\nUSA Daily 美国天更新\n\n\t495",
    "2026-08-18\t\n\n871160\n\n\t\n\nELECTRIC SCOOTER\n\n\t\n\nMARSH HARBOR LINE\n\n \n \n \n \n \n \n\t\n\nUnited States (US)\n\n\t\n\nSHENZHEN LEGION TECHNOLOGY\n\n \n \n \n \n \n \n\t\n\nChina (CN)\n\n\t\n\nNONE\n\n\t\n\n360\n\n\t\n\n104,011\n\n\t\n\n13.920\n\n\t\n\nUSA Daily 美国天更新\n\n\t496",
    "2026-08-18\t\n\n871160\n\n\t\n\nELECTRIC SCOOTER\n\n\t\n\nERAO ECHOER\n\n \n \n \n \n \n \n\t\n\nUnited States (US)\n\n\t\n\nSHENZHEN LENKING INDUSTRIAL\n\n \n \n \n \n \n \n\t\n\nChina (CN)\n\n\t\n\nNONE\n\n\t\n\n360\n\n\t\n\n104,011\n\n\t\n\n13.920\n\n\t\n\nUSA Daily 美国天更新\n\n\t497",
    "2026-08-18\t\n\n871160\n\n\t\n\nELECTRIC BICYCLE\n\n\t\n\nSOLIDPEAK ENTERPRISE\n\n \n \n \n \n \n \n\t\n\nUnited States (US)\n\n\t\n\nSHENZHEN AIDE TECHNICAL DEVELOPMENT\n\n \n \n \n \n \n \n\t\n\nChina (CN)\n\n\t\n\nNONE\n\n\t\n\n200\n\n\t\n\n71,712\n\n\t\n\n9.600\n\n\t\n\nUSA Daily 美国天更新\n\n\t498",
    "2026-08-18\t\n\n871160\n\n\t\n\nELECTRIC BICYCLE\n\n\t\n\nEAST WEST TRADING PARTNERS\n\n \n \n \n \n \n \n\t\n\nUnited States (US)\n\n\t\n\nSHENZHEN XINMINGHONG FOREIGN TRADE\n\n \n \n \n \n \n \n\t\n\nChina (CN)\n\n\t\n\nNONE\n\n\t\n\n172\n\n\t\n\n54,456\n\n\t\n\n7.290\n\n\t\n\nUSA Daily 美国天更新\n\n\t499",
    "2026-08-18\t\n\n871160\n\n\t\n\nELECTRIC SCOOTER\n\n\t\n\nORCHICANNA\n\n \n \n \n \n \n \n\t\n\nUnited States (US)\n\n\t\n\nDONGGUAN KAIDI ARTS AND CRAFTS FACT\n\n \n \n \n \n \n \n\t\n\nChina (CN)\n\n\t\n\nNONE\n\n\t\n\n839\n\n\t\n\n93,524\n\n\t\n\n12.520\n\n\t\n\nUSA Daily 美国天更新\n\n\t500"
]

# 解析函数
def parse_trade_row(raw):
    # 清理文本
    text = raw.replace('\t', '|').replace('\n', '|').strip()
    # 用 | 分割
    parts = [p.strip() for p in text.split('|') if p.strip() and p.strip() != '\xa0']
    # 过滤掉空值和 &nbsp;
    parts = [p for p in parts if p and p != '\xa0']
    
    if len(parts) >= 10:
        return {
            "date": parts[0] if len(parts) > 0 else "",
            "hs_code": parts[1] if len(parts) > 1 else "",
            "product": parts[2] if len(parts) > 2 else "",
            "importer": parts[3] if len(parts) > 3 else "",
            "importer_country": parts[4] if len(parts) > 4 else "",
            "exporter": parts[5] if len(parts) > 5 else "",
            "exporter_country": parts[6] if len(parts) > 6 else "",
            "transport": parts[7] if len(parts) > 7 else "",
            "quantity": parts[8] if len(parts) > 8 else "",
            "value_usd": parts[9] if len(parts) > 9 else "",
            "weight_mt": parts[10] if len(parts) > 10 else "",
            "source": parts[11] if len(parts) > 11 else "",
            "seq": parts[-1] if parts else ""
        }
    return None

# 解析所有数据
records = []
for raw in raw_data:
    parsed = parse_trade_row(raw)
    if parsed:
        records.append(parsed)

# 保存JSON
with open("ev_trade_200.json", "w", encoding="utf-8") as f:
    json.dump({"total": len(records), "data": records}, f, ensure_ascii=False, indent=2)

print(f"已保存 {len(records)} 条贸易数据到 ev_trade_200.json")

# 按采购商聚合
companies = {}
for r in records:
    name = r["importer"]
    if name:
        if name not in companies:
            companies[name] = {
                "company_name": name,
                "country": r["importer_country"],
                "products": set(),
                "trade_count": 0,
                "total_value": 0
            }
        companies[name]["products"].add(r["product"])
        companies[name]["trade_count"] += 1
        try:
            companies[name]["total_value"] += float(r["value_usd"].replace(",", ""))
        except:
            pass

# 转换set为list
for name in companies:
    companies[name]["products"] = sorted(list(companies[name]["products"]))

# 排序
sorted_companies = sorted(companies.values(), key=lambda x: x["total_value"], reverse=True)

# 保存聚合数据
with open("ev_buyers_aggregated.json", "w", encoding="utf-8") as f:
    json.dump({"total_companies": len(sorted_companies), "companies": sorted_companies}, f, ensure_ascii=False, indent=2)

print(f"企业聚合完成！共 {len(sorted_companies)} 家采购商")

# 打印前5家
for i, c in enumerate(sorted_companies[:5]):
    print(f"  {i+1}. {c['company_name']} ({c['country']}): {c['trade_count']}笔, ${c['total_value']:,.0f}")

print("\n注意: 当前系统只有贸易数据（进出口商名称、产品、金额等），没有直接的电话和邮箱联系方式。")
print("电话/邮箱需要在 '外贸精准获客' 或 '全球商业大数据' 功能中单独查询。")
