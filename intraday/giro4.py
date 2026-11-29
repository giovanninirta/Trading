import itertools
from backtest import *
D=load();sp=split(D["BTCUSDT"].index);F={s:feats(D[s],D["BTCUSDT"]) for s in D}
days={k:pd.date_range(*v,inclusive="left") for k,v in sp.items()}
def lead(z,lag,vr):
    return {s:(pd.Series(0,f.index) if s=="BTCUSDT" else ((f.bl>z).astype(int)-(f.bl<-z).astype(int))*(f.r6.abs()<lag)*(f.vr>vr)) for s,f in F.items()}
if __name__=="__main__":
    R=[]
    for z,lag,vr in itertools.product([1.5,2,2.5,3],[0.5,1.0],[0,1]):
        S=lead(z,lag,vr)
        for sl,tp in [(3,3),(2,3)]:
            a=run_maker(D,S,sl,tp,72,lo=sp["TRAIN"][0],hi=sp["TRAIN"][1]);b=run_maker(D,S,sl,tp,72,lo=sp["VALID"][0],hi=sp["VALID"][1])
            R.append((z,lag,vr,sl,tp,stats(a,days=days["TRAIN"]),stats(b,days=days["VALID"])))
    R.sort(key=lambda r:-r[5]["pf"] if r[5]["n"]>150 else 0)
    for r in R[:6]:print(fmt(f"z{r[0]} lag{r[1]} vr{r[2]} {r[3]}/{r[4]} TR",r[5]));print(fmt("   VALID",r[6]))
