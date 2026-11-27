import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import append_records, get_country_stats

def make(items, city, cat="electric_bike"):
    return [{"company":n,"phone":p,"image_url":i,"rating":r,"reviews":rv,"city":city,"category":cat} for n,p,i,r,rv in items]

ufa = [
    ("Робот Всем", "+7 905 000-25-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWmU1EsRZ4m4agJGdw70_yMvWL8KwdueruDzkRCLI3BZJFPc-j81EcR_rGlE2F1LY1DS_FbhrQgO7F4OOqVbOa4um8LzniWE0Jte8RomSsvvoRkAQX3KCZWur8vt45ta4lTtSTIs=w122-h92-k-no", "4.7", "66"),
    ("Veloterra bicycle store", "", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWnkFvHpBudVqBdybYyoz1yKm2ruZ1-BJSoV81JNZ1FfqQVSIwXpjLRoye7zQ_4kPUT2mpI3L2nuxH4SRFr8abU6o2QuNmV8YBk_2n4NlYYPP5mvG27Vc1llwcSFbXbmKZI-hBKx=w163-h92-k-no", "4.6", "147"),
    ("URALBIKE", "+7 982 299-67-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWkC2VAHe3E22UNjPVpdAjyskenEZRTnF8Ho-Rqh_8-QulnMYkSySmkPfBUcjbVAvy2V8jn0Gs4AI9d7X6ZTq7BqAtD_fRjGRlmoRlLtiooD2T1wDN0OruN87H2tWxpQNuXXYLAUdaEeLe0=w138-h92-k-no", "5.0", "15"),
    ("Pioner", "+7 347 252-91-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWkx-jSCIxsIS0NVIKTTh89o91yiDlKs9xTbs6g2sWboFmJrVEBvrQ4wjCCaOnP8-YHLH4AFlLdfsgHDfs-3e_yDvnDyfOsBVG_98WBDVIphtWZxOBBy6-At_Ad0dHuFM0Xg5YjR=w80-h142-k-no", "4.7", "87"),
    ("No-city.ru", "+7 965 947-55-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWm-bp_ZCSRmBIj9SXkEyexTLc2jEeYhNZ5zGc8tPDXl_N3csWNWfXVCEabT9pPJVGTNkvTPlwmI0ZjQKkP4FVgkqoAmWXNwUZt-cVH-SpWBbgZ6EOH0SU3H95wSeRnGUkWU5Gfgvw=w138-h92-k-no", "4.8", "48"),
]
kras = [
    ("Sky Rider", "+7 391 989-77-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWmj2Vv8cXA712K_0DK83iV8LOo_ZEdTXnfieyhFWDPQ_EYv5BqhcNzLtTNzT9mmjWLlAc3FzKPNqO3l_a_S8XtMJOm4r1Idrwl7sXPDLB5kGib9vkc2Ob4v38G08L2EmsDH3y78PQ=w122-h92-k-no", "4.6", "10"),
    ("Adrenalin", "+7 391 223-37-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWnzNgBR_HNyKfRsIMwUtcaRcWGFlJUXJefUrqSA1Ebsxtvy0sX_-bckEfLYG2haZ1P_xXMxy4MteauqFI-2Szoue2u5DLahN3P_CqJh5ab7TxpG6VN_IVK4SatoIw27drvgmgO4=w138-h92-k-no", "4.5", "84"),
    ("BIKE-COMPANY", "+7 905 976-81-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWmWv8zJAIxXJUqRpcn1V9S6EaZBxlD3po2FrD9tTQgm4nEDN53y8dgLmm603eWFcqyHNJQh1a9DB9GHBGDSDTfgffiNtXL9-lOjVIbbBXUBtudu_1iaCx9iXgf6eTs9iVNLoUE=w122-h92-k-no", "5.0", "1"),
    ("BRP Tsentr KRAB", "+7 391 219-31-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWngRYeywboRuL-gJ0iIJyTNWXUsQmikJnsBMXnGPBlHlVEbFbCM3v3MJe_uyWWaCb1QTCgjxCLfyqUOXeP8y40ilJmwxxx8-yn2JpElSSeLDLslcDSFvd1oo4zb8hqGIJdwIfdg=w122-h92-k-no", "4.8", "23"),
]
rostov = [
    ("Bike Center", "", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWnDOr50vJZLucATzp8qgYSvuwKWL4fqCWr_l0_fkVDuWFfKIsaveyCRyDNPGh_mPAm2_q-HBYnYg1OOK8zEjbsUhMnJXDTMaY2hiwPToeTjpcJdNTr8aOfw9vUzEKwVieEvByjnPg=w138-h92-k-no", "4.4", "374"),
    ("GIROELECTRO", "+7 961 301-02-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWnLiIMKg1DzImpiUNCFpAK5sdbAwR5veuEPseThq_CjWH8TcqXxyIx4KlXIA-9Ag8AN0l4K2TPQAKfTHFMfxtvFACObrAe6MJlqgNWrrjSrzdkdd2VMxnyUw-52BK0wP3Q3B3s9oUeq05ub=w92-h92-k-no", "5.0", "29"),
    ("Rv-Scooter", "+7 961 408-79-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWn4zbp2rtHy72EOfAEZNIYuqGS9xmV7jcKhug6P0Oy1rPbJZiCAUGsP_A73UQRV_BTn3-mbQuWf-8GEFWk-35b03W7UlNDHBEfs7xn-k9Y_tseyT2W1xqruLx1jO4Rny_rnEYa-iPYulTtB=w80-h106-k-no", "4.7", "23"),
    ("Veloprestizh", "", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWlaH3TzfZobGB2YGux9B7MrNR0QjdM0Rpwt6SJL03T-9n7zJ1aSx141f3KRVSF9z6_FAIu70eqsLUB0Xuz43L_jsCoGLFWvUgNa_63NBPzGD49xA82XcSbDevFaKbddkR5ewEU=w138-h92-k-no", "4.5", "147"),
]
voronezh = [
    ("Velobaza", "", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWncSzjHXXJRkerW3pMbjC7snr8WT39Pal6FNuJsJ9zyESfSnZLpUHDdlMWQ7t50dCPlMWwaiqsv_RXaz7R2SvxITQfPzWQy4eIdzF37iL3KLTkoyLGPzZmUkTQgVEedA6MCKwj5Jw=w163-h92-k-no", "4.8", "328"),
    ("VeloStrana Voronezh", "", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWlBLk_SEsYgUwQURN3KRh4AsGvaLBkEARNWzyyn8FXP9BMvfPmhQU6AsQexiUhmHy-JWC2LibAxtFiGB3C7S_R6L-hDlA9PEqMGRNoeo1pnBy6gLOmcuJgIVA4T2kYyXzMbRWhw=w122-h92-k-no", "4.7", "219"),
    ("Like Bike", "+7 473 229-18-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWmU6fcYf3KGOTL9dME8WRCgexWbLJL_6hxcl5WuIlWzvfKRyEErTdQsFwzjGlY7T31Vh3CNeiggBdG3TXXh16VfhdLCu5t4ZOX8kuqAIjtXtE0pQiQWPY-GSKOGWqlCnGieqIDzlg=w80-h106-k-no", "5.0", "11"),
    ("VeloLider Voronezh", "", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWlLoURQfqNUvS8S-S4tECOUM81Q9wjMeRYozHaLWnrd-1oRBywI0CoLItLmc1-tDmFmPiDzt-RXcfTGlFc9JbsL64yBn-hDS5uRC6YrkT5f_OFYxQdRj1thqXZ-95CJVijFWzMw=w122-h92-k-no", "4.4", "167"),
    ("ElectroTown", "+7 473 200-67-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWmDKy5hEAO25b4Y9aI558ZKGdlNckoZmGIT8vOrjJqgHGhuZya22RR22UVZOokm1nLq6jgwBzAlMIqLeeMAiFPRah1Opbc1krkaC_ga0TNineujNL1hc-rTgrXHkcHynSuvrWykNg=w138-h92-k-no", "4.5", "16"),
]
perm = [
    ("BikeExpert", "+7 902 800-02-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWkjb4K_rst5xFFrrn0eO4fk3ZPEPaQCEssGZPvcUT4xuou4dIJJF41UE06Hmvh75urET9AbKfo6py4ZJFcSn89BcmNNcY_c5n7ioQQWMxmtDX_BAUHGX2RCqHAT43f8Iqlq_SmggA=w132-h92-k-no", "4.7", "82"),
    ("Velta-sport", "+7 342 298-74-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWkY46qOSxntpPeGXwas_WKnkuqrbKdhCgBCegswsfy89KrRBv5V2GPCvJwQ98gMmtuUfZMc5ZIod1hdoY7S32roLNiCGRFTzRhfIaq_VP61L49btrZkB9CEAWa3xeq1XJ1tut4VpQ=w122-h92-k-no", "4.8", "86"),
    ("Gyroperm", "+7 342 247-52-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWkeVtLdJQaiBtQlnG55O8HC5khKrJpdB0zSHI6oFpox01Ly37O35EAMoVXZgmm4f2aqCkh6T-pQmtwdt_RrnD_Lo4O_OjJmyijarMFunjAUjTfkE6OtbFRaEG1VTY5G3JcbqHcgFA=w122-h92-k-no", "4.6", "34"),
    ("Velomarket wheel.", "+7 342 293-37-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWl2wMPWVqMO7_h3s55Y7XD3cWPJjP2MvXz-r4RUOOFUFltBn_BDKwVygD9JVByG6v5BEfYOrWopNtnmI-wAc1IRcp3I7XGW1AzA3YpUJScHsVJw_2PGDmQnS5u9jMnaKBHqb1ih=w163-h92-k-no", "4.5", "59"),
    ("Stels Tsentr Perm", "", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWlN7FXSVc5Drjvst9BjzZrTUq1cETinyDEI_kw48UBcmIVUpm9M3jBIdl4K1eXTt5KHFXR83r-jY0bEV83GYRr1IsUvwQiuTScE8E1Xz3Tp0QV394bcUeydvg7QYvF0H7f3CG9v=w138-h92-k-no", "4.4", "152"),
]

append_records("Russia", make(ufa, "Ufa"))
append_records("Russia", make(kras, "Krasnoyarsk"))
append_records("Russia", make(rostov, "Rostov-on-Don"))
append_records("Russia", make(voronezh, "Voronezh"))
append_records("Russia", make(perm, "Perm"))

s = get_country_stats("Russia")
print("Russia total:", s["total"], "| phone:", s["with_phone"], "| img:", s["with_image"])
