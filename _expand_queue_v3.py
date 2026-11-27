# -*- coding: utf-8 -*-
"""队列扩展器 v3 — 大规模补充中小城市 (1348城 -> 3500+城)
策略: 只靠加城市增长(关键词已饱和), 每城用 16 个最高产出核心词。
已存在的 URL 自动跳过; 已爬 URL 由爬虫 _done_urls.log 跳过。
只追加 _global_queue.json 中不存在的 URL, 不动已有数据。
"""
import json, os
from urllib.parse import quote
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
QUEUE_FILE = os.path.join(BASE, '_global_queue.json')

# ============ v3 新增城市 (真实中小城市/都会区, Google Maps 可识别) ============
V3_CITIES = {
    # ===== 美洲 =====
    "United_States": ["Stockton","Modesto","Oxnard","Moreno Valley","Fontana","Huntington Beach","Glendale AZ",
        "Santa Clarita","Garden Grove","Oceanside","Rancho Cucamonga","Ontario CA","Santa Ana","Riverside CA",
        "Chula Vista","Fort Lauderdale","Hialeah","St Petersburg","Laredo","Garland TX","Chandler AZ","Scottsdale",
        "Greensboro","Plano","Newark","Toledo","Lincoln NE","Durham NC","Gilbert AZ","Winston-Salem","North Las Vegas",
        "Chesapeake","Irving","Fremont","Baton Rouge","San Bernardino","Tacoma","Grand Rapids","Augusta GA",
        "Tallahassee","Rockford","Huntsville","Mobile","Worcester","Brownsville","Newport News","Tempe","Fort Wayne",
        "Alexandria VA","Jackson MS","Aurora CO","Lubbock","Montgomery","Shreveport","Duluth MN","Reno","Akron OH",
        "Yonkers","Macon","Little Rock","Port St Lucie","Springfield MO","Amarillo","Glendale","Bakersfield",
        "Columbia SC","Mesa AZ","Kansas City KS","Pomona","Escondido","Pasadena","Jersey City","Syracuse",
        "McAllen","Savannah","Paterson","Flint","Springfield MA","Bridgeport","Hampton","Peoria","Elk Grove",
        "Waco","Cedar Rapids","Albany","Elizabeth","Concord","Topeka","Allentown","Salem OR","Murfreesboro",
        "New Haven","Waterbury","Arlington TX","Beaumont","Pasadena TX","Provo","Lancaster","Freemont",
        "Naperville","Asheville","Gresham","Sunnyvale","Sterling Heights","Fayetteville","Miami Gardens",
        "Overland Park","Carrollton","Santa Clarita","Midland","Salinas","Clovis","McKinney","Costa Mesa",
        "Norman","Shreveport","Brockton","El Monte","West Valley City","Inglewood","Green Bay","Burbank","Elgin",
        "Rochester","Pueblo","Richmond CA","Las Cruces","Westminster","Odessa","San Angelo","Belleville",
        "Tyler","College Station","San Mateo","Norwalk","Athens GA","Charleston SC","Biloxi","Lancaster CA",
        "Middletown","Hagerstown","Muncie","Bowling Green","Longview","Meridian","Joplin","Jacksonville NC",
        "Fargo","Bismarck","Great Falls","Casper","Billings","Anchorage","Fairbanks","Sioux Falls","Sioux City",
        "La Crosse","Eau Claire","Greenville SC","Columbus GA","Dothan","Tifton","Dalton","Rome GA","Tupelo",
        "Texarkana","Monroe LA","Lake Charles","Gulfport","Hattiesburg","Jackson TN","Dyersburg","Cookeville"],
    "Canada": ["Barrie","Guelph","Kingston","Abbotsford","Sherbrooke","Trois-Rivieres","Saint John","Moncton",
        "Fredericton","Charlottetown","St Catharines","Kamloops","Nanaimo","Red Deer","Lethbridge","Prince George",
        "Thunder Bay","Brantford","Sarnia","Sault Ste Marie","Grande Prairie","Medicine Hat","Chilliwack","Drummondville"],
    "Mexico": ["Mexicali","Hermosillo","Culiacan","Mazatlan","Cancun","Acapulco","Veracruz","Oaxaca","Pachuca",
        "Tapachula","Nuevo Laredo","Ciudad del Carmen","Poza Rica","Tepic","Campeche","Uruapan","Zacatecas",
        "Colima","Tlaquepaque","Irapuato","Guanajuato","Puebla","Tlaxcala","Tehuacan","Coatzacoalcos","Ciudad Victoria"],
    "Brazil": ["Belem","Manaus","Sao Luis","Macapa","Palmas","Rio Branco","Porto Velho","Boa Vista",
        "Campo Grande","Cuiaba","Anapolis","Varginha","Uberlandia","Juiz de Fora","Petropolis","Nova Friburgo",
        "Volta Redonda","Caxias do Sul","Pelotas","Rio Grande","Blumenau","Chapeco","Itajai","Joinville","Cascavel",
        "Ponta Grossa","Maringa","Londrina","Sorocaba","Osasco","Barueri","Santos","Guarulhos","Diadema",
        "Sao Vicente","Carapicuiba","Franca","Ribeirao Preto","Bauru","Presidente Prudente","Campo Largo",
        "Divinopolis","Betim","Contagem","Uberaba","Montes Claros","Vitoria da Conquista","Ilheus","Barcarena",
        "Maraba","Sinop","Criciuma","Jaragua do Sul","Santa Maria","Passo Fundo","Santa Cruz do Sul"],
    "Argentina": ["Rosario","Mendoza","La Plata","Mar del Plata","Salta","San Miguel de Tucuman","Tandil",
        "Bahia Blanca","Neuquen","Corrientes","Resistencia","Formosa","Posadas","San Salvador de Jujuy","Rio Cuarto",
        "Villa Maria","San Rafael","Trelew","Comodoro Rivadavia","Rio Gallegos","Viedma","Rafaela","Olavarria"],
    "Chile": ["Concepcion","Valparaiso","Temuco","Antofagasta","Iquique","Rancagua","Talca","Arica","Chillan",
        "La Serena","Osorno","Valdivia","Copiapo","Punta Arenas","Puerto Montt","Calama","Quilpue","Villa Alemana"],
    "Colombia": ["Medellin","Cali","Barranquilla","Cartagena","Cucuta","Pereira","Santa Marta","Ibague",
        "Bucaramanga","Manizales","Villavicencio","Neiva","Pasto","Monteria","Popayan","Valledupar","Sincelejo",
        "Armenia","Tunja","Florencia","Quibdo","Riohacha","San Andres","Yopal","Mocoa"],
    "Peru": ["Arequipa","Trujillo","Chiclayo","Piura","Iquitos","Cusco","Huancayo","Chimbote","Tacna",
        "Pucallpa","Juliaca","Ica","Cajamarca","Puno","Ayacucho","Huanuco","Puerto Maldonado","Tumbes","Huaral"],
    "Venezuela": ["Maracaibo","Valencia","Barquisimeto","Maracay","Ciudad Guayana","San Cristobal","Maturin",
        "Merida","Barcelona","Cumana","Puerto La Cruz","Cabimas","Punto Fijo","Ciudad Bolivar","Loa Teques"],
    "Ecuador": ["Guayaquil","Cuenca","Machala","Santo Domingo","Manta","Portoviejo","Ambato","Riobamba",
        "Quevedo","Loja","Ibarra","Babahoyo","Milagro","Latacunga","Tulcan","Esmeraldas"],
    "Bolivia": ["Santa Cruz de la Sierra","La Paz","Cochabamba","Sucre","Oruro","Tarija","Potosi","Sacaba",
        "Montero","Trinidad","Cobija","Riberalta","Yacuiba","Tiquipaya"],
    "Paraguay": ["Ciudad del Este","Encarnacion","San Lorenzo","Luque","Limpio","Capiata","Itaugua",
        "Pedro Juan Caballero","Caaguazu","Coronel Oviedo","Concepcion","Villarrica"],
    "Uruguay": ["Montevideo","Salto","Paysandu","Maldonado","Rivera","Las Piedras","Tacuarembo","Melo","Mercedes"],

    # ===== 欧洲 =====
    "Germany": ["Chemnitz","Oberhausen","Saarbrucken","Hamm","Ludwigsburg","Oldenburg","Osnabruck","Heidelberg",
        "Darmstadt","Solingen","Herne","Neuss","Regensburg","Ingolstadt","Wurzburg","Wolfsburg","Ulm","Heilbronn",
        "Pforzheim","Recklinghausen","Bottrop","Bremerhaven","Koblenz","Hagen","Bergisch Gladbach","Reutlingen",
        "Hildesheim","Moers","Siegen","Cottbus","Gutersloh","Witten","Kaiserslautern","Dessau","Trier","Konstanz",
        "Villingen","Passau","Leverkusen","Ratingen","Bielefeld","Jena","Marburg","Luneburg","Bayreuth","Gorlitz"],
    "France": ["Lorient","Quimper","Brive","Perpignan","Biarritz","Bayonne","Pau","Tarbes","Castres","Albi",
        "Rodez","Le Puy","Aurillac","Cahors","Montauban","Agen","Dax","Blois","Bourges","Nevers","Auxerre",
        "Sens","Troyes","Chaumont","Epinal","Colmar","Mulhouse","Besancon","Lons","Chambery","Gap","Grasse",
        "Cannes","Antibes","Menton","Ajaccio","Bastia","Fort-de-France","Pointe-a-Pitre","Saint-Denis Reunion"],
    "United_Kingdom": ["Sunderland","Preston","Reading","Luton","Derby","Kingston upon Hull","Portsmouth",
        "Wolverhampton","Bolton","Blackpool","Middlesbrough","Milton Keynes","Northampton","Ipswich","Swansea",
        "Bournemouth","Peterborough","Stockport","Huddersfield","St Helens","Hartlepool","Halifax","Doncaster",
        "Barnsley","Rochdale","Wigan","Worthing","Eastbourne","Torquay","Exeter","Plymouth","Lincoln","Chester",
        "Shrewsbury","Hereford","Gloucester","Bath","Oxford","Cambridge","Ipswich","Colchester","Southend",
        "Maidstone","Gillingham","Woking","Guildford","Lancaster","Carlisle","Bangor NI","Derry","Inverness","Dumfries"],
    "Italy": ["Bergamo","Brescia","Verona","Vicenza","Padua","Venice","Treviso","Udine","Bolzano","Trento",
        "Piacenza","Cremona","Mantua","Pavia","Varese","Como","Monza","Bergamo","Alessandria","Novara",
        "Ancona","Pescara","Terni","Foligno","Siracusa","Ragusa","Trapani","Agrigento","Cosenza","Catanzaro",
        "Reggio Calabria","Lecce","Brindisi","Taranto","Foggia","Aosta","La Spezia","Lucca","Pisa","Arezzo",
        "Siena","Teramo","Campobasso","Caserta","Benevento","Avellino","Potenza","Matera","Nuoro","Oristano"],
    "Spain": ["Valladolid","Pamplona","Vitoria","Bilbao","San Sebastian","Santander","Oviedo","Gijon",
        "Logrono","Burgos","Salamanca","Segovia","Zamora","Leon","Huesca","Teruel","Castellon","Alicante",
        "Murcia","Albacete","Ciudad Real","Toledo","Caceres","Badajoz","Huelva","Jaen","Granada","Almeria",
        "Pamplona","Girona","Figueres","Manresa","Vic","Reus","Lleida","Huesca","Aviles","Ferrol","Santiago de Compostela",
        "Pontevedra","Ourense","Merida","Lugo","Cordoba","Ceuta","Melilla","Mahón","Ibiza","San Cristobal de La Laguna"],
    "Netherlands": ["Almere","Breda","Nijmegen","Arnhem","Haarlem","Leiden","Delft","Dordrecht","Haarlemmermeer",
        "Zwolle","Amersfoort","Enschede","Apeldoorn","Leeuwarden","Maastricht","Sittard","Den Bosch","Venlo"],
    "Belgium": ["Leuven","Mechelen","Kortrijk","Hasselt","Ostend","Bruges","Namur","Charleroi","Verviers",
        "Antwerp","Ghent","Genk","Roeselare","Sint-Niklaas","Tournai","Mons","Arlon"],
    "Switzerland": ["Winterthur","Luzern","St Gallen","Lugano","Biel","Thun","Bellinzona","Fribourg","Schaffhausen",
        "Chur","Zug","Yverdon","Neuchatel","Sion","Montreux","Locarno","Uster"],
    "Austria": ["Linz","Salzburg","Innsbruck","Klagenfurt","Villach","Wels","Dornbirn","Bregenz","Wolfsberg",
        "Leoben","Kapfenberg","Krems","Steyr","Traun","Amstetten","Modling"],
    "Sweden": ["Vasteras","Linkoping","Orebro","Helsingborg","Jonkoping","Norrkoping","Lund","Borås","Halmstad",
        "Sodertalje","Eskilstuna","Vaxjo","Kalmar","Karlstad","Karlskrona","Sundsvall","Umea","Lulea","Skelleftea"],
    "Norway": ["Trondheim","Stavanger","Kristiansand","Tromso","Sandnes","Bodo","Asker","Drammen","Sarpsborg",
        "Skien","Haugesund","Alesund","Fredrikstad","Moss","Tonsberg","Lillehammer"],
    "Denmark": ["Odense","Aalborg","Esbjerg","Randers","Kolding","Horsens","Vejle","Roskilde","Herning",
        "Helsingor","Naestved","Hillerod","Sonderborg","Holstebro"],
    "Finland": ["Tampere","Turku","Oulu","Jyväskylä","Lahti","Kuopio","Pori","Joensuu","Lappeenranta",
        "Hämeenlinna","Vaasa","Kotka","Mikkeli","Rovaniemi","Salon"],
    "Poland": ["Lodz","Gdynia","Bydgoszcz","Bialystok","Radom","Czestochowa","Sosnowiec","Gliwice","Zabrze",
        "Olsztyn","Rybnik","Tychy","Elblag","Dabrowa Gornicza","Wałbrzych","Wloclawek","Wloclavek","Tarnow",
        "Chorzow","Koszalin","Legnica","Kalisz","Bełchatow","Konin","Piotrkow","Slupsk","Ostrowiec","Gniezno"],
    "Portugal": ["Vila Nova de Gaia","Braga","Coimbra","Setubal","Funchal","Aveiro","Faro","Leiria","Viseu",
        "Ponta Delgada","Portimao","Viana do Castelo","Beja","Castelo Branco","Braganca","Evora","Guimaraes"],
    "Greece": ["Patras","Heraklion","Larissa","Volos","Ioannina","Serres","Chania","Agrinio","Xanthi",
        "Kavala","Trikala","Chalcis","Serres","Alexandroupoli","Katerini","Lamia","Kozani","Rethymno"],
    "Ireland": ["Dublin","Cork","Limerick","Galway","Waterford","Drogheda","Dundalk","Swords","Bray",
        "Kilkenny","Tralee","Ennis","Carlow","Athlone","Sligo","Mullingar","Letterkenny","Tullamore"],
    "Czech": ["Olomouc","Liberec","Ceske Budejovice","Hradec Kralove","Usti nad Labem","Pardubice","Zlin",
        "Karvina","Havirov","Kladno","Opava","Frýdek-Mistek","Karlovy Vary","Jihlava","Teplice","Decin"],
    "Hungary": ["Szeged","Miskolc","Pecs","Gyor","Nyiregyhaza","Kecskemet","Székesfehervar","Szombathely",
        "Sopron","Veszprem","Zalaegerszeg","Eger","Nagykanizsa","Tatabanya","Hodmezovasarhely","Dunaujvaros"],
    "Romania": ["Craiova","Galati","Sibiu","Pitesti","Arad","Bacau","Ploiesti","Braila","Oradea","Targu Mures",
        "Baia Mare","Buzau","Botosani","Suceava","Ramnicu Valcea","Piatra Neamt","Satu Mare","Targoviste","Focsani"],
    "Bulgaria": ["Varna","Burgas","Ruse","Stara Zagora","Pleven","Sliven","Dobrich","Pazardzhik","Shumen",
        "Veliko Tarnovo","Haskovo","Yambol","Blagoevgrad","Gabrovo","Asenovgrad","Vratsa"],
    "Croatia": ["Split","Rijeka","Osijek","Zadar","Slavonski Brod","Karlovac","Pula","Sisak","Velika Gorica",
        "Dubrovnik","Vinkovci","Varazdin","Sibenik","Sisak","Cakovec"],
    "Serbia": ["Novi Sad","Nis","Kragujevac","Subotica","Zrenjanin","Cacak","Uzice","Smederevo","Leskovac",
        "Valjevo","Krusevac","Pancevo","Sabac","Vranje"],
    "Slovakia": ["Kosice","Presov","Zilina","Nitra","Banska Bystrica","Trnava","Martin","Trencin","Prievidza",
        "Piestany","Nove Zamky","Levice","Komarno","Poprad"],
    "Slovenia": ["Maribor","Celje","Kranj","Novo Mesto","Koper","Velenje","Ptuj","Trbovlje","Kamnik","Sempeter"],
    "Ukraine": ["Dnipro","Zaporizhzhia","Vinnytsia","Poltava","Zhytomyr","Chernihiv","Khmelnytskyi","Ternopil",
        "Cherkasy","Sumy","Rivne","Ivano-Frankivsk","Lutsk","Kropyvnytskyi","Uzhhorod","Kramatorsk","Mariupol","Mykolaiv"],
    "Belarus": ["Gomel","Mogilev","Vitebsk","Grodno","Brest","Bobruisk","Baranovichi","Pinsk","Orsha",
        "Novopolotsk","Mozyr","Soligorsk","Lida","Borisov","Mazyr"],
    "Russia": ["Vladivostok","Irkutsk","Khabarovsk","Novokuznetsk","Kemerovo","Ulyanovsk","Izhevsk","Yaroslavl",
        "Tomsk","Orenburg","Novokuybyshevsk","Naberezhnye Chelny","Astrakhan","Surgut","Nizhnevartovsk","Kostroma",
        "Tula","Tambov","Stavropol","Ulan-Ude","Chita","Blagoveshchensk","Komsomolsk","Magadan","Yuzhno-Sakhalinsk",
        "Petropavlovsk-Kamchatsky","Murmansk","Severodvinsk","Veliky Novgorod","Pskov","Smolensk","Tver",
        "Kaluga","Bryansk","Kursk","Orel","Belgorod","Ryazan","Penza","Saransk","Cheboksary","Yoshkar-Ola",
        "Magnitogorsk","Nizhny Tagil","Kamensk-Uralsky","Orsk","Engels","Balakovo","Sterlitamak","Salavat",
        "Bratsk","Angarsk","Yakutsk","Krasnoyarsk","Barnaul","Omsk","Tyumen","Kurgan","Chelyabinsk","Magnitogorsk"],

    # ===== 亚洲 =====
    "Japan": ["Sapporo","Hakodate","Asahikawa","Sendai","Morioka","Akita","Yamagata","Fukushima","Mito",
        "Utsunomiya","Takasaki","Saitama","Kawasaki","Yokohama","Chiba","Funabashi","Matsudo","Niigata",
        "Toyama","Kanazawa","Fukui","Kofu","Nagano","Shizuoka","Hamamatsu","Toyohashi","Okazaki","Gifu",
        "Nagoya","Yokkaichi","Otsu","Hikone","Wakayama","Nara","Kobe","Himeji","Amagasaki","Sakai","Tottori",
        "Matsue","Okayama","Kurashiki","Hiroshima","Fukuyama","Matsuyama","Takamatsu","Tokushima","Kochi",
        "Kitakyushu","Fukuoka","Kurume","Nagasaki","Sasebo","Oita","Miyazaki","Kagoshima","Naha","Okinawa"],
    "South_Korea": ["Incheon","Suwon","Goyang","Yongin","Changwon","Seongnam","Bucheon","Cheongju","Ansan",
        "Jeonju","Pohang","Ulsan","Daejeon","Gimhae","Gwangmyeong","Jeju","Mokpo","Gyeongju","Suncheon","Gunsan",
        "Chuncheon","Wonju","Yeosu","Tongyeong","Masan","Jinju","Iksan","Pyeongtaek","Osan"],
    "India": ["Surat","Nagpur","Indore","Bhopal","Visakhapatnam","Patna","Vadodara","Ghaziabad","Ludhiana",
        "Agra","Nashik","Ranchi","Coimbatore","Kochi","Thiruvananthapuram","Guwahati","Bhubaneswar","Jodhpur",
        "Raipur","Kota","Madurai","Mysore","Gwalior","Jabalpur","Chandigarh","Amritsar","Bareilly","Moradabad",
        "Gorakhpur","Aligarh","Jalandhar","Ajmer","Kolhapur","Guntur","Warangal","Mangalore","Hubli","Belgaum",
        "Dhanbad","Asansol","Siliguri","Dehradun","Jammu","Srinagar","Shimla","Panaji","Gandhinagar","Aurangabad",
        "Solapur","Nanded","Ujjain","Udaipur","Tiruchirappalli","Salem","Tirunelveli","Erode","Vellore","Nellore",
        "Kakinada","Rajahmundry","Bilaspur","Udaipur","Rohtak","Hisar","Karnal","Ambala","Patiala","Bathinda",
        "Meerut","Saharanpur","Loni","Firozabad","Bhiwani","Mathura","Buhor","Muzaffarpur","Darbhanga","Bhagalpur"],
    "Pakistan": ["Faisalabad","Peshawar","Multan","Hyderabad","Rawalpindi","Quetta","Gujranwala","Sialkot",
        "Bahawalpur","Sargodha","Sukkur","Jhang","Sheikhupura","Gujrat","Sahiwal","Rahim Yar Khan","Mardan",
        "Kasur","Mingora","Larkana","Nawabshah","Sibi","Muzaffargarh","Okara","Wah"],
    "Bangladesh": ["Chittagong","Khulna","Rajshahi","Sylhet","Barisal","Rangpur","Comilla","Narayanganj",
        "Gazipur","Mymensingh","Dinajpur","Jessore","Tangail","Bogra","Narsingdi","Brahmanbaria"],
    "Indonesia": ["Semarang","Makassar","Palembang","Tangerang","Depok","Bekasi","Bogor","Batam","Pekanbaru",
        "Yogyakarta","Malang","Denpasar","Balikpapan","Pontianak","Manado","Cimahi","Jambi","Bandar Lampung",
        "Padang","Surakarta","Mataram","Kupang","Samarinda","Banjarmasin","Lhokseumawe","Tegal","Cirebon","Sukabumi",
        "Tasikmalaya","Purwokerto","Salatiga","Ambon","Jayapura","Sorong","Manokwari"],
    "Thailand": ["Nonthaburi","Nakhon Ratchasima","Chiang Mai","Hat Yai","Udon Thani","Khon Kaen","Surat Thani",
        "Songkhla","Nakhon Si Thammarat","Rayong","Phitsanulok","Chiang Rai","Pattaya","Ubon Ratchathani",
        "Nakhon Sawan","Mahasarakham","Ratchaburi","Lampang","Chonburi","Trang","Phuket","Krabi","Loei","Nan"],
    "Vietnam": ["Hai Phong","Da Nang","Can Tho","Bien Hoa","Nha Trang","Quy Nhon","Hue","Vung Tau","Thai Nguyen",
        "Nam Dinh","Vinh","Da Lat","Buon Ma Thuot","Thanh Hoa","Ha Long","Hai Duong","Bac Ninh","My Tho",
        "Rach Gia","Long Xuyen","Pleiku","Tuy Hoa","Cam Ranh","Soc Trang","Bac Lieu","Ca Mau"],
    "Malaysia": ["Johor Bahru","Ipoh","Shah Alam","Petaling Jaya","Kuching","Kota Kinabalu","Malacca","Kuantan",
        "Alor Setar","Kuala Terengganu","Kota Bharu","Seremban","Sibu","Miri","Sungai Petani","Kulim","Taiping",
        "Sandakan","Tawau","Batu Pahat","Bintulu","Teluk Intan"],
    "Philippines": ["Davao","Cebu","Zamboanga","Bacolod","Cagayan de Oro","Iloilo","Angeles","Baguio",
        "Dagupan","Legazpi","Butuan","Iligan","Tacloban","Dasmariñas","General Santos","Olongapo","Bacolod",
        "Naga","Puerto Princesa","Tagbilaran","Roxas","Pagadian","Tuguegarao","Lucena","Koronadal"],
    "Myanmar": ["Mandalay","Naypyidaw","Bago","Mawlamyine","Pathein","Taunggyi","Monywa","Myitkyina","Sittwe",
        "Pyin Oo Lwin","Dawei","Hpa-An","Lashio"],
    "Cambodia": ["Siem Reap","Battambang","Sihanoukville","Kampot","Poipet","Kampong Cham","Takeo","Pursat"],
    "Laos": ["Luang Prabang","Pakse","Savannakhet","Thakhek","Muang Xay","Vang Vieng","Champasak"],
    "Nepal": ["Lalitpur","Bhaktapur","Pokhara","Biratnagar","Bharatpur","Janakpur","Butwal","Hetauda","Dharan"],
    "Sri_Lanka": ["Kandy","Galle","Jaffna","Negombo","Trincomalee","Batticaloa","Anuradhapura","Matara",
        "Ratnapura","Badulla","Kurunegala","Hambantota"],
    "Taiwan": ["Kaohsiung","Taichung","Tainan","Hsinchu","Keelung","Chiayi","Hualien","Changhua","Yilan",
        "Pingtung","Taoyuan","Zhongli"],
    "Mongolia": ["Darkhan","Erdenet","Choibalsan","Mörön","Khovd"],

    # ===== 中东 =====
    "UAE": ["Sharjah","Al Ain","Ajman","Ras Al Khaimah","Fujairah","Umm Al Quwain","Khor Fakkan","Dibba"],
    "Saudi_Arabia": ["Jeddah","Mecca","Medina","Dammam","Khobar","Tabuk","Buraidah","Abha","Jubail","Hail",
        "Najran","Yanbu","Jizan","Khamis Mushait","Hofuf","Taif","Arar","Baha","Qurayyat","Rafha"],
    "Turkey": ["Adana","Gaziantep","Konya","Mersin","Kayseri","Eskisehir","Samsun","Diyarbakir","Antalya",
        "Denizli","Sanliurfa","Kahramanmaras","Erzurum","Malatya","Trabzon","Van","Kocaeli","Balikesir","Aydin",
        "Manisa","Sakarya","Tekirdag","Afyon","Isparta","Ordu","Samsun","Hatay","Adapazari","Duzce","Corlu",
        "Osmaniye","Kirsehir","Aksaray","Usak","Edirne","Kilis","Mardin","Batman","Elazig","Sivas","Rize"],
    "Iran": ["Mashhad","Isfahan","Karaj","Tabriz","Shiraz","Qom","Ahvaz","Kermanshah","Urmia","Rasht","Zahedan",
        "Kerman","Yazd","Hamadan","Arak","Bandar Abbas","Ardabil","Zanjan","Sanandaj","Qazvin","Khorramabad","Gorgan"],
    "Iraq": ["Basra","Mosul","Erbil","Kirkuk","Sulaymaniyah","Najaf","Karbala","Nasiriyah","Kut","Ramadi",
        "Fallujah","Duhok","Zakho","Diwaniyah","Amara","Tikrit"],
    "Israel": ["Haifa","Rishon LeZion","Petah Tikva","Ashdod","Netanya","Beersheba","Bnei Brak","Holon",
        "Ramat Gan","Bat Yam","Ashkelon","Herzliya","Kfar Saba","Nahariya","Lod","Acre","Tiberias","Eilat"],
    "Jordan": ["Zarqa","Irbid","Aqaba","Madaba","As-Salt","Jerash","Karak","Mafraq","Ma'an"],
    "Lebanon": ["Tripoli","Sidon","Tyre","Jounieh","Zahlé","Byblos","Baalbek","Nabatieh","Batroun"],
    "Kuwait": ["Hawalli","Salmiya","Farwaniya","Jahra","Mangaf","Fahaheel","Ahmadi"],
    "Qatar": ["Al Rayyan","Al Wakrah","Al Khor","Mesaieed","Dukhan","Al Shamal"],
    "Bahrain": ["Muharraq","Riffa","Sitra","Isa Town","Hamad Town"],
    "Oman": ["Salalah","Sohar","Nizwa","Sur","Ibri","Barka","Khasab"],
    "Yemen": ["Aden","Taiz","Hodeidah","Mukalla","Ibb","Dhamar","Zinjibar"],
    "Afghanistan": ["Kabul","Kandahar","Herat","Mazar-i-Sharif","Jalalabad","Kunduz","Taloqan","Puli Khumri"],

    # ===== 非洲 =====
    "Egypt": ["Alexandria","Giza","Mansoura","Tanta","Asyut","Ismailia","Fayoum","Zagazig","Aswan","Luxor",
        "Port Said","Suez","Damietta","Damanhur","Minya","Beni Suef","Sohag","Qena","Hurghada","Sharm El Sheikh"],
    "South_Africa": ["Cape Town","Durban","Pretoria","Port Elizabeth","Bloemfontein","Polokwane","Nelspruit",
        "Kimberley","Rustenburg","East London","Pietermaritzburg","George","Mthatha","Upington","Cape Coast"],
    "Nigeria": ["Ibadan","Kano","Benin City","Port Harcourt","Enugu","Zaria","Jos","Ilorin","Aba","Onitsha",
        "Kaduna","Abeokuta","Maiduguri","Warri","Owerri","Sokoto","Calabar","Uyo","Akure","Ado-Ekiti","Bauchi"],
    "Kenya": ["Mombasa","Nakuru","Eldoret","Kisumu","Thika","Malindi","Kitale","Naivasha","Nyeri","Machakos",
        "Kakamega","Garissa","Meru","Kericho"],
    "Ghana": ["Kumasi","Tamale","Takoradi","Tema","Cape Coast","Ho","Sunyani","Koforidua","Wa","Bolgatanga"],
    "Tanzania": ["Mwanza","Arusha","Dodoma","Mbeya","Morogoro","Tanga","Zanzibar","Kigoma","Iringa","Tabora"],
    "Ethiopia": ["Addis Ababa","Dire Dawa","Mekelle","Gondar","Hawassa","Bahir Dar","Adama","Jimma","Harar"],
    "Morocco": ["Casablanca","Rabat","Marrakech","Fes","Tangier","Agadir","Meknes","Oujda","Kenitra","Tetouan",
        "Safi","Nador","Khouribga","El Jadida","Beni Mellal","Laayoune","Essaouira","Ksar el-Kebir"],
    "Algeria": ["Oran","Constantine","Annaba","Blida","Setif","Batna","Djelfa","Sidi Bel Abbès","Biskra",
        "Tlemcen","Bejaia","Tizi Ouzou","Ghardaia","Skikda","Mostaganem","Tiaret","El Oued"],
    "Tunisia": ["Sfax","Sousse","Bizerte","Gabes","Nabeul","Kairouan","Hammamet","Monastir","Gafsa","Medenine"],
    "Libya": ["Benghazi","Misrata","Tripoli","Bayda","Zawiya","Zliten","Tobruk","Sabha","Sirte"],
    "Zimbabwe": ["Bulawayo","Chitungwiza","Mutare","Gweru","Harare","Kadoma","Kwekwe","Masvingo"],
    "Angola": ["Luanda","Huambo","Lobito","Benguela","Cabinda","Malanje","Namibe"],
    "Mozambique": ["Matola","Beira","Nampula","Chimoio","Nacala","Quelimane","Tete","Pemba","Lichinga"],
    "Senegal": ["Dakar","Touba","Thiès","Rufisque","Saint-Louis","Ziguinchor","Kaolack","Mbour"],
    "Cameroon": ["Douala","Yaoundé","Garoua","Bamenda","Maroua","Bafoussam","Bertoua","Limbé"],
    "Uganda": ["Kampala","Gulu","Lira","Mbarara","Jinja","Mbale","Entebbe","Fort Portal"],
    "Mali": ["Bamako","Sikasso","Mopti","Timbuktu","Segou","Kayes"],
    "Ivory_Coast": ["Abidjan","Bouaké","Yamoussoukro","San-Pédro","Daloa","Korhogo","Man"],
    "Burkina_Faso": ["Ouagadougou","Bobo-Dioulasso","Koudougou","Ouahigouya","Banfora"],
    "Niger": ["Niamey","Zinder","Maradi","Agadez","Tahoua"],
    "Rwanda": ["Kigali","Butare","Gisenyi","Ruhengeri"],
    "Madagascar": ["Antananarivo","Toamasina","Antsirabe","Mahajanga","Fianarantsoa","Toliara"],
    "Zambia": ["Lusaka","Ndola","Kitwe","Kabwe","Livingstone","Mufulira","Chingola"],
    "Malawi": ["Lilongwe","Blantyre","Mzuzu","Zomba"],
    "Botswana": ["Gaborone","Francistown","Maun","Molepolole"],
    "Mauritius": ["Port Louis","Beau Bassin","Vacoas","Quatre Bornes"],
    "Namibia": ["Windhoek","Walvis Bay","Swakopmund","Oshakati"],
    "Benin": ["Cotonou","Porto-Novo","Parakou","Djougou"],
    "Togo": ["Lomé","Sokodé","Kara","Kpalimé"],
    "Guinea": ["Conakry","Nzérékoré","Kankan","Kindia"],
    "Sierra_Leone": ["Freetown","Bo","Kenema","Makeni"],
    "Liberia": ["Monrovia","Ganta","Buchanan","Gbarnga"],
    "Chad": ["N'Djamena","Moundou","Sarh","Abéché"],
    "Central_African_Republic": ["Bangui","Bimbo","Berbérati"],
    "Congo": ["Brazzaville","Pointe-Noire","Dolisie"],
    "DR_Congo": ["Kinshasa","Lubumbashi","Goma","Mbuji-Mayi","Kisangani","Bukavu"],
    "Sudan": ["Khartoum","Omdurman","Port Sudan","Kassala","El Obeid"],
    "South_Sudan": ["Juba","Wau","Malakal"],
    "Somalia": ["Mogadishu","Hargeisa","Bosaso","Galkayo"],
    "Djibouti": ["Djibouti City","Ali Sabieh","Tadjourah"],
    "Eritrea": ["Asmara","Massawa","Keren"],
    "Gabon": ["Libreville","Port-Gentil","Franceville"],
    "Equatorial_Guinea": ["Malabo","Bata","Ebebiyín"],
    "Cape_Verde": ["Praia","Mindelo","Santa Maria"],
    "Reunion": ["Saint-Denis","Saint-Paul","Saint-Pierre"],
    "New_Zealand": ["Auckland","Christchurch","Wellington","Hamilton","Tauranga","Dunedin","Palmerston North",
        "Napier","Rotorua","New Plymouth","Whangarei","Nelson","Invercargill"],
    "Australia": ["Melbourne","Brisbane","Perth","Adelaide","Gold Coast","Canberra","Newcastle","Wollongong",
        "Geelong","Hobart","Townsville","Cairns","Darwin","Ballarat","Bendigo","Toowoomba","Launceston","Mackay",
        "Rockhampton","Bundaberg","Sunshine Coast","Albury","Wagga Wagga","Mildura","Caloundra","Gladstone","Geraldton"],
    "Fiji": ["Suva","Lautoka","Nadi","Labasa"],
    "Papua_New_Guinea": ["Port Moresby","Lae","Madang","Mt Hagen"],
}

# ============ v3 高产出核心关键词 (每城 16 个, 白名单安全) ============
V3_KEYWORDS = [
    "lithium battery {c}", "battery supplier {c}", "solar battery {c}",
    "energy storage {c}", "e-bike shop {c}", "electric scooter dealer {c}",
    "battery wholesale {c}", "solar panel supplier {c}", "inverter battery {c}",
    "EV battery {c}", "lifepo4 battery {c}", "battery distributor {c}",
    "electric vehicle dealer {c}", "solar energy company {c}", "powerwall installer {c}",
    "battery importer {c}",
]
# 高产出本地语言补充 (仅对这些国家)
V3_LOCAL = {
    "Germany": ["Batteriehandel {c}", "Solar Speicher {c}", "E-Bike Haendler {c}"],
    "France": ["magasin batterie solaire {c}", "velo electrique magasin {c}"],
    "Spain": ["tienda baterias litio {c}", "placas solares {c}"],
    "Italy": ["batterie litio negozio {c}", "negozio ebike {c}"],
    "Portugal": ["loja baterias litio {c}", "placas solares {c}"],
    "Russia": ["магазин аккумуляторов {c}", "литиевые батареи {c}", "солнечные батареи {c}"],
    "Turkey": ["lityum pil {c}", "aku toptanci {c}", "gunes paneli {c}"],
    "Poland": ["sklep baterie litowe {c}", "magazyn energii {c}"],
    "Brazil": ["bateria de litio {c}", "placa solar {c}", "loja bicicleta eletrica {c}"],
    "Mexico": ["baterias de litio {c}", "panel solar {c}"],
    "Arabic": ["بطارية ليثيوم {c}", "بطاريات بالجملة {c}", "طاقة شمسية {c}"],
    "Japan": ["リチウム電池 {c}", "太陽光発電 {c}"],
    "South_Korea": ["리튬배터리 {c}", "태양광 {c}"],
    "India": ["lithium battery dealer {c}", "solar panel shop {c}"],
    "Indonesia": ["toko baterai litium {c}", "panel surya {c}"],
    "Thailand": ["แบตเตอรี่ลิเธียม {c}", "แผงโซล่าเซลล์ {c}"],
    "Vietnam": ["pin lithium {c}", "pin nang luong mat troi {c}"],
}
ARABIC_COUNTRIES = {"UAE","Saudi_Arabia","Egypt","Iraq","Jordan","Lebanon","Kuwait","Qatar",
                   "Bahrain","Oman","Yemen","Libya","Tunisia","Algeria","Morocco","Sudan"}

def main():
    try:
        with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
            queue = json.load(f)
    except Exception:
        queue = []
    existing = {q['url'] for q in queue}
    n0 = len(queue)

    added_cities = set()
    added = 0
    for country, cities in V3_CITIES.items():
        kws = list(V3_KEYWORDS)
        if country in V3_LOCAL:
            kws += V3_LOCAL[country]
        if country in ARABIC_COUNTRIES:
            kws += V3_LOCAL["Arabic"]
        for city in cities:
            for tpl in kws:
                q = tpl.format(c=city)
                url = f"https://www.google.com/maps/search/{quote(q)}"
                if url in existing:
                    continue
                existing.add(url)
                queue.append({'country': country, 'city': city, 'query': q, 'url': url, 'status': 'pending'})
                added += 1
                added_cities.add((country, city))

    tmp = QUEUE_FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(queue, f, ensure_ascii=False)
    os.replace(tmp, QUEUE_FILE)

    print(f"原队列: {n0:,} -> 新队列: {len(queue):,} (新增 {added:,} URL)")
    print(f"新增城市(国家,城市)组合: {len(added_cities):,}")
    byc = Counter(c for c, _ in added_cities)
    print("新增城市数 Top 25 国家:")
    for c, n in byc.most_common(25):
        print(f"  {c:22s}: +{n} 城")
    total_city = set((q['country'], q['city']) for q in queue)
    print(f"\n队列总城市组合: {len(total_city):,} | 总国家: {len(set(q['country'] for q in queue))}")

if __name__ == '__main__':
    main()
