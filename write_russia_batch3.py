"""Append Russia batch 3."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from country_collector import append_records, get_country_stats

def make(items, city, cat):
    return [{"company":n,"phone":p,"image_url":i,"rating":r,"reviews":rv,"city":city,"category":cat} for n,p,i,r,rv in items]

# Samara
samara = [
    ("Elektron Bayks", "+7 937 989-19-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWkXtdk3aeNXrW855icKz7KXo1AyNQBCxbDHnHTPIqk6IuEQIMag0oRrUGn-cxOHtOsh9sHy3Q36kAP4wpJeCqcj-6lpEXze58hmPcjwc_czWwNIC5dqFR8ihxxJ4G9sa7KBAZRD=w100-h92-k-no", "4.4", "16"),
    ("ElectroStreet", "+7 846 211-11-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWn066rlcmecHc95BrMXthjiWeesrkleBQ1ehMqiRIrJWbf8VcOVFAdBvnsx4u-DdcLrcpXPaZvEti6bQsuoKRpM1cYi-ogiVhTz3F6SwDOO0sl-uAkM2UbEuB3T72e-LnsczkUO0wgSXKo=w80-h106-k-no", "4.7", "34"),
    ("bvdshop", "+7 846 203-40-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWn2LB_d0Hevkdp5icq9NbchBqBJvyGn4ktI4vwqee9huuwj3Kwg204bvKzG8u8MbgP9uu6VN4Pfm4rNy4yJGgCxYfjM4LnrF8aUCy61M-eclovhxBFYj2lpR7-p5HDsBIuG-27C8w=w138-h92-k-no", "5.0", "3"),
    ("Velomir", "+7 927 260-66-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWm4Vd-paGwyk3t7aerw8AZHxUmfMKsdNI2o2uyO6ecKoWllg5D-WIw4TcRWMtwk0TXlNYsX8BNLDlcRGmakwJU2z3PA5y82TAQmhOh-4b1z0ur16ccnwDsurthVlELureQ8hhY=w138-h92-k-no", "4.8", "28"),
    ("Electric Scooter", "+7 927 717-62-xx", "", "", ""),
]

# Chelyabinsk
chely = [
    ("ВелоExtreme", "+7 351 265-60-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWnBdG27x6ou_4oJvE7XS4x5pwKYZAvDmLqnZcURM0tDbgNgL_OymLwhFeMIBAgM2Bui81TuEM4BjGJoqkSUAO6cDc2_1UvUCQZupjdDDyfdLUh4oaUlDUsCnomqXvZMpyOre9rkgw=w170-h92-k-no", "4.6", "71"),
    ("Skysmart74", "", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWmOawyeYuUp0Of_3g6CjeahgYoFkzE3_B-H-OV5H2KFQH8dvkpSE0kVLT5FV6JnpWn4XyRO5lrAIMWMHtecJ2fSTVJgn8BYvQj20g7NheMaoQdbmxjaV-L12hEQX5CZhACxJkgEog=w80-h106-k-no", "4.7", "18"),
    ("Red Servis", "+7 951 793-42-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWliRFyCsy0nhlgQtVO_NGDhpIACRXJ8YLQFu2kcbMDCV64ThNS1tbQiLOhXEIiM4JIEkXr9FIpwrpawcgp0NgosxPA9hU8RRdBHb_RwWBC4ouChMQ7DLauEsxu2lX2GBassxPSe=w123-h92-k-no", "4.7", "36"),
    ("AXIS, Shop", "+7 919 123-26-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWlx9Po46DN3qY1xH2NdmejAvRPJA1IhMTb4FV82UqRvFriKMsgFrhfuFPGbC89AoRUBk4zSX68nkFHlajJcxEgHZnumR6rdBz7nYnggiGQX4I7FynGwSd_dUjEyHaVoZ0tmIeCg=w122-h92-k-no", "3.9", "64"),
    ("Shop Sports goods Sport doma", "+7 922 232-99-xx", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWkC3O3Jfpwq8PUJ2405kO2Kj_Jf49Vol88EBUMyrFxfNsm5I7ZHnyx7MRGvwKXhnv6QouuG5gDq18oJKgWukBpcDqFaRQJpV1GYxWnPQuOB1PF0XBn4epUvmhwtP_JDV8oFKJ7u=w80-h142-k-no", "4.7", "46"),
]

# Battery energy Moscow
energy = [
    ("Battery Service", "", "", "5.0", "1"),
    ("CSB Battery Co., Ltd", "", "", "", ""),
    ("kpk-energy.ru", "", "", "", ""),
    ("Energy-Sigma", "", "https://lh3.googleusercontent.com/gps-cs-s/AHRPTWnuGw3e-DmI-OrMFvVZqEzjXkhjuHVhjXppDx_yDhHDmxnlWokTjyw73aPR0erh8ieSDd8_yHhqR8iRaH0EA0moBFcrnNr0-SMUJvbg9Bx02BnV7RZcvEj8hHl03449oI1IEJk=w122-h92-k-no", "", ""),
]

append_records("Russia", make(samara, "Samara", "electric_bike"))
append_records("Russia", make(chely, "Chelyabinsk", "electric_bike"))
append_records("Russia", make(energy, "Moscow", "energy_storage"))

stats = get_country_stats("Russia")
print("Russia total:", stats["total"], "| phone:", stats["with_phone"], "| img:", stats["with_image"])
