import requests
import json
import time
import re
from urllib.parse import urlencode

# API配置
BASE_URL = "https://cn7.bigtradedata.com/GlobalExplore/data/result.ashx"
COOKIES = {"account": "68VP4D4B"}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36",
    "Referer": "https://cn7.bigtradedata.com/globalexplore/search.aspx",
    "X-Requested-With": "XMLHttpRequest",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
}

# 基础查询参数（海关编码871160 电动车）
QUERY_BASE = "[907]:[1];[343]:[p110301,p110302,p110303,p110304,p110305,p110307,p110313,p110314,p110312,p110704,p110709,p140106,p110417,p110225,p110412,p110413,p110415,p110220,p110217,p110210,p110207,p110219,p110621,p110503,p110506,p110504,p110509,p110501,p110505,p110507,p110508,p110510,p110511,p110517,p110518,p110519,p110702,p110515,p110620,p110623,p110607,p110610,p110618,p110619,p110609,p110612,p110226,p110613,p110602,p110227,p110614,p110605,p110611,p110615,p110606,p110616,p160608,p160605,p160604,p160606,p160305,p160403,p160202,p160203,p160201,p160407,p160402,p160501,p160303,p160505,p160502,p160503,p160504,p160304,p160507,p160508,p160509,p160102,p160607,p160101,p110516,p110608,p110418,p110224,p110414,p110416,p110311,p160401,p110622,p110523,p110624,p110625,p110626,p110627,p110628,p110629,p110525,p110630,p110631,p110632,p110633,p110526,p110527,p110617,p110634,p110635,p110636,p160302,p160410,p110637,p110638,p110229,p110419,p110529,p110712,p110530,p110531,p110315,p110639,p110230,p160411,p110640,p110641,p110316,p110533,p110642,p110317,p110231,p110643,p110713,p110644,p110534,p110645,p110646,p140136,p110647,p110318,p110232,p160510,p110648,p110649,p110650,p110651,p110233,p110234,p110652,p110653,p110235,p110654,p110535,p110536,p110655,p110320,p110321,p110656,p110657,p110223]:[全D];[312]:[202608|202608];[309]:[5147];[15010]:[1];[110]:[1];[310]:[871160];[331]:[]:[6]:[1]:[];[314]:[]:[1]:[1]:[];[317]:[]:[1]:[1]:[];[352]:[];[316]:[]:[1]:[1]:[];[102]:[0];[103]:[1];[104]:[0]"

def fetch_page(page_num, lastid=None, lastid2=None):
    params = {
        "page": page_num,
        "pagecount": 769,
        "records": 7687,
        "code": "t0309",
        "index": page_num,
        "tracing": "",
        "query": QUERY_BASE,
        "query2": QUERY_BASE,
        "query3": "",
        "pagesize": 10,
        "business": 0,
        "rehead": 0,
        "statistics": 1,
        "operate": 0,
        "hits": "",
        "spname": "",
        "showed": "312,310,331,314,315,317,316,335,320,324,323,343",
        "order": "",
        "direct": ""
    }
    if lastid:
        params["lastid"] = lastid
    if lastid2:
        params["lastid2"] = lastid2
    
    try:
        resp = requests.post(BASE_URL, data=params, cookies=COOKIES, headers=HEADERS, timeout=30)
        if resp.status_code == 200:
            return resp.json()
        else:
            print(f"HTTP {resp.status_code} for page {page_num}")
            return None
    except Exception as e:
        print(f"Error fetching page {page_num}: {e}")
        return None

def parse_html_list(html_str):
    """解析编码的HTML列表为结构化数据"""
    from urllib.parse import unquote
    html = unquote(html_str)
    # 简单提取tr>td内容
    rows = []
    trs = re.findall(r'<tr>(.*?)</tr>', html, re.DOTALL)
    for tr in trs:
        tds = re.findall(r'<td[^>]*>(.*?)</td>', tr, re.DOTALL)
        cells = []
        for td in tds:
            # 清理HTML标签
            text = re.sub(r'<[^>]+>', '', td).strip()
            text = text.replace('&nbsp;', ' ').replace('\n', ' ').strip()
            cells.append(text)
        if len(cells) >= 10:
            rows.append(cells)
    return rows

# 主程序
all_data = []
lastid = "52126631"  # 第一页的lastid
lastid2 = "52126631"
total_pages = 769
save_interval = 10  # 每10页保存一次

print(f"开始抓取电动车数据（海关编码871160），共{total_pages}页，7687条记录...")

for page in range(1, total_pages + 1):
    data = fetch_page(page, lastid, lastid2)
    if data and "list" in data:
        rows = parse_html_list(data["list"])
        all_data.extend(rows)
        
        # 更新lastid用于下一页
        # 从响应中找新的lastid
        if "lastid" in data:
            lastid = data["lastid"]
            lastid2 = data.get("lastid2", data["lastid"])
        
        print(f"第{page}页: 获取{len(rows)}条，累计{len(all_data)}条")
        
        # 定期保存
        if page % save_interval == 0:
            with open("ev_trade_all.json", "w", encoding="utf-8") as f:
                json.dump({"total": len(all_data), "data": all_data}, f, ensure_ascii=False, indent=2)
            print(f"  -> 已保存到 ev_trade_all.json")
        
        time.sleep(0.5)  # 礼貌等待
    else:
        print(f"第{page}页: 获取失败，跳过")
        time.sleep(1)

# 最终保存
with open("ev_trade_all.json", "w", encoding="utf-8") as f:
    json.dump({"total": len(all_data), "data": all_data}, f, ensure_ascii=False, indent=2)

print(f"\n完成！共抓取{len(all_data)}条电动车贸易数据")
print(f"保存路径: ev_trade_all.json")

# 按企业聚合
companies = {}
for row in all_data:
    if len(row) >= 5:
        importer = row[3] if len(row) > 3 else ""
        if importer:
            if importer not in companies:
                companies[importer] = {
                    "company_name": importer,
                    "country": row[4] if len(row) > 4 else "",
                    "products": set(),
                    "trade_count": 0,
                    "total_value": 0
                }
            companies[importer]["products"].add(row[2] if len(row) > 2 else "")
            companies[importer]["trade_count"] += 1

# 转换set为list
for name in companies:
    companies[name]["products"] = list(companies[name]["products"])

with open("ev_buyers_aggregated.json", "w", encoding="utf-8") as f:
    json.dump({"total_companies": len(companies), "companies": list(companies.values())}, f, ensure_ascii=False, indent=2)

print(f"企业聚合完成！共{len(companies)}家采购商")
print(f"保存路径: ev_buyers_aggregated.json")
