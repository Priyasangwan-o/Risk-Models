from pathlib import Path
from math import isclose
from itertools import permutations
import csv
# Fictional performing, unguaranteed US residential mortgage pools, fixed rate, 15 years left.
# LTV band, current balance, coupon, annual conditional PD, LGD, annual prepayment rate.
pools=[('Below 70%',50e6,.05,.003,.10,.10),('70-85%',35e6,.055,.007,.20,.08),
       ('Above 85%',15e6,.06,.015,.35,.06)]
drivers=['Default probability','Loss severity','Slower prepayments']
def model(active=(), groups=pools):
    losses=[]; year_one=0; end_year=0
    for label,b0,c,pd,lgd,cpr in groups:
        b=b0; loss=0; out=0
        for t in range(1,181):
            # 2-year shock, 12 monthly steps back to assumed baseline.
            s=min(1,max(0,(36-t)/12))
            i=c/12
            scheduled=b if t==180 else b*i/((1+i)**(181-t)-1)
            ead=b-scheduled
            default=ead*(1-(1-pd*(1+1.5*s*(0 in active)))**(1/12))
            prepaid=(ead-default)*(1-(1-cpr*(1-.5*s*(2 in active)))**(1/12))
            charge=default*(lgd+.10*s*(1 in active))
            loss+=charge
            if t<=12: year_one+=charge
            b=ead-default-prepaid
            if t==12: end_year+=b
            out+=scheduled+default+prepaid
            assert b>=-1e-6 and 0<=charge<=default+1e-6
        assert isclose(out,b0,abs_tol=.01) and abs(b)<.01
        losses.append(loss)
    return sum(losses),losses,year_one,end_year
base,x,y1,b1=model()
stress,y,y2,b2=model(range(3))
# Average marginal effect over all six orders so interactions are shared.
parts=[0.]*3
for order in permutations(range(3)):
    prev=base
    for k,j in enumerate(order):
        now=model(order[:k+1])[0]
        parts[j]+=(now-prev)/6
        prev=now
assert isclose(sum(parts),stress-base,abs_tol=.01)
p=Path(__file__).parent
total=sum(r[1] for r in pools)
average=lambda j: sum(r[1]*r[j] for r in pools)/total
one=[('Pooled',total,*[average(i) for i in range(2,6)])]
with open(p/'mortgage_checks.csv','w') as file:
    w=csv.writer(file)
    w.writerow(['scenario','pooled','segmented','difference','gap_share_of_segmented','high_ltv_loss_share'])
    for k in range(8):
        active=[j for j in range(3) if k & (1<<j)]
        a=model(active,one)[0]
        b,segments,*_=model(active)
        w.writerow([' + '.join(drivers[j] for j in active) or 'Baseline',a,b,b-a,1-a/b,segments[2]/b])
        if k in (0,7):print(a,b,b-a,1-a/b,segments[2]/b)
print('Increment from PD, LGD, prepayment',parts)
# Separate replication via annuity balances and conditional survival
for active in [[],[0,1,2]]:
    for j,(_,initial,coupon,pd,lgd,cpr) in enumerate(pools):
        q=1+coupon/12
        survived=1
        amount=0
        for m in range(1,181):
            scale=min(1,max(0,(36-m)/12)) if active else 0
            left=initial*(q**180-q**m)/(q**180-1)
            performing=(1-pd*(1+1.5*scale))**(1/12)
            amount+=left*survived*(1-performing)*(lgd+.1*scale)
            survived*=performing*(1-cpr*(1-.5*scale))**(1/12)
        assert abs(amount-model(active)[1][j])<.01
print('Six replication checks passed')
