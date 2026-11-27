"""
BACKGROUND BATCH SCRAPER — 本地后台跑
用法: python scrape_batch4.py  (然后 python import_batch4.py)

用 Playwright 打开 Chrome，批量跑 50+ GMaps URL，每个 URL:
  zoom15 + 循环滚动 + 7字段 pipe (name|phone|cat|rating|reviews|address|place_url)

生成 batch4_raw.txt，然后用 import 脚本导入 CSV
"""
import re, sys, time, json, os
from datetime import datetime

# ============ 批量 URL 池 (zoom15, English locale) ============
# 每个国家 4-8 个 neighborhood × 精准关键词
URLS = [
    # —— GERMANY Berlin 扩城 ——
    ("Germany","Berlin","https://www.google.com/maps/search/bike+dealer+Berlin+Prenzlauer+Berg/@52.5333,13.4080,15z?hl=en"),
    ("Germany","Berlin","https://www.google.com/maps/search/moto+shop+Berlin+Charlottenburg/@52.5200,13.3200,15z?hl=en"),
    ("Germany","Berlin","https://www.google.com/maps/search/cycling+store+Berlin+Friedrichshain/@52.5167,13.4500,15z?hl=en"),
    ("Germany","Berlin","https://www.google.com/maps/search/e-bike+shop+Berlin+Pankow/@52.5611,13.4189,15z?hl=en"),
    # —— FRANCE Paris 扩城 ——
    ("France","Paris","https://www.google.com/maps/search/bike+shop+Paris+Bastille/@48.8560,2.3690,15z?hl=en"),
    ("France","Paris","https://www.google.com/maps/search/moto+dealer+Paris+Saint+Germain/@48.8520,2.3370,15z?hl=en"),
    ("France","Paris","https://www.google.com/maps/search/cycling+store+Paris+Le+Marais/@48.8597,2.3580,15z?hl=en"),
    ("France","Lyon","https://www.google.com/maps/search/bike+dealer+Lyon+Presquile/@45.7550,4.8300,15z?hl=en"),
    # —— JAPAN Tokyo 扩城 ——
    ("Japan","Tokyo","https://www.google.com/maps/search/bicycle+shop+Tokyo+Shinjuku/@35.6938,139.7034,15z?hl=en"),
    ("Japan","Tokyo","https://www.google.com/maps/search/moto+shop+Tokyo+Asakusa/@35.7147,139.7967,15z?hl=en"),
    ("Japan","Tokyo","https://www.google.com/maps/search/cycling+store+Tokyo+Ginza/@35.6753,139.7620,15z?hl=en"),
    ("Japan","Tokyo","https://www.google.com/maps/search/e-bike+dealer+Tokyo+Akihabara/@35.6983,139.7719,15z?hl=en"),
    # —— KOREA Seoul 扩城 ——
    ("South_Korea","Seoul","https://www.google.com/maps/search/bike+shop+Seoul+Gangnam/@37.4979,127.0276,15z?hl=en"),
    ("South_Korea","Seoul","https://www.google.com/maps/search/moto+dealer+Seoul+Gangbuk/@37.5665,127.0200,15z?hl=en"),
    ("South_Korea","Seoul","https://www.google.com/maps/search/cycling+store+Seoul+Yeouido/@37.5219,126.9247,15z?hl=en"),
    ("South_Korea","Seoul","https://www.google.com/maps/search/e-bike+dealer+Seoul+Jongno/@37.5760,126.9900,15z?hl=en"),
    # —— USA NYC 扩城 ——
    ("United_States","New_York","https://www.google.com/maps/search/bike+shop+NYC+Brooklyn+Williamsburg/@40.7081,-73.9571,15z?hl=en"),
    ("United_States","New_York","https://www.google.com/maps/search/moto+dealer+NYC+Queens+Long+Island+City/@40.7447,-73.9485,15z?hl=en"),
    ("United_States","New_York","https://www.google.com/maps/search/cycling+store+NYC+Manhattan+East+Village/@40.7260,-73.9820,15z?hl=en"),
    ("United_States","New_York","https://www.google.com/maps/search/e-bike+dealer+NYC+Chelsea/@40.7460,-74.0000,15z?hl=en"),
    # —— UK London 扩城 ——
    ("United_Kingdom","London","https://www.google.com/maps/search/bike+shop+London+Brixton/@51.4556,-0.1020,15z?hl=en"),
    ("United_Kingdom","London","https://www.google.com/maps/search/moto+dealer+London+Hackney/@51.5450,-0.0600,15z?hl=en"),
    ("United_Kingdom","London","https://www.google.com/maps/search/cycling+store+London+Shoreditch/@51.5256,-0.0800,15z?hl=en"),
    ("United_Kingdom","London","https://www.google.com/maps/search/e-bike+dealer+London+Bethnal+Green/@51.5280,-0.0600,15z?hl=en"),
    # —— ITALY Rome 扩城 ——
    ("Italy","Rome","https://www.google.com/maps/search/bike+shop+Rome+Testaccio/@41.8811,12.4878,15z?hl=en"),
    ("Italy","Rome","https://www.google.com/maps/search/moto+dealer+Rome+Monti/@41.8958,12.4805,15z?hl=en"),
    ("Italy","Rome","https://www.google.com/maps/search/cycling+store+Rome+Prati/@41.9000,12.4560,15z?hl=en"),
    ("Italy","Rome","https://www.google.com/maps/search/e-bike+dealer+Rome+Esquilino/@41.8940,12.4950,15z?hl=en"),
    # —— SPAIN Madrid 扩城 ——
    ("Spain","Madrid","https://www.google.com/maps/search/bike+shop+Madrid+Retiro/@40.4154,-3.6842,15z?hl=en"),
    ("Spain","Madrid","https://www.google.com/maps/search/moto+dealer+Madrid+Malasana/@40.4260,-3.7030,15z?hl=en"),
    ("Spain","Madrid","https://www.google.com/maps/search/cycling+store+Madrid+Argüelles/@40.4290,-3.7100,15z?hl=en"),
    ("Spain","Madrid","https://www.google.com/maps/search/e-bike+dealer+Madrid+Gran+Via/@40.4200,-3.7060,15z?hl=en"),
    # —— RUSSIA Moscow 扩城 ——
    ("Russia","Moscow","https://www.google.com/maps/search/bike+shop+Moscow+Tverskaya/@55.7669,37.6063,15z?hl=en"),
    ("Russia","Moscow","https://www.google.com/maps/search/moto+dealer+Moscow+Taganskaya/@55.7400,37.6500,15z?hl=en"),
    ("Russia","Moscow","https://www.google.com/maps/search/cycling+store+Moscow+Khamovniki/@55.7300,37.5800,15z?hl=en"),
    ("Russia","Moscow","https://www.google.com/maps/search/e-bike+dealer+Moscow+Zamoskvorechye/@55.7300,37.6200,15z?hl=en"),
    # —— BRAIL Rio/SP 扩城 ——
    ("Brazil","Rio_de_Janeiro","https://www.google.com/maps/search/bike+shop+Rio+Lapa/@-22.9690,-43.1820,15z?hl=en"),
    ("Brazil","Rio_de_Janeiro","https://www.google.com/maps/search/moto+dealer+Rio+Centro/@-22.8990,-43.1810,15z?hl=en"),
    ("Brazil","Sao_Paulo","https://www.google.com/maps/search/bike+shop+SP+Vila+Madalena/@-23.5570,-46.6710,15z?hl=en"),
    ("Brazil","Sao_Paulo","https://www.google.com/maps/search/moto+dealer+SP+Moema/@-23.6090,-46.6570,15z?hl=en"),
    # —— INDIA Mumbai 扩城 ——
    ("India","Mumbai","https://www.google.com/maps/search/bike+shop+Mumbai+Worli/@19.0176,72.8149,15z?hl=en"),
    ("India","Mumbai","https://www.google.com/maps/search/moto+dealer+Mumbai+Bandra/@19.0596,72.8295,15z?hl=en"),
    # —— THAILAND Bangkok 扩城 ——
    ("Thailand","Bangkok","https://www.google.com/maps/search/bike+shop+Bangkok+Thonburi/@13.7439,100.4889,15z?hl=en"),
    ("Thailand","Bangkok","https://www.google.com/maps/search/moto+dealer+Bangkok+Chit Lom/@13.7563,100.5018,15z?hl=en"),
    # —— AUSTRALIA Melbourne 扩城 ——
    ("Australia","Melbourne","https://www.google.com/maps/search/bike+shop+Melbourne+Fitzroy/@-37.7971,144.9837,15z?hl=en"),
    ("Australia","Melbourne","https://www.google.com/maps/search/moto+dealer+Melbourne+Prahran/@-37.8530,144.9830,15z?hl=en"),
    # —— EGYPT Cairo 扩城 ——
    ("Egypt","Cairo","https://www.google.com/maps/search/bike+shop+Cairo+Downtown/@30.0444,31.2357,15z?hl=en"),
    ("Egypt","Cairo","https://www.google.com/maps/search/moto+dealer+Cairo+Heliopolis/@30.0950,31.3200,15z?hl=en"),
    # —— TURKEY Istanbul 扩城 ——
    ("Turkey","Istanbul","https://www.google.com/maps/search/bike+shop+Istanbul+Beyoglu/@41.0358,28.9775,15z?hl=en"),
    ("Turkey","Istanbul","https://www.google.com/maps/search/moto+dealer+Istanbul+Kadikoy/@40.9920,29.0300,15z?hl=en"),
    # —— POLAND Warsaw 扩城 ——
    ("Poland","Warsaw","https://www.google.com/maps/search/bike+shop+Warsaw+Praga/@52.2550,21.0500,15z?hl=en"),
    ("Poland","Warsaw","https://www.google.com/maps/search/moto+dealer+Warsaw+Mokotow/@52.2180,21.0180,15z?hl=en"),
    # —— UAE Dubai 扩城 ——
    ("United_Arab_Emirates","Dubai","https://www.google.com/maps/search/bike+shop+Dubai+Deira/@25.2769,55.3051,15z?hl=en"),
    ("United_Arab_Emirates","Dubai","https://www.google.com/maps/search/moto+dealer+Dubai+Sheikh+Zayed+Road/@25.2000,55.2700,15z?hl=en"),
]

# ============ 提取 JS — Playwright 必须包成 IIFE ============
EXTRACT_JS = r"""
(function(){
var feed=document.querySelector('[role="feed"]');if(!feed)return"NO FEED";
var seen=new Set();var results=[];var prevH=0;var stable=0;var it=0;
function bw(ms){var s=Date.now();while(Date.now()-s<ms){}}
function cleanPhone(t){
  var pm=t.match(/[\+]?\d{1,3}[\s\.\-\(\)]*\d{1,4}[\s\.\-\(\)]*\d{2,4}[\s\.\-\(\)]*\d{2,4}[\s\.\-\(\)]*\d{2,4}/);
  if(!pm)pm=t.match(/0\d[\s\.\-]*\d{2,4}[\s\.\-]*\d{3,4}[\s\.\-]*\d{3,4}/);
  if(pm){var pd=pm[0].replace(/[^\d+]/g,'');if(pd.length>=5&&pd.length<=15)return pm[0].trim();}
  return'';
}
function collect(){
  var items=feed.querySelectorAll('a[href*="/place/"]');
  for(var i=0;i<items.length;i++){
    var a=items[i];
    var n=(a.getAttribute('aria-label')||a.innerText||'').trim();
    if(!n||n.length<2)continue;
    var k=n.substring(0,40);
    if(seen.has(k))continue;seen.add(k);
    var p=a.closest('article')||a.parentElement||a;
    var t=(p.innerText||'').trim();
    var ph=cleanPhone(t);
    var rv='';
    var lines=t.split('\n').map(function(l){return l.trim();}).filter(function(l){return l.length>2&&l.length<200;});
    for(var li=0;li<Math.min(5,lines.length);li++){
      var m=lines[li].match(/[(\[]\s*(\d{2,5})\s*[)\]]/);
      if(m){rv=m[1];break;}
    }
    var ad='';
    for(var li3=lines.length-1;li3>=Math.max(0,lines.length-3);li3--){
      var c=lines[li3];
      if(c.length>5&&c.length<120&&c.indexOf('★')<0&&c.indexOf('+')<0&&c.indexOf('Open')<0&&c.indexOf('Closed')<0&&c.indexOf('"')<0&&!c.match(/^\d\s*[★]/)&&!c.match(/Delivery|Directions|Website|Phone/)){
        ad=c.substring(0,100);break;
      }
    }
    var href=a.href||'';
    var cat='electric_bike';
    var ln=n.toLowerCase();
    if(ln.indexOf('moto')>=0||ln.indexOf('motorcycle')>=0||ln.indexOf('dealer')>=0||ln.indexOf('distributor')>=0||ln.indexOf('wholesale')>=0||ln.indexOf('importer')>=0||ln.indexOf('concessionnaire')>=0)cat='offroad_motorcycle';
    if((ln.indexOf('moto')>=0||ln.indexOf('motorcycle')>=0)&&ln.indexOf('elect')>=0)cat='electric_motorcycle';
    results.push(n.replace(/[\s]*[\(（].*$/,'').trim().substring(0,120)+'|'+ph+'|'+cat+'||'+rv+'|'+ad+'|'+href);
  }
}
while(it<50){collect();feed.scrollTop+=700;bw(300);var h=feed.scrollHeight;if(h===prevH){stable++;if(stable>=5)break;}else{stable=0;}prevH=h;it++;}
collect();
return results.join("\n");
})()
"""

def scrape_all(output_file):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("❌ 需要安装 playwright: pip install playwright && playwright install chromium")
        sys.exit(1)

    all_results = []  # list of (country, city, pipe_line)
    print(f"🚀 启动 Playwright，共 {len(URLS)} 个 URL...")
    start = time.time()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=False)  # headless=True 可加速，但 GMaps 可能拦
        context = browser.new_context(
            viewport={"width": 1400, "height": 900},
            locale="en-US",
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/YOUR_SERVER_IP Safari/537.36"
        )
        page = context.new_page()

        for idx, (country, city, url) in enumerate(URLS):
            print(f"  [{idx+1}/{len(URLS)}] {country}/{city} ... ", end="", flush=True)
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(5000)
                # 确认 feed 存在
                feed = page.query_selector('[role="feed"]')
                if not feed:
                    print("NO FEED")
                    continue
                raw = page.evaluate(EXTRACT_JS)
                if raw.startswith("NO FEED") or not raw.strip():
                    print("EMPTY")
                    continue
                lines = [l for l in raw.split("\n") if l.strip()]
                for line in lines:
                    all_results.append((country, city, line.strip()))
                print(f"+{len(lines)}")
            except Exception as e:
                print(f"ERR {str(e)[:50]}")
            # 反爬虫小睡
            page.wait_for_timeout(2000)

        browser.close()

    elapsed = time.time() - start
    # 保存原始数据
    with open(output_file, "w", encoding="utf-8") as f:
        for country, city, line in all_results:
            f.write(f"{country}||{city}||{line}\n")
    
    # 统计
    countries = set(c for c,_,_ in all_results)
    cities = set((c,city) for c,city,_ in all_results)
    print(f"\n🎉 完成! {len(all_results)} 行 | {len(countries)} 国 | {len(cities)} 城 | 耗时 {elapsed/60:.1f} 分钟")
    print(f"📄 原始数据: {output_file}")
    print(f"下一步: python import_batch4.py")

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "batch4_raw.txt")
    scrape_all(out)
