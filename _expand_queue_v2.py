"""队列扩展器 v2 — 补充二线城市 × 全新高产出关键词（全部白名单安全，避开黑名单词）
只追加 _global_queue.json 中不存在的 URL，不动已有数据。
"""
import json, os
from urllib.parse import quote
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')

# ============ 高产出国家 + 二线城市（在原有大城市列表基础上扩充） ============
NEW_CITIES = {
    "Germany": ["Bonn","Hannover","Karlsruhe","Mannheim","Augsburg","Wiesbaden","Gelsenkirchen","Braunschweig","Kiel","Aachen","Magdeburg","Freiburg","Krefeld","Mainz","Luebeck","Erfurt","Rostock","Kassel","Halle","Potsdam"],
    "France": ["Reims","Le Havre","Saint-Etienne","Toulon","Grenoble","Dijon","Angers","Nimes","Aix-en-Provence","Clermont-Ferrand","Le Mans","Rennes","Brest","Tours","Amiens","Limoges","Annecy","Metz","Nancy","Avignon"],
    "Italy": ["Verona","Messina","Padova","Trieste","Brescia","Taranto","Prato","Reggio Calabria","Modena","Perugia","Ravenna","Livorno","Cagliari","Foggia","Rimini","Salerno","Ferrara","Latina","Monza","Parma"],
    "Spain": ["Vigo","Gijon","Granada","Elche","Terrassa","Badalona","Sabadell","Jerez","Tarragona","Leon","Cadiz","Cartagena","Almeria","Huelva","Logrono","Salamanca","Burgos","Albacete","Girona","Lleida"],
    "United_Kingdom": ["Sheffield","Bradford","Nottingham","Newcastle","Stoke","Southampton","Derby","Portsmouth","Brighton","Plymouth","Leicester","Coventry","Belfast","Aberdeen","Dundee","Swansea","York","Norwich","Wolverhampton","Exeter"],
    "Russia": ["Saratov","Tolyatti","Ryazan","Penza","Lipetsk","Kirov","Cheboksary","Kaliningrad","Bryansk","Tver","Ivanovo","Kursk","Belgorod","Sochi","Vladimir","Arkhangelsk","Kaluga","Smolensk","Stavropol","Ulan-Ude"],
    "Turkey": ["Konya","Kayseri","Eskisehir","Samsun","Diyarbakir","Adana","Gaziantep","Mersin","Kocaeli","Denizli","Sanliurfa","Ordu","Malatya","Trabzon","Erzurum","Van","Antakya","Balikesir","Aydin","Tekirdag"],
    "Poland": ["Bydgoszcz","Zabrze","Olsztyn","Bielsko-Biala","Rzeszow","Rybnik","Torun","Gorzow","Elblag","Kielce","Legnica","Czestochowa","Radom","Bialystok","Tarnow","Sosnowiec","Gliwice","Opole","Plock","Koszalin"],
    "Brazil": ["Campinas","Goiania","Guarulhos","Nova Iguacu","Sao Bernardo","Santo Andre","Ribeirao Preto","Niteroi","Joao Pessoa","Maceio","Teresina","Natal","Cuiaba","Florianopolis","Vitoria","Londrina","Maringa","Aracaju","Feira de Santana","Juiz de Fora"],
    "Mexico": ["Leon","Juarez","Torreon","Queretaro","Merida","Toluca","San Luis Potosi","Aguascalientes","Hermosillo","Saltillo","Culiacan","Chihuahua","Veracruz","Morelia","Cancun","Tampico","Reynosa","Matamoros","Durango","Tuxtla"],
    "India": ["Jaipur","Lucknow","Surat","Kanpur","Nagpur","Indore","Bhopal","Visakhapatnam","Patna","Vadodara","Ghaziabad","Ludhiana","Agra","Nashik","Ranchi","Coimbatore","Kochi","Thiruvananthapuram","Guwahati","Bhubaneswar"],
    "Indonesia": ["Semarang","Makassar","Palembang","Tangerang","Depok","Bekasi","Bogor","Batam","Pekanbaru","Yogyakarta","Malang","Denpasar","Solo","Balikpapan","Pontianak","Manado","Ambon","Kupang"],
    "Thailand": ["Nonthaburi","Pak Kret","Chiang Rai","Udon Thani","Nakhon Ratchasima","Surat Thani","Khon Kaen","Songkhla","Rayong","Phitsanulok","Nakhon Sawan","Krabi"],
    "Vietnam": ["Can Tho","Bien Hoa","Nha Trang","Quy Nhon","Hue","Vung Tau","Ha Long","Thai Nguyen","Nam Dinh","Vinh","Buon Ma Thuot","Da Lat"],
    "Japan": ["Sapporo","Sendai","Saitama","Chiba","Niigata","Shizuoka","Okayama","Kumamoto","Kagoshima","Matsuyama","Nagasaki","Oita","Toyama","Fukushima","Miyazaki","Asahikawa"],
    "South_Korea": ["Daejeon","Ulsan","Suwon","Goyang","Yongin","Changwon","Seongnam","Bucheon","Cheongju","Ansan","Jeonju","Pohang"],
    "UAE": ["Ajman","Ras Al Khaimah","Fujairah","Umm Al Quwain"],
    "Saudi_Arabia": ["Medina","Tabuk","Buraidah","Abha","Hofuf","Jubail","Yanbu","Hail","Najran","Jizan","Arar","Khamis Mushait"],
    "Egypt": ["Mansoura","Tanta","Zagazig","Asyut","Fayoum","Damietta","Ismailia","Aswan","Luxor","Hurghada","Sohag","Benha"],
    "Nigeria": ["Ibadan","Aba","Jos","Ilorin","Benin City","Enugu","Kaduna","Onitsha","Uyo","Calabar","Warri","Maiduguri"],
    "Kenya": ["Kisumu","Nakuru","Eldoret","Thika","Malindi","Naivasha","Nyeri"],
    "South_Africa": ["Soweto","Port Elizabeth","Bloemfontein","Polokwane","Nelspruit","Kimberley","Pietermaritzburg","Rustenburg","George","Upington"],
    "Argentina": ["La Plata","Mar del Plata","Salta","Tucuman","Santa Fe","Neuquen","Resistencia","Parana","San Juan","San Rafael"],
    "Chile": ["Antofagasta","Temuco","Iquique","Puerto Montt","La Serena","Rancagua","Talca","Arica","Chillan","Osorno","Valdivia","Copiapo"],
    "Colombia": ["Pereira","Santa Marta","Ibague","Bucaramanga","Cucuta","Soledad","Villavicencio","Manizales","Neiva","Cartagena","Pasto","Tunja"],
    "Peru": ["Chiclayo","Piura","Iquitos","Cusco","Huancayo","Tacna","Puno","Cajamarca"],
    "Philippines": ["Zamboanga","Bacolod","Cagayan de Oro","Iloilo","Angeles","Baguio","Dagupan","Legazpi","Butuan","Iligan"],
    "Morocco": ["Fes","Oujda","Kenitra","Tetouan","Safi","Agadir","Meknes","Nador","Laayoune","Dakhla"],
    "Algeria": ["Blida","Batna","Setif","Annaba","Tlemcen","Bejaia","Tizi Ouzou","Ouargla","Ghardaia","Skikda"],
    "Pakistan": ["Peshawar","Multan","Hyderabad","Quetta","Gujranwala","Sialkot","Bahawalpur","Sargodha","Sahiwal","Sukkur"],
    "Iran": ["Karaj","Tabriz","Qom","Ahvaz","Kermanshah","Urmia","Rasht","Zahedan","Hamadan","Yazd"],
    "Australia": ["Wollongong","Geelong","Hobart","Townsville","Cairns","Darwin","Ballarat","Bendigo","Toowoomba","Launceston"],
    "Canada": ["Hamilton","London","Kitchener","Halifax","Windsor","Oshawa","Saskatoon","Regina","Victoria","Sherbrooke","Trois-Rivieres","Kelowna"],
    "United_States": ["Jacksonville","Columbus","Fort Worth","Charlotte","Indianapolis","San Jose","Nashville","Oklahoma City","El Paso","Las Vegas","Louisville","Albuquerque","Tucson","Fresno","Sacramento","Kansas City","Mesa","Virginia Beach","Omaha","Colorado Springs","Raleigh","Long Beach","Tulsa","Tampa","New Orleans","Cleveland","Pittsburgh","Cincinnati","St. Louis","Orlando","Buffalo","Honolulu","Anchorage","Salt Lake City","Richmond","Boise","Milwaukee","Detroit","Memphis","Baltimore","Milwaukee","Austin","Phoenix","San Antonio"],
    "Iraq": ["Mosul","Kirkuk","Najaf","Karbala","Sulaymaniyah","Basra"],
    "Israel": ["Netanya","Rishon LeZion","Ashdod","Petah Tikva","Beersheba","Herzliya"],
    "Jordan": ["Zarqa","Irbid","Aqaba","Madaba"],
    "Lebanon": ["Sidon","Tyre","Zahlé","Jounieh","Baalbek"],
    "Tunisia": ["Sfax","Sousse","Bizerte","Gabes","Nabeul"],
    "Ghana": ["Tamale","Takoradi","Cape Coast","Tema","Ho"],
    "Tanzania": ["Mwanza","Arusha","Dodoma","Mbeya","Zanzibar"],
    "Malaysia": ["Johor Bahru","Ipoh","Shah Alam","Petaling Jaya","Kuching","Kota Kinabalu","Malacca","Kuantan"],
    "Bangladesh": ["Khulna","Rajshahi","Sylhet","Barisal","Rangpur","Comilla"],
    "Sri_Lanka": ["Kandy","Galle","Jaffna","Negombo","Trincomalee"],
    "Nepal": ["Lalitpur","Biratnagar","Bhaktapur","Pokhara"],
    "Cambodia": ["Siem Reap","Battambang","Sihanoukville","Kampot"],
    "Laos": ["Vientiane","Luang Prabang","Pakse","Savannakhet"],
    "Myanmar": ["Mandalay","Naypyidaw","Bago","Mawlamyine"],
    "Ukraine": ["Lviv","Odesa","Dnipro","Zaporizhzhia","Vinnytsia","Poltava","Zhytomyr","Chernihiv","Khmelnytskyi","Ternopil"],
    "Belarus": ["Gomel","Mogilev","Vitebsk","Grodno","Brest","Bobruisk"],
    "Romania": ["Cluj-Napoca","Timisoara","Iasi","Constanta","Brasov","Craiova","Galati","Sibiu"],
    "Czech": ["Brno","Ostrava","Plzen","Olomouc","Liberec","Hradec Kralove"],
    "Hungary": ["Debrecen","Szeged","Miskolc","Pecs","Gyor","Nyiregyhaza"],
    "Bulgaria": ["Plovdiv","Varna","Burgas","Ruse","Stara Zagora","Pleven"],
    "Austria": ["Graz","Linz","Salzburg","Innsbruck","Klagenfurt","Wels"],
    "Switzerland": ["Geneva","Basel","Lausanne","Bern","Lugano","Lucerne"],
    "Sweden": ["Gothenburg","Malmo","Uppsala","Linkoping","Orebro","Vasteras"],
    "Norway": ["Bergen","Trondheim","Stavanger","Tromso","Kristiansand","Drammen"],
    "Denmark": ["Aarhus","Odense","Aalborg","Esbjerg","Randers","Kolding"],
    "Finland": ["Espoo","Tampere","Vantaa","Oulu","Turku","Lahti"],
    "Portugal": ["Porto","Braga","Coimbra","Funchal","Setubal","Aveiro"],
    "Greece": ["Thessaloniki","Patras","Heraklion","Larissa","Volos","Ioannina"],
    "Netherlands": ["Rotterdam","The Hague","Utrecht","Eindhoven","Groningen","Tilburg"],
    "Belgium": ["Antwerp","Ghent","Charleroi","Liege","Bruges","Namur"],
    "Ireland": ["Cork","Limerick","Galway","Waterford","Drogheda"],
}

# ============ 第二梯队城市（更大规模，供冠军模板复用） ============
MORE_CITIES = {
    "United_States": ["Baltimore","Milwaukee","Detroit","Memphis","Boston","Washington","Sacramento","Mesa","Atlanta","Miami","Raleigh","Omaha","Colorado Springs","Long Beach","Tulsa","Tampa","New Orleans","Cleveland","Pittsburgh","Cincinnati","St. Louis","Orlando","Buffalo","Honolulu","Anchorage","Salt Lake City","Richmond","Boise","Fresno","Bakersfield","Akron","Wichita","Lubbock","Madison","Spokane","Des Moines","Little Rock","Knoxville","Chattanooga","Provo"],
    "Germany": ["Duisburg","Nurnberg","Bochum","Wuppertal","Bielefeld","Bonn","Munster","Karlsruhe","Mannheim","Augsburg","Wiesbaden","Moenchengladbach","Gelsenkirchen","Braunschweig","Kiel","Aachen","Chemnitz","Halle","Magdeburg","Freiburg","Krefeld","Mainz","Luebeck","Erfurt","Oberhausen","Rostock","Kassel","Potsdam","Saarbruecken","Hamm","Ludwigsburg","Oldenburg","Osnabruecken","Heidelberg","Darmstadt","Solingen","Herne","Neuss","Regensburg","Ingolstadt"],
    "Russia": ["Voronezh","Krasnodar","Ulyanovsk","Izhevsk","Yaroslavl","Vladivostok","Irkutsk","Khabarovsk","Novokuznetsk","Kemerovo","Ryazan","Astrakhan","Naberezhnye Chelny","Penza","Lipetsk","Kirov","Cheboksary","Tula","Kaliningrad","Bryansk","Kursk","Ivanovo","Tver","Taganrog","Nizhny Novgorod","Sochi","Vladimir","Arkhangelsk","Kaluga","Smolensk","Surgut","Nizhnevartovsk","Stavropol","Ufa","Perm","Volgograd","Chelyabinsk","Samara","Omsk","Kazan"],
    "Turkey": ["Antalya","Konya","Kayseri","Eskisehir","Samsun","Diyarbakir","Adana","Gaziantep","Mersin","Kocaeli","Denizli","Sanliurfa","Ordu","Malatya","Trabzon","Erzurum","Van","Antakya","Balikesir","Aydin","Tekirdag","Manisa","Kahramanmaras","Usak","Isparta","Afyon","Zonguldak","Karabuk","Kirikkale","Osmaniye"],
    "Italy": ["Bologna","Florence","Venice","Genoa","Bari","Catania","Verona","Messina","Padova","Trieste","Brescia","Taranto","Prato","Reggio Calabria","Modena","Perugia","Ravenna","Livorno","Cagliari","Foggia","Rimini","Salerno","Ferrara","Latina","Monza","Parma","Pescara","Bolzano","Trento","Udine"],
    "Spain": ["Valencia","Seville","Zaragoza","Malaga","Murcia","Palma","Bilbao","Alicante","Vigo","Gijon","Granada","Elche","Terrassa","Badalona","Sabadell","Jerez","Tarragona","Leon","Cadiz","Cartagena","Almeria","Huelva","Logrono","Salamanca","Burgos","Albacete","Girona","Lleida","Caceres","Toledo"],
    "France": ["Marseille","Lyon","Toulouse","Nice","Nantes","Strasbourg","Montpellier","Bordeaux","Lille","Reims","Le Havre","Saint-Etienne","Toulon","Grenoble","Dijon","Angers","Nimes","Aix-en-Provence","Clermont-Ferrand","Le Mans","Rennes","Brest","Tours","Amiens","Limoges","Annecy","Metz","Nancy","Avignon","Arles"],
    "Poland": ["Warsaw","Krakow","Wroclaw","Poznan","Gdansk","Szczecin","Lublin","Katowice","Bydgoszcz","Zabrze","Olsztyn","Bielsko-Biala","Rzeszow","Rybnik","Torun","Gorzow","Elblag","Kielce","Legnica","Czestochowa","Radom","Bialystok","Tarnow","Sosnowiec","Gliwice","Opole","Plock","Koszalin","Zielona Gora","Gdynia"],
    "Brazil": ["Sao Paulo","Rio de Janeiro","Brasilia","Salvador","Fortaleza","Curitiba","Recife","Porto Alegre","Manaus","Belém","Goiânia","Campinas","São Bernardo","Santo André","Ribeirão Preto","Niterói","João Pessoa","Maceió","Teresina","Natal","Cuiabá","Florianópolis","Vitória","Londrina","Maringá","Aracaju","Feira de Santana","Juiz de Fora","Contagem","São José dos Campos"],
    "Mexico": ["Mexico City","Guadalajara","Monterrey","Puebla","Tijuana","León","Juárez","Torreón","Querétaro","Mérida","Toluca","San Luis Potosí","Aguascalientes","Hermosillo","Saltillo","Culiacán","Chihuahua","Veracruz","Morelia","Cancún","Tampico","Reynosa","Matamoros","Durango","Tuxtla","Oaxaca","Ciudad Victoria","Nogales","Ensenada","La Paz"],
    "India": ["Mumbai","Delhi","Bangalore","Chennai","Hyderabad","Kolkata","Pune","Ahmedabad","Jaipur","Lucknow","Surat","Kanpur","Nagpur","Indore","Bhopal","Visakhapatnam","Patna","Vadodara","Ghaziabad","Ludhiana","Agra","Nashik","Ranchi","Coimbatore","Kochi","Thiruvananthapuram","Guwahati","Bhubaneswar","Jodhpur","Raipur"],
    "Indonesia": ["Jakarta","Surabaya","Bandung","Medan","Semarang","Makassar","Palembang","Tangerang","Depok","Bekasi","Bogor","Batam","Pekanbaru","Yogyakarta","Malang","Denpasar","Solo","Balikpapan","Pontianak","Manado","Cimahi","Jambi","Binjai","Padang","Bandar Lampung"],
    "Thailand": ["Bangkok","Chiang Mai","Phuket","Hat Yai","Nonthaburi","Pak Kret","Chiang Rai","Udon Thani","Nakhon Ratchasima","Surat Thani","Khon Kaen","Songkhla","Rayong","Phitsanulok","Nakhon Sawan","Krabi","Lampang","Chonburi","Hua Hin","Pattaya","Ubon Ratchathani","Narathiwat","Yala","Satun"],
    "Vietnam": ["Hanoi","Ho Chi Minh City","Da Nang","Hai Phong","Can Tho","Bien Hoa","Nha Trang","Quy Nhon","Hue","Vung Tau","Ha Long","Thai Nguyen","Nam Dinh","Vinh","Buon Ma Thuot","Da Lat","Phan Thiet","Rach Gia","Long Xuyen","My Tho"],
    "Japan": ["Tokyo","Osaka","Nagoya","Yokohama","Kyoto","Fukuoka","Hiroshima","Sapporo","Sendai","Saitama","Chiba","Niigata","Shizuoka","Okayama","Kumamoto","Kagoshima","Matsuyama","Nagasaki","Oita","Toyama","Fukushima","Miyazaki","Asahikawa","Naha","Hakodate","Kanazawa"],
    "Colombia": ["Bogotá","Medellín","Cali","Barranquilla","Cartagena","Pereira","Santa Marta","Ibagué","Bucaramanga","Cúcuta","Soledad","Villavicencio","Manizales","Neiva","Pasto","Tunja","Armenia","Montería","Popayán","Sincelejo"],
    "Egypt": ["Cairo","Alexandria","Giza","Port Said","Mansoura","Tanta","Zagazig","Asyut","Fayoum","Damietta","Ismailia","Aswan","Luxor","Hurghada","Sohag","Benha","Sharm El Sheikh","Damanhur","Minya","Qena"],
    "Nigeria": ["Lagos","Abuja","Kano","Port Harcourt","Ibadan","Aba","Jos","Ilorin","Benin City","Enugu","Kaduna","Onitsha","Uyo","Calabar","Warri","Maiduguri","Zaria","Sokoto","Abeokuta","Owerri"],
    "South_Africa": ["Johannesburg","Cape Town","Durban","Pretoria","Soweto","Port Elizabeth","Bloemfontein","Polokwane","Nelspruit","Kimberley","Pietermaritzburg","Rustenburg","George","Upington","East London","Mthatha"],
    "Peru": ["Lima","Arequipa","Trujillo","Chiclayo","Piura","Iquitos","Cusco","Huancayo","Tacna","Puno","Cajamarca","Chimbote","Ica","Juliaca","Huaraz","Pucallpa"],
    "Argentina": ["Buenos Aires","Córdoba","Rosario","Mendoza","La Plata","Mar del Plata","Salta","Tucumán","Santa Fe","Neuquén","Resistencia","Paraná","San Juan","San Rafael","Bahía Blanca","Comodoro Rivadavia"],
    "Chile": ["Santiago","Valparaíso","Concepción","Antofagasta","Temuco","Iquique","Puerto Montt","La Serena","Rancagua","Talca","Arica","Chillán","Osorno","Valdivia","Copiapó","Punta Arenas"],
    "Philippines": ["Manila","Cebu","Davao","Quezon City","Zamboanga","Bacolod","Cagayan de Oro","Iloilo","Angeles","Baguio","Dagupan","Legazpi","Butuan","Iligan","Tacloban","Dasmariñas"],
    "Morocco": ["Casablanca","Rabat","Marrakech","Tangier","Fes","Oujda","Kenitra","Tetouan","Safi","Agadir","Meknes","Nador","Laayoune","Dakhla","Essaouira","Ouarzazate"],
    "Algeria": ["Algiers","Oran","Constantine","Blida","Batna","Setif","Annaba","Tlemcen","Bejaia","Tizi Ouzou","Ouargla","Ghardaia","Skikda","Biskra","Chlef","Mostaganem"],
    "Pakistan": ["Karachi","Lahore","Islamabad","Faisalabad","Peshawar","Multan","Hyderabad","Quetta","Gujranwala","Sialkot","Bahawalpur","Sargodha","Sahiwal","Sukkur","Rahim Yar Khan","Gujrat"],
    "Iran": ["Tehran","Mashhad","Isfahan","Shiraz","Karaj","Tabriz","Qom","Ahvaz","Kermanshah","Urmia","Rasht","Zahedan","Hamadan","Yazd","Kerman","Arak"],
    "Australia": ["Sydney","Melbourne","Brisbane","Perth","Adelaide","Gold Coast","Canberra","Newcastle","Wollongong","Geelong","Hobart","Townsville","Cairns","Darwin","Ballarat","Bendigo","Toowoomba","Launceston","Mackay","Rockhampton"],
    "Canada": ["Toronto","Vancouver","Montreal","Calgary","Ottawa","Edmonton","Winnipeg","Quebec City","Hamilton","London","Kitchener","Halifax","Windsor","Oshawa","Saskatoon","Regina","Victoria","Sherbrooke","Trois-Rivières","Kelowna"],
    "United_Kingdom": ["London","Manchester","Birmingham","Liverpool","Edinburgh","Glasgow","Leeds","Bristol","Cardiff","Sheffield","Bradford","Nottingham","Newcastle","Stoke","Southampton","Derby","Portsmouth","Brighton","Plymouth","Leicester","Coventry","Belfast","Aberdeen","Dundee","Swansea","York","Norwich","Wolverhampton","Exeter","Swindon"],
}

# ============ 白名单安全关键词（英文全球通用） ============
EN_KW = [
    "lithium battery wholesaler {c}", "BESS supplier {c}", "solar battery store {c}",
    "energy storage system installer {c}", "battery pack manufacturer {c}",
    "lifepo4 battery {c}", "e-bike shop {c}", "electric scooter dealer {c}",
    "off-grid solar store {c}", "inverter battery shop {c}", "powerwall installer {c}",
    "electric motorcycle dealer {c}", "battery export company {c}",
]

# ============ 本地语言关键词（全部是白名单命中词的组合） ============
LOCAL_KW = {
    "Germany": ["Batteriehandel {c}", "Photovoltaik Speicher {c}", "E-Bike Haendler {c}", "Solar Speicher {c}"],
    "France": ["magasin velo electrique {c}", "installateur batterie solaire {c}", "batterie lithium gros {c}"],
    "Spain": ["tienda baterias litio {c}", "almacen energia solar {c}", "taller motos electricas {c}"],
    "Italy": ["vendita batterie litio {c}", "negozi ebike {c}", "impianti di accumulo {c}"],
    "Russia": ["магазин аккумуляторов {c}", "литий ионные батареи {c}", "электровелосипед магазин {c}"],
    "Ukraine": ["магазин акумуляторів {c}", "літій іонні батареї {c}"],
    "Turkey": ["aku toptanci {c}", "lityum pil satis {c}", "elektrikli bisiklet magazasi {c}"],
    "Poland": ["sklep baterie litowe {c}", "magazyny energii {c}"],
    "Brazil": ["bateria de litio venda {c}", "loja bicicleta eletrica {c}"],
    "Mexico": ["baterias de litio venta {c}", "tienda bicicletas electricas {c}"],
    "Indonesia": ["toko baterai litium {c}", "jual sepeda listrik {c}"],
    "Thailand": ["ร้านขายแบตเตอรี่ลิเธียม {c}", "จักรยานไฟฟ้า {c}"],
    "Vietnam": ["cua hang pin lithium {c}", "xe dap dien {c}"],
    "Japan": ["リチウム電池 販売 {c}", "電動自転車 販売店 {c}"],
    "South_Korea": ["리튬배터리 판매 {c}", "전동킥보드 매장 {c}"],
    "India": ["lithium battery dealer {c}", "e-rickshaw battery {c}"],
    "UAE": ["متجر بطاريات ليثيوم {c}", "بيع بطاريات بالجملة {c}"],
    "Saudi_Arabia": ["متجر بطاريات ليثيوم {c}", "بيع بطاريات بالجملة {c}"],
    "Egypt": ["متجر بطاريات ليثيوم {c}", "بيع بطاريات بالجملة {c}"],
    "Israel": ["חנות סוללות ליתיום {c}"],
    "Netherlands": ["batterijen groothandel {c}", "e-bike winkel {c}"],
    "Belgium": ["batterijen groothandel {c}"],
    "Portugal": ["baterias de litio venda {c}", "loja bicicleta eletrica {c}"],
    "Greece": ["μπαταρίες λιθίου {c}"],
    "Sweden": ["batteri grossist {c}", "elcykel butik {c}"],
    "Norway": ["batteri engros {c}", "el-sykkel butikk {c}"],
    "Denmark": ["batteri engros {c}", "elcykel butik {c}"],
    "Czech": ["prodejce lithiovych baterii {c}"],
    "Romania": ["baterii litiu vanzare {c}"],
    "Hungary": ["lithium akkumulator arusitas {c}"],
}

def main():
    # 加载现有队列，去重
    try:
        with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
            queue = json.load(f)
    except Exception:
        queue = []
    existing = {q['url'] for q in queue}
    n0 = len(queue)

    added = 0
    for country, cities in NEW_CITIES.items():
        for city in cities:
            kws = EN_KW + LOCAL_KW.get(country, [])
            for tpl in kws:
                q = tpl.format(c=city)
                url = f"https://www.google.com/maps/search/{quote(q)}"
                if url in existing:
                    continue
                existing.add(url)
                queue.append({'country': country, 'city': city, 'query': q, 'url': url, 'status': 'pending'})
                added += 1

    # 追加写回（安全临时文件）
    tmp = QUEUE_FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(queue, f, ensure_ascii=False)
    os.replace(tmp, QUEUE_FILE)

    by = Counter(q['country'] for q in queue[n0:])
    print(f"原队列: {n0:,} → 新队列: {len(queue):,} (新增 {added:,} URL)")
    print("新增分布 Top 15:")
    for c, n in by.most_common(15):
        print(f"  {c:22s}: {n:>6,}")

if __name__ == '__main__':
    main()
