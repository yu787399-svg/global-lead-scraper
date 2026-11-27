"""Append Russia batch 2 + check stats."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import append_records, get_country_stats

# Novosibirsk
novosibirsk = [
    ("Mavelis Bike", "+7 999 468-47-90", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWl7KmgenFq-Da3Q4JKijAdnjTsYkkRCGNOlZMCHYP-J6g_JyVhumcwU_J49_uuEWe6inCsOXxVIOfSF2EUJ6_CZB8xFfNzckRSnf1Iu1mgldX93XyjPEhhTgC-Oc2kg8Okvr3Q-Ew=w137-h92-k-no", "3.7", "3"),
    ("Eco Wheel", "+7 383 239-67-00", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWltqX5njxD6ukCTz7PBj8S4Y_S0L5GA3rWbz-wEJwAVuM3uR3s__qNiuaGLMxrd71oGbTYvqGLahPRa2A3OXbdSeWSO9Eu1wu805fs0btsaalzfU55ZNHBrbjPou5tIc22RZ4pkzQ=w122-h92-k-no", "4.4", "11"),
    ("Tvoya Stikhiya", "+7 383 363-10-01", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWm7pU3DNC7Z5smOlJ-0dQpPG7GOYTK6QzZhdFYgKDiuFYvrggWtfyTFOzTA-UVJ2B0EG5qHQJp4FjftS3yYJYa0WZfN5ilXY_APCBobphFGram1UnB8B4NajPNarFAJmj_n85uSxQ=w163-h92-k-no", "4.6", "124"),
    ("Mir Sporta", "+7 953 887-45-22", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWk5uTv7hQCJPbMmbBYq0fK_k1BrviOtwAVdH7fEi5xwYCl5HuUDiWzqqDPY9wYpw9J3ys39TdjZBq1UX4v94z6q7D4eelquCfVtZFO_uHT5d6Cu3Xq6SqbLXmxZ7QOHrSCSplVZMA=w138-h92-k-no", "4.7", "68"),
    ("Rosvelokom, Optovaya Velosipednaya Kompaniya", "+7 383 214-88-08", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWnG2u_B5jiZalXzmrm-mDUs-5HUMaXLu1jYa2D5OebxrQ0gg4KiTbzOm1xxqTih1wSMfWT5ErFZQTiHqFulvXip4UoUj3t9pBKepPqAhYk-4mvQL4ZMf4xJ3R6yq1CeCFZaPp6Cuw=w163-h92-k-no", "4.8", "23"),
]

# Kazan
kazan = [
    ("ELEKTRO-MALL интернет-магазин электротранспорта", "+7 800 551-87-08", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWntkcmEKC_lHkZTgHgpySP15SI5h1QkCSB85szstBmC7ZWMiYvAxmYY3rdggijfjTJsvIM3xk9vemUPzOuasC8tl9049rBRQAcSbTZpA5DZG0qbm4dMp3l94Q5kddFQTna7Aqaz=w122-h92-k-no", "4.9", "548"),
    ("Bibibike", "+7 996 907-68-22", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWlldiQG4GjA28_xfHO4EDOhH4qW1QiRgX1AtekIE-A7NNsxVR6AOwPXfBhk6CvYrYLtbB_nKS6z8wkSD0mFpBkVbH1qwM1dmVdtkihIsnwuQV37hoMgaz_pJaUyf8iqeBt4vbrkqagzRPtN=w122-h92-k-no", "5.0", "13"),
    ("Velosport", "+7 843 250-90-96", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWnlIv8uqAZd7hZ_QqAKZvS_xrdslwFJqhB6YCS7ib53wkGSUuSuw3yoS_rLfGem_7NFqZnA1lpakJoBBjyknRSFO9ObR0f9mjZ3PzZU4GPhixcjv7gE8gteRjUE5wAB1EWOnGap=w163-h92-k-no", "4.4", "74"),
    ("МотоВелоЦентр X-MOTORS Казань", "+7 843 599-58-76", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWlKLSVmrkluu4oyy1h3LQuGXUGp0optlk0E_0_ja6K0ss_QQfsirJ5PcA6KlZn-f5V2X0W_6itwuCcIIB3RI1HYIxpH7G5jC32Ej5v32cUwJEh1B5s47TZptLx9Cm09Gyrc0TnH86X95cj0=w101-h92-k-no", "5.0", "9"),
    ("Velostrana.ru", "+7 843 206-01-02", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWntxqKhCa4yBBKlY5QcqodU3Rju3QeOqW4_qFzfEAGrBufXuQ477m9Oj-D9oRbvx9QAd7gaUeueYE82DF8UIY86XeUqih5KPFb2Ub-47UfH_JnqxixJ4ETafyvsBVEitxIO9jD_=w138-h92-k-no", "4.4", "103"),
]

# Yekaterinburg
ekb = [
    ("ekb.bike", "+7 343 290-23-32", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWm5ybSS3MP9ctKstNA45BU4wsbhcVMdBCDKzDVhmjxgdwmBB7dQJmucgw2HrbCWHJ9HIifdlAIAjXLxAZtw88YEu19NXEyQbQ4pSrtV9HZ5I1EshFdgOZuFpvG2iHTF6EXr0gG4=w163-h92-k-no", "4.7", "127"),
    ("Ural Elektronika", "+7 343 344-52-09", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWn8G3eWm_HtV3iquIt0jqo5FlgRz8_v3c_-WukHNLu6SNVl45J-tvsRBxOM1srqzZ60qpRmk2Kal8pep2ZVBrigLbJrpAPdocUVBawm8TanyyxmLda0i-mtl4gFt64A0OzCSYE0Isrtimw=w137-h92-k-no", "4.5", "63"),
    ("Dautov Bros Велосипедная компания", "+7 343 346-90-70", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWkbEDdECJM8FKZBR7ZMwVwLc7OQV7fJ9xWoFmCb9ubn2ZU_CFaXg8LJDeaJUs1hc3pamZ9inPd2SsSQkpMI-lqfdsovi4JPVYJ-NeRRL8yVr49cVi5WVbIhyu-82HD7HnXWnRU9Zw=w138-h92-k-no", "4.8", "87"),
    ("e.scooter.club", "+7 965 538-77-49", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWkfeqCD-ncBrXT3uf2Xiur1lpW7QWYv_sY66RJg-pERuL0RDwJBXVWl5pvYzNf0k5x6kUMXli9WU5TKy7DKFQFqm8jgg81ZFzOTU8-ZTmfFnRMjSnYiRORba0cdZrbRQHCgvJHt=w122-h92-k-no", "4.4", "29"),
    ("Ovelon - Velosipedy, Samokaty, Magazin Sportivnykh Tovarov", "+7 800 555-24-60", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWl9V84UgEqFkJxLxUvT5iVmPYmNdx5Bk233FnuNAvugbIUJAm768DyyHcpFKO0D3caoA018aZKSCGnCmF11RTfGsNvU6_JyR7Lw251pAXplWIH36wSyyZ9bcsvgd81CR1Vhggnl=w138-h92-k-no", "4.7", "162"),
]

def make_records(items, city):
    return [{
        "company": n, "phone": p, "image_url": img,
        "rating": r, "reviews": rev, "city": city, "category": "electric_bike"
    } for n, p, img, r, rev in items]

r1 = append_records("Russia", make_records(novosibirsk, "Novosibirsk"))
r2 = append_records("Russia", make_records(kazan, "Kazan"))
r3 = append_records("Russia", make_records(ekb, "Yekaterinburg"))

stats = get_country_stats("Russia")
print(f"Batch2 done! Nsk={r1['added']} Kazan={r2['added']} Ekb={r3['added']}")
print(f"Russia total: {stats['total']} | phone: {stats['with_phone']} | img: {stats['with_image']}")
