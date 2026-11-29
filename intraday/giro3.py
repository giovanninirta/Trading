import itertools
from backtest import *
exec(open("giro1.py").read().split("R=[]")[0])
R=[]
for name,zs in [("dip",[2,2.5,3]),("vwap",[3,4,5]),("brk",[1,2]),("lead",[1.5,2,2.5])]:
    for z,(sl,tp),h in itertools.product(zs,[(2,2),(3,3)],[36,72]):
        S=mk(name,z,2 if name=="brk" else 1.5)
        a=run_maker(D,S,sl,tp,h,lo=sp["TRAIN"][0],hi=sp["TRAIN"][1]);b=run_maker(D,S,sl,tp,h,lo=sp["VALID"][0],hi=sp["VALID"][1])
        R.append((name,z,sl,tp,h,stats(a,days=days["TRAIN"]),stats(b,days=days["VALID"])))
R.sort(key=lambda r:-r[5]["pf"] if r[5]["n"]>150 else 0)
for r in R[:6]:print(fmt(f"{r[0]} z{r[1]} {r[2]}/{r[3]} h{r[4]} TR",r[5]));print(fmt("   VALID",r[6]))
