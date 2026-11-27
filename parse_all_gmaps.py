# -*- coding: utf-8 -*-
"""
解析 GMaps 32 城市地毯搜索数据 + 合并旧 CSV + 去重
生成最终大表: 全球电动车企业_地毯式完整版.csv
"""
import csv
import re
import os

os.chdir(r'.')

# ========== 配置 ==========
COUNTRY_MAP = {
    "New York": "USA", "Los Angeles": "USA", "Chicago": "USA",
    "Houston": "USA", "Miami": "USA", "Seattle": "USA",
    "San Francisco": "USA", "Boston": "USA", "Washington DC": "USA",
    "Dallas": "USA", "Atlanta": "USA", "Denver": "USA",
    "Phoenix": "USA", "Austin": "USA", "Philadelphia": "USA",
    "Portland": "USA", "Orlando": "USA", "Minneapolis": "USA",
    "Detroit": "USA", "San Diego": "USA", "San Jose": "USA",
    "Charlotte": "USA",
    "London": "UK", "Paris": "France", "Berlin": "Germany",
    "Manchester": "UK", "Amsterdam": "Netherlands", "Madrid": "Spain",
    "Milan": "Italy", "Rome": "Italy", "Brussels": "Belgium",
    "Athens": "Greece", "Warsaw": "Poland", "Lisbon": "Portugal",
    "Tokyo": "Japan", "Osaka": "Japan", "Sydney": "Australia",
    "Melbourne": "Australia", "Hong Kong": "Hong Kong",
    "Toronto": "Canada", "Dubai": "UAE", "Singapore": "Singapore",
    "Seoul": "South Korea", "Bangkok": "Thailand", "Doha": "Qatar",
    "Sao Paulo": "Brazil", "Rio de Janeiro": "Brazil",
    "Mexico City": "Mexico", "Cairo": "Egypt",
    "Johannesburg": "South Africa", "Nairobi": "Kenya",
    "Istanbul": "Turkey", "Mumbai": "India", "Buenos Aires": "Argentina",
}

# 中国品牌过滤（要排除的竞争对手）
CHINA_BRANDS = [
    "雅迪", "爱玛", "台铃", "绿源", "小刀", "小牛", "飞鸽", "凤凰", "永久",
    "Yadea", "Aima", "Tailg", "Luyuan", "Xiaoniu", "Xiaodao", "Feige", "Fenghuang", "Yongjiu",
    "Hengqin", "永久", "Giant",  # Giant 有争议，但 Giant Taiwan 不是大陆品牌...保留
]

# ========== 城市原始数据 ==========
# 格式: 每个城市是一个字符串列表，每个元素是商家的多行文本块

from gmaps_raw_data import CITY_DATA as _EXTRA_CITY_DATA

# 第一批 5 城硬编码（已验证）
CITY_DATA = {

"New York": """LAST MILE NYC
LAST MILE NYC
4.8(130)
电动自行车店 ·  · 651 W 27th St
已结束营业 · 开始营业时间：11:00 · (917) 261-5031

Bicycles NYC
Bicycles NYC
4.6(563)
自行车商店 ·  · 1400 3rd Ave
已结束营业 · 开始营业时间：09:00 · (212) 794-2929

Fancy Apple Bike & Scooter Rentals and Tours at Central Park
4.8(3,603)
自行车租赁服务 ·  · 870 7th Ave
正在营业 · 结束营业时间：22:00 · (917) 720-8850

Astra Bike Rental- NYC - Midtown
4.9(702)
自行车租赁服务 · 205 W 38th St
正在营业 · 结束营业时间：20:00 · (917) 838-9824

Fly E-Bike Columbus Ave
4.7(100)
自行车商店 · 913 Columbus Ave
已结束营业 · 开始营业时间：10:00 · (347) 944-4883

Access Bike, eBike & eScooter Rentals NYC & Parts and Repairs
5.0(110)
自行车租赁服务 · 307 W 38th St #8
正在营业 · 结束营业时间：23:00 · (646) 382-0514

Fly E-Bike 2nd Ave Manhattan
4.3(65)
自行车商店 · 2282 2nd Ave
已结束营业 · 开始营业时间：10:00 · (929) 346-8486

14TH STREET BIKE SHOP
4.4(85)
自行车商店 · 244 E 14th St
已结束营业 · 开始营业时间：10:00 · (347) 421-6873

NYC Bike & Scooter Shop
4.5(113)
自行车商店 ·  · 659 10th Ave
已结束营业 · 开始营业时间：10:00 · (646) 410-0219

Zoomo e-bikes
4.7(1,194)
自行车租赁服务 ·  · 252 W 38th St
已结束营业 · 开始营业时间：10:30 · (646) 418-1016

New York Bike Rentals & Central Park eBike rentals & Scooter Rental
5.0(832)
自行车租赁服务 ·  · 361 W 52nd St
正在营业 · 结束营业时间：22:00 · (212) 470-8862

Chas EBike- Sales and Repair Pro E Bike for Deliverie and Leisure
4.4(126)
自行车修理 · 330 E 53rd St
已结束营业 · 开始营业时间：10:00 · (954) 881-8853

Cycle Park NYC Bike Rental Scooter Rentals eBike and Tours at Central Park
5.0(3,658)
自行车租赁服务 ·  · 240 W 56th St
正在营业 · 结束营业时间：20:00 · (929) 483-7420

Fly E-Bike 6th Ave
4.4(15)
自行车商店 · 476 B 6th Ave
已结束营业 · 开始营业时间：10:00 · (347) 975-3691

Master Bike
4.7(363)
自行车商店 ·  · 265 W 72nd St
已结束营业 · 开始营业时间：10:30 · (212) 580-2355

Greenpath Electric Bikes
4.6(251)
自行车商店 ·  · 757 4th Ave
已结束营业 · 开始营业时间：12:00 · (718) 788-1181

Fly E-Bike West Harlem
4.7(74)
自行车商店 ·  · 1784 Amsterdam Ave
已结束营业 · 开始营业时间：10:30 · (929) 391-5757

Upway New York
4.4(38)
电动自行车店 · 140 Morgan Avenue
已结束营业 · 开始营业时间：09:00 · (516) 469-7562

Priority Bicycles
4.6(74)
自行车公司 · 174 Hudson Street
已结束营业 · 开始营业时间：09:00 · (917) 819-1665

Ai-Rides NYC PEV Sales and Service Center
4.9(142)
自行车商店 ·  · 1215 Spofford Ave Bldg 1A, Suite 1
已结束营业 · 开始营业时间：10:00 · (718) 775-5797

Off The Bridge
4.6(237)
自行车修理 ·  · 74 Canal St
已结束营业 · 开始营业时间：09:00 · (212) 775-8599

Trek Bicycle Upper East Side
4.8(447)
自行车商店 ·  · 1690 2nd Ave
已结束营业 · 开始营业时间：11:00 · (212) 722-2201

BikefixNYC
4.3(206)
自行车商店 ·  · 334 E 6th St
已结束营业 · 开始营业时间：12:00 · (347) 463-3876

Fly E-Bike Grand St Brooklyn
4.3(209)
自行车商店 ·  · 794 Grand St
已结束营业 · 开始营业时间：10:00 · (917) 660-9727""",

"Los Angeles": """Solé Bicycles
4.7(108)
自行车商店 · 1330 Main Street
已结束营业 · 开始营业时间：10:00 · (844) 336-7653

Upway Los Angeles
4.7(173)
电动自行车店 · 2400 Marine Avenue
已结束营业 · 开始营业时间：10:00 · (516) 469-7562

Just Ride L.A.
4.6(481)
自行车商店 ·  · 1626 S Hill St
已结束营业 · 开始营业时间：周二10:00 · (213) 745-6783

Dtla Bikes
4.0(313)
自行车商店 ·  · 425 S Broadway
已结束营业 · 开始营业时间：09:30 · (213) 533-8000

Trek Bicycle Beverly Hills
4.8(691)
自行车商店 ·  · 8330 Beverly Blvd
已结束营业 · 开始营业时间：周二11:00 · (323) 638-5786

EBike Premier
4.6(114)
电动自行车店 ·  · 18247 Parthenia St
已结束营业 · 开始营业时间：11:00 · (818) 478-5262

Hoopty Bikes - Mobile Bike Repair
5.0(301)
自行车修理 · 305 E 9th St #219
24 小时营业 · (310) 308-0252

LA eBike
4.3(19)
自行车商店 ·  · 2218 E 92nd St
已结束营业 · 开始营业时间：10:00 · (323) 537-4336

West LA Bicycle LLC
5.0(87)
自行车商店 ·  · 114 Washington Blvd Ste D
已结束营业 · 开始营业时间：10:00 · (323) 786-2232

Los Angeles Electric Bikes Sales and Service
3.7(3)
自行车商店 ·  · 13106 W Washington Blvd B
已结束营业 · 开始营业时间：12:00 · (310) 878-0965

Electric dirt bikes
5.0(2)
电动自行车店 ·  · 1245 Orange Grove Ave
24 小时营业 · (302) 597-7540

Beverly Hills Bike Shop
4.7(147)
自行车商店 ·  · 10546 W Pico Blvd
已结束营业 · 开始营业时间：11:00 · (310) 275-2453

The Bike Shop
4.6(83)
自行车商店 ·  · 2163 Venice Blvd.
已结束营业 · 开始营业时间：10:30 · (323) 972-4855

LA Fly Rides
4.8(163)
自行车商店 ·  · (619) 344-0211

Silver Lake Electric Bikes - LA eBike Rentals
5.0(10)
自行车租赁服务 ·  · 3213 De Witt Dr Ste A
已结束营业 · 开始营业时间：16:00 · (213) 537-6774

Bike Attack Electric
4.1(125)
电动自行车店 ·  · 2904 Main St
已结束营业 · 开始营业时间：10:00 · (424) 744-8148

Fly E-Bike Santa Monica
4.9(336)
电动自行车店 ·  · 1660 Ocean Ave
已结束营业 · 开始营业时间：10:00 · (310) 560-7476

Godspeed Cyclery
4.6(160)
自行车商店 ·  · 533 S Western Ave #B
已结束营业 · 开始营业时间：10:00 · (213) 908-5005

Bike Shop LA
4.3(130)
自行车商店 · 7740 Santa Monica Blvd
已结束营业 · 开始营业时间：08:30 · (323) 515-0070

Wombi E-bike Subscriptions, Sales, & Service
4.8(69)
电动自行车店 ·  · 8586 Washington Blvd
已结束营业 · 开始营业时间：周二09:30 · (213) 377-6675

Primo's Bike Shop
4.1(164)
自行车商店 ·  · 1645 W Vernon Ave
已结束营业 · 开始营业时间：09:00 · (323) 294-7640

Felipe's Bike Shop
4.3(142)
自行车商店 ·  · 1322 Wilshire Blvd
已结束营业 · 开始营业时间：10:00 · (213) 807-4349

La Cadena Bicycle Shop
4.6(17)
自行车商店 ·  · 4029 Main St
已结束营业 · 开始营业时间：11:00 · (323) 448-7668

ONYX Motors
4.5(186)
自行车商店 ·  · 2828 Newell St #3
已结束营业 · 开始营业时间：周三09:00 · (424) 855-1424""",

"Chicago": """Kozy's Cyclery Megastore
4.1(333)
自行车商店 · 3255 North Milwaukee Avenue
已结束营业 · 开始营业时间：11:00 · (773) 282-0202

EZ Rider Bike Shop
4.8(75)
自行车商店 ·  · 2468A N Clark St
已结束营业 · 开始营业时间：12:00 · (312) 955-0460

ELECTRIC LANE - Escooter & Ebike repair shop
4.9(421)
电动自行车店 · 3137 W Montrose Ave
已结束营业 · 开始营业时间：11:00 · (773) 200-9393

eBikeling | Ebike Store & Repair Shop
4.5(144)
自行车商店 ·  · 5658 W Fillmore St
已结束营业 · 开始营业时间：08:00 · (708) 919-2475

Whizz – E-bikes Rental in Chicago
4.7(218)
自行车商店 ·  · 641 W Grand Ave
已结束营业 · 开始营业时间：10:00 · (773) 554-3832

BIKE4LIFE
4.5(379)
电动自行车店 ·  · 3601-03 W Armitage Ave
已结束营业 · 开始营业时间：12:00 · (312) 687-8565

Electric Movement
4.2(189)
电动自行车店 ·  · 319 W North Ave
已结束营业 · 开始营业时间：周二07:00 · (312) 526-3302

3rd Coast Cycles: Mobile Bicycle Repair, Rental, Tours, and Sales
4.8(277)
自行车商店 · 152 N Jean Baptiste Pointe du Sable Lake Shore Dr
已结束营业 · 开始营业时间：08:00 · (773) 682-5477

Trek Bicycle Chicago Wicker Park
4.8(454)
自行车商店 ·  · 1647 N Milwaukee Ave
已结束营业 · 开始营业时间：10:00 · (773) 341-1787

Igor's Bike Shack
4.9(78)
自行车商店 · 3650 N Recreation Dr
已结束营业 · 开始营业时间：10:00 · (773) 562-1132

Kozy's Cyclery - River North
4.3(288)
自行车商店 ·  · 219 West Erie Street
已结束营业 · 开始营业时间：11:00 · (312) 266-1700

Big City Bikes
4.6(186)
自行车商店 ·  · 2425 N Ashland Ave
已结束营业 · 开始营业时间：11:00 · (773) 906-5311

Cosmic Bikes Inc.
4.8(144)
自行车商店 · 4641 N Milwaukee Ave
已结束营业 · 开始营业时间：周二12:00 · (773) 930-4076

Offbeat Bikes
4.8(72)
自行车商店 · 3101 W Diversey Ave · (872) 274-2453

EbikeCityZen
5.0(13)
电动自行车店 · 5430 N Sheridan Rd Apt 603
已结束营业 · 开始营业时间：09:00 · (773) 234-1556

Specialized Chicago - Lincoln Park
4.9(361)
自行车商店 ·  · 2104 N Halsted St
已结束营业 · 开始营业时间：10:00 · (312) 761-4770

Village Cycle Center
4.4(407)
自行车商店 ·  · 1337 N Wells St
已结束营业 · 开始营业时间：10:00 · (312) 751-2488

Boulevard Bikes
4.6(199)
自行车商店 ·  · 2769 N Milwaukee Ave
已结束营业 · 开始营业时间：10:00 · (773) 235-9109

The Bike Lane
4.5(277)
自行车商店 · 2130 N Milwaukee Ave
已结束营业 · 开始营业时间：11:00 · (773) 888-2453

Specialized Chicago - Fulton Market
4.9(288)
自行车商店 ·  · 925 W Lake St Ste 1100/1110
已结束营业 · 开始营业时间：11:00 · (312) 254-2852

Rudy's Cycle and Fitness
4.8(215)
自行车商店 ·  · 5711 W Irving Park Rd
已结束营业 · 开始营业时间：11:00 · (773) 736-4395

Wheelie Good Bikes
4.9(48)
自行车修理 · 6981 N Sheridan Rd
已结束营业 · 开始营业时间：周二11:00 · (773) 739-9119

Nearly New Bicycles
4.9(305)
二手自行车商店 ·  · 4075 N Broadway
已结束营业 · 开始营业时间：12:00 · (773) 525-0692

Igor Does My Bike
5.0(498)
自行车商店 · 5454 N Broadway
已结束营业 · 开始营业时间：周二11:00 · (773) 968-2453

Irv's Bike Shop
4.8(245)
自行车商店 · 1725 S Racine Ave
已结束营业 · 开始营业时间：11:00 · (312) 226-6330""",

"Houston": """euphree
4.9(87)
自行车商店 ·  · 5715 Navigation Blvd · (866) 729-8075

Blue Line Bike Lab
4.8(594)
自行车商店 ·  · 1504 Yale St
已结束营业 · 开始营业时间：周二11:00 · (713) 802-1707

Power ON Electric Bikes
4.9(398)
自行车商店 ·  · 17944 Cypress Rose Hill Rd Unit 1-4
已结束营业 · 开始营业时间：周二11:00 · (346) 806-6701

EaDo Bike Co
4.6(269)
自行车商店 · 912 St Charles St Ste BIKE
已结束营业 · 开始营业时间：周四11:00 · (281) 826-2453

REB Houston
4.9(317)
电动自行车店 ·  · 5334 Nett St
已结束营业 · 开始营业时间：周二11:00 · (281) 406-0155

Enrique's Super Cycles
4.5(268)
自行车商店 ·  · 901 Wayside Dr
已结束营业 · 开始营业时间：周二10:00 · (713) 924-5988

Urban Bicycle Gallery
4.9(2,227)
自行车商店 ·  · 801 Durham Dr
已结束营业 · 开始营业时间：10:00 · (713) 863-0991

Trek Bicycle Houston Westchase
4.7(517)
自行车商店 ·  · 11105 Westheimer Rd
已结束营业 · 开始营业时间：10:00 · (281) 558-2234

Planetary Cycles
4.8(711)
自行车商店 ·  · 8301 Jones Rd #110
已结束营业 · 开始营业时间：11:00 · (713) 668-2300

Trek Bicycle Clear Lake
4.8(631)
自行车商店 ·  · 2422 Bay Area Blvd
已结束营业 · 开始营业时间：10:00 · (281) 480-9100

West End Bicycles
4.7(292)
自行车商店 ·  · 5427 Blossom St
已结束营业 · 开始营业时间：10:00 · (713) 861-2271

Trek Bicycle Houston West University
4.6(794)
自行车商店 ·  · 5339 Weslayan St
已结束营业 · 开始营业时间：10:00 · (713) 529-9002

Pearland Bicycles
4.9(1,038)
自行车商店 ·  · 2819 Cullen Pkwy Ste 112
已结束营业 · 开始营业时间：10:00 · (281) 741-2115

I Cycle Bike Shop
4.5(413)
自行车商店 ·  · 4721 Watonga Blvd
已结束营业 · 开始营业时间：周二10:00 · (713) 862-8520

Epic Cycles Houston West University
4.8(85)
自行车商店 ·  · 5182 Buffalo Speedway
已结束营业 · 开始营业时间：周二10:00 · (346) 692-2040

Pedego Electric Bikes Houston The Woodlands
4.9(60)
电动自行车店 ·  · 26232 FM2978 Ste C-1
已结束营业 · 开始营业时间：周二10:00 · (713) 999-9770

Trek Bicycle Champions
4.8(780)
自行车商店 ·  · 6935 Cypresswood Dr
已结束营业 · 开始营业时间：周二10:00 · (281) 320-0399

Epic Cycles Houston
4.6(155)
自行车商店 ·  · 799 Town and Country Blvd Ste 143
已结束营业 · 开始营业时间：周二10:00 · (346) 802-2861

MAV Electric Bikes
5.0(33)
自行车商店 ·  · 27027 Westheimer Pkwy Ste 1700
已结束营业 · 开始营业时间：11:00 · (949) 463-5191

Trek Bicycle Houston Memorial
4.7(380)
自行车商店 ·  · 1022 Wirt Rd #326
已结束营业 · 开始营业时间：10:00 · (713) 804-5158

Arride Bikes
4.9(44)
自行车商店 ·  · 28485 TX-249
已结束营业 · 开始营业时间：周二10:00 · (832) 369-2524

NW Northwest Cycles Bicycle Shop
4.5(129)
自行车商店 ·  · 17464 Northwest Fwy
已结束营业 · 开始营业时间：10:00 · (713) 466-1240

Houston Bicycle Co
4.1(211)
自行车商店 ·  · 404 1/2 Westheimer Rd
已结束营业 · 开始营业时间：周二10:00 · (713) 522-4622

Sugar Cycles
4.9(602)
自行车商店 ·  · 7260 Hwy 6 Ste 400
已结束营业 · 开始营业时间：10:00 · (281) 261-2900

Cyclone Cycles
4.4(107)
自行车商店 ·  · 4215 Bellaire Blvd
已结束营业 · 开始营业时间：10:00 · (713) 668-2104""",

"Miami": """Miami Bikes Electric Bicycle Shop
4.4(155)
电动自行车店 · 8965 Biscayne Blvd
已结束营业 · 开始营业时间：10:00 · (786) 387-1594

Brickell Bikes
4.8(298)
自行车商店 ·  · 70 SW 12th St
已结束营业 · 开始营业时间：10:00 · (305) 373-3633

R&R Bike and Scooter Shop
4.8(168)
电动自行车店 ·  · 1513 Washington Ave
已结束营业 · 开始营业时间：10:00 · (305) 301-0664

SunCycling Cycle and Fitness Shop
4.7(794)
自行车商店 ·  · 3001 SW 27th Ave
已结束营业 · 开始营业时间：10:00 · (786) 409-2663

El eBike Doc y Mas
4.8(33)
电动自行车店 ·  · 1638 SW 11th Terrace
已结束营业 · 开始营业时间：12:00 · (305) 519-5307

SoFlo e-Bike Shop
4.7(14)
电动自行车店 ·  · 7411 Biscayne Blvd
已结束营业 · 开始营业时间：10:00 · (305) 239-5005

City Bikes Midtown
4.7(498)
自行车商店 ·  · 2801 Biscayne Blvd
已结束营业 · 开始营业时间：10:00 · (305) 704-2126

TicSpin
4.8(62)
自行车商店 ·  · 2200 SW 16th St #206
已结束营业 · 开始营业时间：09:00 · (786) 491-4311

Miami Beach Bike Rental & Segway tours
4.9(2,050)
自行车租赁服务 ·  · 233 14th St
已结束营业 · 开始营业时间：09:00 · (305) 830-9440

Aventura E-Bike Shop
4.9(27)
电动自行车店 ·  · 18409 W Dixie Hwy
已结束营业 · 开始营业时间：周二10:00 · (305) 542-3731

Miami Beach Bicycle Center
4.4(497)
自行车商店 ·  · 746 5th St
已结束营业 · 开始营业时间：10:00 · (305) 674-0150

Electric Scooter Doctors
4.9(506)
小轮摩托车修理店 ·  · 3245 NW 7th St
已结束营业 · 开始营业时间：09:00 · (786) 922-9145

Electric Bike Miami
4.5(48)
自行车租赁服务 ·  · 10801 Collins Ave
已结束营业 · 开始营业时间：11:00 · (786) 200-9675

Cycle World
4.6(936)
自行车商店 ·  · 8476 SW 40th St
已结束营业 · 开始营业时间：11:00 · (305) 221-2123

Alpha Bike Shop
5.0(154)
自行车商店 ·  · 3100 NW 72nd Ave Ste 122
已结束营业 · 开始营业时间：10:00 · (305) 548-2252

La Byci
4.8(77)
自行车商店 ·  · 172 NW 26th St
已结束营业 · 开始营业时间：11:00 · (305) 699-1177

Ruedas Miami Rental Repair
4.8(45)
自行车修理 ·  · 255 E Flagler St #88
已结束营业 · 开始营业时间：09:00 · (786) 966-1538

Suarez Bicycles Assembly
4.4(243)
自行车修理 · 836 W Flagler St Unidad # 2
已结束营业 · 开始营业时间：09:00 · (305) 326-1373

Coral Way Bike Shop
4.6(195)
自行车商店 ·  · 2237 Coral Wy
已结束营业 · 开始营业时间：10:00 · (305) 856-5731

Willie's Bicycle
4.4(134)
二手自行车商店 ·  · 7915 Biscayne Blvd
已结束营业 · 开始营业时间：09:30 · (786) 325-3830

La Bendición Bicycle Reparación y Mantenimiento de Bicicletas
4.7(142)
自行车商店 · 1208 SW 2nd St
即将开始营业 · 09:00 · (786) 541-4515

Bike Ride Sobe
4.2(165)
自行车租赁服务 ·  · 556 Euclid Ave Unit 1
即将开始营业 · 09:00 · (786) 357-1518

Specialized Miami Coconut Grove
4.6(27)
自行车商店 ·  · 3208 Grand Ave
已结束营业 · 开始营业时间：10:00 · (786) 671-4450

305 Tours And Rentals Bikes & Segway
4.8(228)
自行车租赁服务 ·  · 907 Washington Ave
即将开始营业 · 09:00 · (786) 622-1305

Unlimited Biking
4.9(368)
自行车租赁服务 ·  · 1149 Washington Ave
即将开始营业 · 09:00 · (305) 239-5656

NEXGEN CYCLE
4.9(46)
自行车商店 ·  · 6930 NW 51st St
已结束营业 · 开始营业时间：09:30 · (786) 338-5616

Mr Bikes Rental & Scooters
4.9(659)
自行车租赁服务 · 2609 Collins Ave
即将开始营业 · 09:00 · (305) 452-1056

Bikes and Segway Tours & Rentals
4.9(823)
自行车租赁服务 ·  · 1655 James Ave
即将开始营业 · 09:00 · (305) 280-0522""",

}  # 第一批结束

# 合并 gmaps_raw_data 的额外城市数据
CITY_DATA.update(_EXTRA_CITY_DATA)

def is_china_brand(name):
    n = name.lower()
    for b in CHINA_BRANDS:
        if b.lower() in n:
            # Giant 特殊处理: Giant bicycle 是台湾品牌不是大陆，不排除
            if b.lower() == "giant" and "giant bicycle" in n:
                continue
            return True
    return False

def parse_phone(text):
    """从 GMaps 文本中提取电话号码"""
    # 国际格式: +XX XXX XXX XXXX
    # 美国: (XXX) XXX-XXXX 或 XXX-XXX-XXXX
    # 英国: +44 XX XXXX XXXX 或 0XX XXXX XXXX
    # 其他
    patterns = [
        r'\+?\d[\d\s\-\(\)]{7,15}\d',  # 通用国际格式
        r'\(\d{2,3}\)\s*\d{3,4}[\s\-]*\d{4}',  # (212) 794-2929
        r'\d{3}[\s\-]\d{3}[\s\-]\d{4}',  # 212-794-2929
        r'\+\d{1,3}[\s\-\(\)]*\d{1,4}[\s\-\(\)]*\d{3,4}[\s\-\(\)]*\d{3,4}',  # +44 20 7111 0977
        r'0\d{1,4}[\s\-]\d{3,4}[\s\-]\d{3,4}',  # 020 7111 0977 (UK)
    ]
    lines = text.strip().split('\n')
    for line in lines:
        line = line.strip()
        if not line:
            continue
        for p in patterns:
            m = re.search(p, line)
            if m:
                phone = m.group(0)
                # 验证: 至少 7 位数字
                digits = re.sub(r'[^\d]', '', phone)
                if len(digits) >= 7:
                    return phone
    return ""

def parse_businesses(city, raw_text):
    """解析一个城市的 GMaps 文本，提取商家列表"""
    country = COUNTRY_MAP.get(city, "")
    results = []
    
    # 将文本按空行分割成块
    lines = raw_text.strip().split('\n')
    
    # 策略: 每个 "赞助商" 或 数字开头(评分) 的行可能是新店
    # 简化: 扫描所有行，以非空行开头 + 评分行(4.x)作为新商家标识
    blocks = []
    current_block = []
    
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current_block:
                blocks.append('\n'.join(current_block))
                current_block = []
        else:
            current_block.append(stripped)
    if current_block:
        blocks.append('\n'.join(current_block))
    
    # 合并连续的小块为商家记录
    businesses = []
    i = 0
    while i < len(blocks):
        block = blocks[i]
        # 跳过 "结果" "分享" 等头部
        if block in ("结果", "分享", "", "", "", "·", "即将开始营业", 
                     "即将结束营业", "正在营业", "已结束营业"):
            i += 1
            continue
        # 查找评分行 (4.x)
        rating_match = re.search(r'(\d\.\d)\(\d+\)', block)
        if rating_match or re.search(r'[一二三四五六七八九十0-9]\.\d', block):
            # 这是一个商家块开始
            business_name = ""
            lines_in_block = block.split('\n')
            # 第一行通常是商家名（跳过 "赞助商" 标记）
            idx = 0
            if lines_in_block and "赞助商" in lines_in_block[0]:
                idx = 1
            if idx < len(lines_in_block):
                business_name = lines_in_block[idx].strip()
            
            # 收集后续行直到下一个评分块
            j = i + 1
            full_block = block
            while j < len(blocks):
                next_block = blocks[j]
                if re.search(r'\d\.\d\(\d+\)', next_block):
                    break
                full_block += '\n' + next_block
                j += 1
            
            phone = parse_phone(full_block)
            
            # 跳过明显的非商家
            skip_keywords = ["访问网站", "在线预约", "在线预订"]
            if business_name and not any(kw in business_name for kw in skip_keywords):
                if not is_china_brand(business_name):
                    results.append({
                        "country": country,
                        "city": city,
                        "company": business_name.strip(),
                        "phone": phone,
                        "email": "",
                        "website": "",
                        "category": "",
                        "source": f"GMaps-{city}"
                    })
            
            i = j
        else:
            i += 1
    
    return results

# ========== 解析后处理 ==========
def dedupe_key(r):
    return (r["country"].lower(), r["city"].lower(), r["company"].lower().strip())

def main():
    all_records = []
    
    print("=" * 60)
    print("Step 1: 解析 GMaps 32 城市数据")
    print("=" * 60)
    
    for city, raw_text in CITY_DATA.items():
        businesses = parse_businesses(city, raw_text)
        print(f"  {city}: {len(businesses)} 家")
        all_records.extend(businesses)
    
    print(f"  GMaps 小计: {len(all_records)} 家")
    
    print("\n" + "=" * 60)
    print("Step 2: 读取旧 CSV 合并")
    print("=" * 60)
    
    old_file = "全球电动车企业_完整版.csv"
    old_records = []
    if os.path.exists(old_file):
        with open(old_file, encoding='utf-8-sig') as f:
            old_records = list(csv.DictReader(f))
        print(f"  旧 CSV: {len(old_records)} 家")
    else:
        print(f"  旧 CSV 不存在")
    
    # 合并
    merged = old_records + all_records
    print(f"  合并前: {len(merged)} 家")
    
    print("\n" + "=" * 60)
    print("Step 3: 去重")
    print("=" * 60)
    
    seen = set()
    deduped = []
    for r in merged:
        key = dedupe_key(r)
        if key not in seen:
            seen.add(key)
            deduped.append(r)
    
    print(f"  去重后: {len(deduped)} 家")
    
    # 统计有电话的
    with_phone = sum(1 for r in deduped if r.get('phone', '').strip())
    print(f"  有电话: {with_phone} 家 ({with_phone*100//max(len(deduped),1)}%)")
    
    # 按国家排序
    deduped.sort(key=lambda x: (x.get('country',''), x.get('city',''), x.get('company','')))
    
    print("\n" + "=" * 60)
    print("Step 4: 写 CSV (utf-8-sig)")
    print("=" * 60)
    
    output_csv = "全球电动车企业_地毯式完整版.csv"
    fieldnames = ["country", "city", "company", "phone", "email", "website", "category", "source"]
    
    with open(output_csv, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in deduped:
            row = {k: r.get(k, "") for k in fieldnames}
            writer.writerow(row)
    
    print(f"  已保存: {output_csv}")
    
    print("\n" + "=" * 60)
    print("Step 5: 生成 Markdown 预览（前 100 条 + 按国家统计）")
    print("=" * 60)
    
    # 按国家统计
    from collections import Counter
    country_counts = Counter(r.get('country','') for r in deduped)
    country_phone_counts = Counter()
    for r in deduped:
        if r.get('phone','').strip():
            country_phone_counts[r.get('country','')] += 1
    
    md_lines = []
    md_lines.append("# 全球电动车企业联系方式（地毯式搜索完整版）\n")
    md_lines.append(f"**总计: {len(deduped)} 家企业，{len(country_counts)} 个国家/地区**\n")
    md_lines.append(f"**有电话: {with_phone} 家 ({with_phone*100//max(len(deduped),1)}%)**\n")
    
    md_lines.append("\n## 按国家/地区统计\n")
    md_lines.append("| 国家/地区 | 企业数 | 有电话 |")
    md_lines.append("|---|---:|---:|")
    for c, n in sorted(country_counts.items(), key=lambda x: -x[1]):
        md_lines.append(f"| {c} | {n} | {country_phone_counts.get(c,0)} |")
    
    md_lines.append("\n## 企业列表预览（按国家排序）\n")
    md_lines.append("| 国家 | 城市 | 公司 | 电话 |")
    md_lines.append("|---|---|---|---|")
    
    for r in deduped:
        country = r.get('country','')
        city = r.get('city','')
        company = r.get('company','').replace('|','/')
        phone = r.get('phone','').replace('|','/')
        md_lines.append(f"| {country} | {city} | {company} | {phone} |")
    
    output_md = "全球电动车企业_地毯式完整版.md"
    with open(output_md, 'w', encoding='utf-8') as f:
        f.write('\n'.join(md_lines))
    print(f"  已保存: {output_md}")
    
    print("\n" + "=" * 60)
    print("完成!")
    print("=" * 60)

if __name__ == '__main__':
    main()
