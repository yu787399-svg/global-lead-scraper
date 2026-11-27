from global_countries import COUNTRIES
top30 = ['United_States','Germany','Russia','Spain','France','India','United_Kingdom',
         'Italy','Japan','South_Korea','Brazil','Mexico','Canada','Australia','Turkey',
         'Thailand','Vietnam','Indonesia','Saudi_Arabia','South_Africa','Poland',
         'Netherlands','Argentina','Sweden','Norway','Portugal','Greece','Switzerland',
         'Austria','Belgium']
for c in top30:
    if c in COUNTRIES:
        info = COUNTRIES[c]
        ncities = len(info['cities'])
        lang = info.get('lang', 'en')
        sample = info['cities'][:6]
        print(f'{c}: {ncities}城, lang={lang}, 样本={sample}')
    else:
        print(f'{c}: NOT FOUND')
