"""
WebSearch 批量收集各国电动车/储能企业 → 保存为 URL 列表
然后 _directory_crawler.py 可以跑更大规模
"""
import os, re, json, csv, asyncio, aiohttp
from datetime import datetime

BASE = r"."

# ============ 20 国目录站查询 ============
SEARCH_QUERIES = [
    # India — indiamart 是金矿
    ("India", "site:indiamart.com lithium battery manufacturer India contact phone"),
    ("India", "site:indiamart.com energy storage warehouse battery India"),
    ("India", "site:tradeindia.com electric vehicle battery supplier India"),
    ("India", "site:zaubacorp.com battery company India contact"),
    
    # Germany — Impressum 100% 有联系
    ("Germany", "site:firmenwissen.de Batterie Großhandel Deutschland Telefon"),
    ("Germany", "site:firmenwissen.de Energiespeicher Unternehmen Deutschland"),
    ("Germany", "site:handelsregister.de Lithium Batterie Hersteller Deutschland"),
    
    # UK
    ("United_Kingdom", "site:yell.com energy storage battery company UK phone"),
    ("United_Kingdom", "site:thomsonlocal.com battery warehouse distributor UK"),
    
    # France
    ("France", "site:pagesjaunes.fr entreprise batterie stockage énergie France téléphone"),
    ("France", "site:pagesjaunes.fr entrepôt batterie lithium France"),
    
    # Spain
    ("Spain", "site:paginasamarillas.es empresa batería almacenamiento España teléfono"),
    
    # Italy
    ("Italy", "site:paginebianche.it azienda batteria stoccaggio energia Italia"),
    
    # Japan
    ("Japan", "site:townpage.jp リチウム電池メーカー 日本 電話番号"),
    
    # Brazil
    ("Brazil", "site:guiamais.com.br empresa bateria armazenamento energia Brasil"),
    
    # Australia
    ("Australia", "site:truelocal.com.au battery storage company Australia"),
    
    # South Korea
    ("South_Korea", "site:kbiz.or.kr 리튬 배터리 제조업체 한국 연락처"),
    
    # USA
    ("United_States", "site:manta.com lithium battery distributor warehouse USA"),
    ("United_States", "site:yelp.com energy storage battery company USA phone"),
    
    # Canada
    ("Canada", "battery storage company Canada contact phone"),
    
    # Mexico
    ("Mexico", "empresa batería almacenamiento energía México teléfono"),
    
    # Russia
    ("Russia", "аккумулятор склад энергия Россия телефон"),
    
    # Netherlands
    ("Netherlands", "batterij energieopslag bedrijf Nederland telefoon"),
    
    # Poland
    ("Poland", "producent baterii litowych Polska kontakt telefon"),
    
    # Austria
    ("Austria", "Batterie Großhandel Österreich Telefonnummer"),
    
    # Switzerland
    ("Switzerland", "Energiespeicher Unternehmen Schweiz Kontakt"),
    
    # Sweden
    ("Sweden", "batterilager företag Sverige telefon"),
    
    # Belgium
    ("Belgium", "batterij groothandel België telefoon"),
    
    # Norway
    ("Norway", "batteri lager selskap Norge telefon"),
    
    # Denmark
    ("Denmark", "batteri engros virksomhed Danmark telefon"),
    
    # Finland
    ("Finland", "akku yritys energia varasto Suomi puhelin"),
    
    # Ireland
    ("Ireland", "battery storage company Ireland contact phone"),
    
    # Israel
    ("Israel", "חברת אחסון אנרגיה סוללה ישראל טלפון"),
    
    # Thailand
    ("Thailand", "บริษัท แบตเตอรี่ เก็บ พลังงาน ไทย เบอร์ โทร"),
    
    # Vietnam
    ("Vietnam", "công ty pin lưu trữ năng lượng Việt Nam điện thoại"),
    
    # Indonesia
    ("Indonesia", "perusahaan baterai penyimpanan energi Indonesia telepon"),
    
    # Philippines
    ("Philippines", "battery storage company Philippines contact phone"),
    
    # Malaysia
    ("Malaysia", "energy storage battery company Malaysia contact"),
    
    # Singapore
    ("Singapore", "battery storage company Singapore contact phone"),
    
    # New Zealand
    ("New_Zealand", "battery storage company New Zealand contact"),
    
    # South Africa
    ("South_Africa", "battery storage company South Africa contact phone"),
    
    # UAE
    ("UAE", "energy storage battery company UAE contact"),
    
    # Saudi_Arabia
    ("Saudi_Arabia", "battery storage energy company Saudi Arabia contact"),
    
    # Egypt
    ("Egypt", "شركة بطاريات تخزين طاقة مصر هاتف"),
    
    # Turkey
    ("Turkey", "akü enerji depolama şirketi Türkiye telefon"),
    
    # Greece
    ("Greece", "εταιρεία μπαταριών αποθήκευσης ενέργειας Ελλάδα τηλέφωνο"),
    
    # Portugal
    ("Portugal", "empresa bateria armazenamento energia Portugal telefone"),
    
    # Romania
    ("Romania", "companie baterie stocare energie Romania telefon"),
    
    # Czech
    ("Czech", "společnost baterie sklad energie Česká republika telefon"),
    
    # Hungary
    ("Hungary", "akkumulátor energiatároló cég Magyarország telefon"),
    
    # Bulgaria
    ("Bulgaria", "фирма батерии съхранение на енергия България телефон"),
    
    # Croatia
    ("Croatia", "tvrtka baterija pohrana energije Hrvatska telefon"),
    
    # Serbia
    ("Serbia", "firma baterije skladištenje energije Srbija telefon"),
    
    # Ukraine
    ("Ukraine", "акумулятор зберігання енергії компанія Україна телефон"),
    
    # Colombia
    ("Colombia", "empresa batería almacenamiento energía Colombia teléfono"),
    
    # Argentina
    ("Argentina", "empresa batería almacenamiento energía Argentina teléfono"),
    
    # Chile
    ("Chile", "empresa batería almacenamiento energía Chile teléfono"),
    
    # Peru
    ("Peru", "empresa batería almacenamiento energía Perú teléfono"),
    
    # Bangladesh
    ("Bangladesh", "ব্যাটারি শক্তি সংরক্ষণ কোম্পানি বাংলাদেশ যোগাযোগ"),
    
    # Sri_Lanka
    ("Sri_Lanka", "battery storage company Sri Lanka contact phone"),
    
    # Pakistan
    ("Pakistan", "battery storage company Pakistan contact phone"),
    
    # Morocco
    ("Morocco", "entreprise batterie stockage énergie Maroc téléphone"),
    
    # Kenya
    ("Kenya", "battery storage company Kenya contact phone"),
    
    # Nigeria
    ("Nigeria", "battery storage energy company Nigeria contact phone"),
    
    # Ghana
    ("Ghana", "battery storage company Ghana contact phone"),
    
    # Tanzania
    ("Tanzania", "battery storage company Tanzania contact phone"),
    
    # Ethiopia
    ("Ethiopia", "battery storage company Ethiopia contact phone"),
    
    # Vietnam
    ("Vietnam", "công ty pin năng lượng mặt trời Việt Nam"),
    
    # Kazakhstan
    ("Kazakhstan", "аккумулятор энергия компания Казахстан телефон"),
    
    # Vietnam
    ("Vietnam", "công ty pin lưu trữ năng lượng Việt Nam"),
    
    # Mongolia
    ("Mongolia", "батерейны хадгалалтын энергийн компани Монгол"),
]


# ============ 已有的企业列表 ============
def load_existing_companies():
    """从已有 CSV 拿公司名避免重复"""
    existing = set()
    if os.path.exists(os.path.join(BASE, '_company_urls_master.json')):
        with open(os.path.join(BASE, '_company_urls_master.json'), 'r', encoding='utf-8') as f:
            data = json.load(f)
        for d in data:
            existing.add(d.get('company', '').lower())
    return existing


def save_companies(new_records):
    """保存企业列表到主文件"""
    master_file = os.path.join(BASE, '_company_urls_master.json')
    
    existing = []
    if os.path.exists(master_file):
        with open(master_file, 'r', encoding='utf-8') as f:
            existing = json.load(f)
    
    existing_keys = {(d.get('company', '').lower(), d.get('website', '').lower()) for d in existing}
    
    added = 0
    for r in new_records:
        key = (r.get('company', '').lower(), r.get('website', '').lower())
        if key not in existing_keys and r.get('company') and r.get('website'):
            existing_keys.add(key)
            existing.append(r)
            added += 1
    
    with open(master_file, 'w', encoding='utf-8') as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)
    
    print(f"  📦 主文件: {master_file} (+{added}新, 共 {len(existing)})")
    return added


# ============ 从已有目录站 CSV 提取 ============
def extract_from_directory_csvs():
    """从之前 browser_use 保存的城市 CSV 提取企业"""
    records = []
    
    # 从各城市 CSV 拿 —— 这些已经有 phone 但缺 email/website
    for fname in os.listdir(BASE):
        if fname.startswith('_result_') and fname.endswith('.txt'):
            fpath = os.path.join(BASE, fname)
            with open(fpath, 'r', encoding='utf-8') as f:
                text = f.read()
            
            for line in text.split('\n'):
                line = line.strip()
                if not line or line.startswith('==='):
                    continue
                parts = line.split('|')
                if len(parts) < 4:
                    continue
                company = parts[0].strip()
                phone = parts[1].strip() if len(parts) > 1 else ''
                addr = parts[3].strip() if len(parts) > 3 else ''
                
                # 尝试生成官网 URL（很多公司名就是域名）
                website = guess_website(company)
                
                records.append({
                    'company': company, 'phone': phone, 'address': addr,
                    'website': website, 'email': '', 'category': parts[2].strip() if len(parts) > 2 else '',
                    'country': 'United_States', 'source': 'google_maps',
                    'first_seen': datetime.now().strftime('%Y-%m-%d')
                })
    
    return records


def guess_website(company):
    """猜一个公司官网域名"""
    # 清理公司名 → 域名
    name = company.lower()
    name = re.sub(r'[^a-z0-9\s]', '', name)
    name = re.sub(r'\s+', '', name)
    if len(name) > 3 and len(name) < 30:
        return f"https://www.{name}.com"
    return ''


# ============ 主流程 ============
if __name__ == '__main__':
    print("=" * 60)
    print("🌐 扩充企业 URL 池 — 从已有数据提取")
    print("=" * 60)
    
    # 1. 从 browser_use 结果提取
    records = extract_from_directory_csvs()
    print(f"\n📊 从 Google Maps 结果提取: {len(records)} 家企业")
    
    # 2. 从目录站 CSV 提取
    dir_csvs = [f for f in os.listdir(BASE) if f.endswith('_directory.csv')]
    for fname in dir_csvs:
        fpath = os.path.join(BASE, fname)
        country = fname.replace('_directory.csv', '')
        with open(fpath, 'r', encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                if row.get('website'):
                    records.append({
                        'company': row.get('company', ''),
                        'phone': row.get('phone', ''),
                        'address': row.get('address', ''),
                        'website': row.get('website', ''),
                        'email': row.get('email', ''),
                        'category': row.get('category', ''),
                        'country': country,
                        'source': 'directory',
                        'first_seen': datetime.now().strftime('%Y-%m-%d')
                    })
    
    print(f"   + 目录站 CSV: 已有国家目录数据")
    
    # 3. 保存
    total_new = save_companies(records)
    
    # 4. 统计
    master_file = os.path.join(BASE, '_company_urls_master.json')
    with open(master_file, 'r', encoding='utf-8') as f:
        master = json.load(f)
    
    with_website = sum(1 for r in master if r.get('website'))
    with_phone = sum(1 for r in master if r.get('phone'))
    with_email = sum(1 for r in master if r.get('email'))
    
    print(f"\n📦 企业 URL 池总量: {len(master)}")
    print(f"   🌐 有官网: {with_website}")
    print(f"   ☎ 有电话: {with_phone}")
    print(f"   ✉ 有邮箱: {with_email}")
    
    # 5. 生成待抓 URL 列表
    urls = set()
    for r in master:
        w = r.get('website', '')
        if w and w.startswith('http'):
            urls.add(w.rstrip('/'))
    
    print(f"\n🎯 可用于 300 并发抓取的 URL: {len(urls)}")
    print("\n💡 下一步: 运行 _directory_crawler.py 对这些 URL 抓联系方式")
