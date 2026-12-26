"""Run with Python 3. All monetary amounts in USD millions.
Independent case studies. Historical inputs are transcribed from the cited tables.
No third-party packages or data downloads required.
"""
from math import isclose
# Western Alliance Bancorporation 2025 Form 10-K, average balances and interest,
# plus Item 7A deposit assumptions. Use reported dollars, not tax-equivalent yields.
# https://www.sec.gov/Archives/edgar/data/1212545/000162828026010336/wal-20251231.htm
# Average balance, annual interest for 2024 and 2025, sign in NII.
rows = {
    'Earning assets': (74265,4541.1,82756,4692.9,1),
    'Interest-bearing demand': (16155,480.7,16259,400.7,-1),
    'Savings and money market': (17462,610.2,22617,705.6,-1),
    'Certificates': (10085,509.3,10015,431.5,-1),
    'Short-term borrowing': (3893,216.3,2651,120.4,-1),
    'Long-term debt': (830,67.7,2444,137.1,-1),
    'Qualifying debt': (896,38,811,32.8,-1)}
def bridge():
    print('NII bridge: volume, rate (including mix and interaction), total')
    volume = rate = 0
    for name,(a,i,b,j,s) in rows.items():
        v, r = s*(b-a)*i/a, s*b*(j/b-i/a)
        volume += v
        rate += r
        print(f'{name:26} {v:9.2f} {r:9.2f} {v+r:9.2f}')
    print(f'Total {volume:.2f} {rate:.2f} {volume+rate:.2f}')
    for index, reported in [(1,2618.9),(3,2864.8)]:
        assert isclose(sum(x[index]*x[-1] for x in rows.values()),reported)
    assert isclose(volume+rate,2864.8-2618.9)
def forecast(beta,shock_bp,ramp):
    # Flat FY25 average balances. 62% disclosed average used as proxy for
    # both non-term categories. Other pass-throughs are illustrative:
    # 50% asset yield, 100% short borrowing, other funding fixed.
    # Excludes balance migration, hedging changes and new business.
    factors = [0.50,beta,beta,0,1,0,0]
    monthly=[]
    for m in range(1,13):
        change = shock_bp/10000 * (m/12 if ramp else 1)
        monthly.append(sum(s*(j+b*f*change)/12 for (_,_,b,j,s),f in zip(rows.values(),factors)))
    return sum(monthly)
import csv
from pathlib import Path
bridge()
# Other income, other expenses, noninterest deposit costs, disclosed PPNR
for nii,inc,exp,cost,reported in [(2618.9,543.2,2025,693.2,1137.1),(2864.8,678.2,2111.7,630.5,1431.3)]:
    assert isclose(nii+inc-exp,reported)
print("Reported PPNR change",1431.3-1137.1,"expense excluding deposit costs change",(2111.7-630.5)-(2025-693.2))
with open(Path(__file__).with_name('scenarios.csv'),'w',newline='') as out:
    w=csv.writer(out)
    w.writerow(['bp','gradual','deposit_beta','noninterest_income_change','ex_deposit_expense_change','NII_m','PPNR_m','change_m'])
    for shock in [-100,100]:
        for ramp in [False,True]:
            for beta in [.62,.72]:
                for change in [0,-.10]:
                    for growth in [0,.05]:
                        n=forecast(beta,shock,ramp)
                        v=n+inc*(1+change)-cost-(exp-cost)*(1+growth)
                        row=[shock,ramp,beta,change,growth,round(n,3),round(v,3),round(v-reported,3)]
                        w.writerow(row)
                        if shock==100 and not ramp and beta==.72: print(row)
assert isclose(forecast(.62,0,False),nii)
