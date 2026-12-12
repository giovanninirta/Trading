#!/usr/bin/env python3
"""
TEST TRE FAMIGLIE DI ANALISI TECNICA SU 4 ORE E 1 GIORNO - Rev 1  (perpetui Kraken, solo long, 29 monete)
Le uscite sono gestite sulle candele del timeframe: prima si controlla lo stop della candela precedente sul minimo della
candela (prudente), poi alla chiusura si aggiornano pareggio e trailing.

A) TREND FOLLOWING: chiusura sopra il massimo delle N candele precedenti (N 20 o 55); filtro BTC sopra la media di 50
   giorni (si/no). Stop 2 ATR; pareggio a +1 R; trailing a T ATR dal massimo (T 3 o 5). Nessun limite di tempo.
B) PULLBACK NEL TREND: chiusura sopra la media di 100 candele e RSI(2) sotto S (5 o 15); filtro BTC (si/no).
   Stop 2 ATR. Uscita "trail" (pareggio a +1 R, trailing 2 ATR) oppure "media5" (si chiude quando la chiusura torna
   sopra la media di 5 candele).
C) ROTAZIONE SULLA FORZA RELATIVA (solo giornaliero): ogni H giorni (7 o 14) si comprano le 3 monete con il rendimento
   degli ultimi L giorni (14 o 30) piu' alto di quello di BTC (e sopra quello di BTC); filtro BTC (si/no). Le monete
   che escono dalle prime 3 si vendono al ribilanciamento. Stop 2,5 ATR, pareggio a +1 R, trailing 3 ATR.
ATR 14 (Wilder). Costi 0,07 % x2 + spread reale + 0,05 % ritardo + funding. Rischio 0,75 %, max 5 posizioni, leva 3.

METODO (fissato prima): per ogni famiglia si sceglie la variante con il miglior netto in PROVA sulle 12 liquide
(almeno 30 operazioni in prova). PROMOSSA se sulle 17 NUOVE: netto > +0,05 R, senza le 10 migliori > 0, annuo > 0,
calo >= -20 %, netto almeno +0,05 R sopra il controllo a caso (stessa uscita, stessa frequenza; 20 estrazioni);
e netto > 0 nella VERIFICA delle 12 liquide.
Uso (nella cartella dati):  python ../test_tre_famiglie_rev1.py
"""
import bisect, calendar, os, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from misuratore_ritest_rev1 import carica, atr, COSTO, FUNDING_ORA
from genetico_btc_guida_rev1 import portafoglio
from genetico_btc_guida_rev2 import spread, SPREAD_DEFAULT
from verifica_monete_nuove_btc_guida_rev1 import LIQUIDE12, NUOVE

RITARDO, RISCHIO = 0.0005, 0.75

def aggrega(barre, ore):
    Lh, out, g = ore * 3600, [], []
    for b in barre:
        if g and g[0][0] // Lh != b[0] // Lh:
            if len(g) == ore: out.append((g[0][0] // Lh * Lh, g[0][1], max(x[2] for x in g), min(x[3] for x in g), g[-1][4]))
            g = []
        g.append(b)
    return out

def sma(C, n):
    out, acc = [None] * len(C), 0.0
    for i, x in enumerate(C):
        acc += x
        if i >= n: acc -= C[i - n]
        if i >= n - 1: out[i] = acc / n
    return out

def rsi(C, n):
    out, ag, al = [None] * len(C), None, None
    for i in range(1, len(C)):
        d = C[i] - C[i - 1]; g, l = max(d, 0), max(-d, 0)
        if ag is None: ag, al = g, l
        else: ag = (ag * (n - 1) + g) / n; al = (al * (n - 1) + l) / n
        if i >= n: out[i] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out

class Serie:
    def __init__(self, m, uno, ore, sp):
        b = aggrega(uno, ore); self.m, self.sp, self.ore = m, sp, ore
        self.T = [x[0] for x in b]; self.O = [x[1] for x in b]; self.H = [x[2] for x in b]; self.L = [x[3] for x in b]; self.C = [x[4] for x in b]
        self.A = atr(self.H, self.L, self.C); self.idx = {t: i for i, t in enumerate(self.T)}; self.c = {}
    def sma(self, n):
        if ("s", n) not in self.c: self.c[("s", n)] = sma(self.C, n)
        return self.c[("s", n)]
    def rsi(self, n):
        if ("r", n) not in self.c: self.c[("r", n)] = rsi(self.C, n)
        return self.c[("r", n)]
    def massimo_prec(self, n):
        if ("m", n) not in self.c:
            out = [None] * len(self.C)
            for i in range(n, len(self.C)): out[i] = max(self.H[i - n:i])
            self.c[("m", n)] = out
        return self.c[("m", n)]

def regime_ok(btc, t, attivo):
    """BTC sopra la media di 50 giorni all'ultima chiusura (stesso timeframe)."""
    if not attivo: return True
    j = btc.idx.get(t)
    if j is None: return False
    s = btc.sma(int(50 * 24 / btc.ore))[j]
    return s is not None and btc.C[j] > s

def esci(S, i, e, R, uscita, trail_atr, limite_i=None):
    """Uscita a livello di candela dal giorno dopo l'ingresso. Ritorna (indice, prezzo)."""
    H, L, C, O, A = S.H, S.L, S.C, S.O, S.A
    stop, best = e - R, e; s5 = S.sma(5) if uscita == "media5" else None
    for j in range(i + 1, len(C)):
        if L[j] <= stop: return j, min(stop, O[j])
        if limite_i is not None and j >= limite_i: return j, C[j]
        if uscita == "media5":
            if s5[j] is not None and C[j] > s5[j]: return j, C[j]
            continue
        best = max(best, H[j])
        if best - e >= R:                                          # pareggio a +1 R, poi trailing
            stop = max(stop, e, best - trail_atr * A[j])
    return len(C) - 1, C[-1]

def op(S, i, j, e, px, R):
    pct = R / e; ore = (S.T[j] - S.T[i]) * 1.0 / 3600
    lordo = (px - e) / R
    return (S.T[i] + S.ore * 3600, S.T[j] + S.ore * 3600, S.m, 1, pct, lordo - (2 * COSTO + S.sp + RITARDO + FUNDING_ORA * ore) / pct, lordo)

def fam_A(S, btc, N, filtro, trail, caso=None):
    M = S.massimo_prec(N); ops = []; i = 60
    while i < len(S.C) - 1:
        ok = (caso.random() < caso.p) if caso else (M[i] is not None and S.C[i] > M[i] and regime_ok(btc, S.T[i], filtro))
        if not ok or not S.A[i]: i += 1; continue
        e = S.C[i]; R = 2 * S.A[i]
        if not 0.003 <= R / e <= 0.25: i += 1; continue
        j, px = esci(S, i, e, R, "trail", trail); ops.append(op(S, i, j, e, px, R)); i = j + 1
    return ops

def fam_B(S, btc, soglia, uscita, filtro, caso=None):
    M100 = S.sma(100); R2 = S.rsi(2); ops = []; i = 110
    while i < len(S.C) - 1:
        ok = (caso.random() < caso.p) if caso else (M100[i] is not None and S.C[i] > M100[i] and R2[i] is not None and R2[i] < soglia
                                                     and regime_ok(btc, S.T[i], filtro))
        if not ok or not S.A[i]: i += 1; continue
        e = S.C[i]; R = 2 * S.A[i]
        if not 0.003 <= R / e <= 0.25: i += 1; continue
        j, px = esci(S, i, e, R, uscita, 2.0); ops.append(op(S, i, j, e, px, R)); i = j + 1
    return ops

def fam_C(serie, btc, L, H, filtro, caso=None):
    """Rotazione giornaliera: ribilancia ogni H giorni."""
    ops = []; T = btc.T; aperte = {}
    for k in range(max(L, 60), len(T) - 1, H):
        t = T[k]
        classifica = []
        for S in serie:
            i = S.idx.get(t)
            if i is None or i < L or not S.A[i]: continue
            rs = S.C[i] / S.C[i - L] - btc.C[k] / btc.C[k - L]
            classifica.append((rs, S, i))
        if caso: caso.shuffle(classifica); scelte = classifica[:3]
        else:
            classifica.sort(key=lambda x: -x[0]); scelte = [x for x in classifica[:3] if x[0] > 0]
        if not caso and not regime_ok(btc, t, filtro): scelte = []
        for rs, S, i in scelte:
            if S.m in aperte and aperte[S.m] > t: continue
            e = S.C[i]; R = 2.5 * S.A[i]
            if not 0.003 <= R / e <= 0.25: continue
            limite = S.idx.get(T[min(k + H, len(T) - 1)])
            j, px = esci(S, i, e, R, "trail", 3.0, limite)
            # se al ribilanciamento resta tra le prime 3 non la vendiamo: semplificazione -> si chiude e si riapre (costi pagati)
            o = op(S, i, j, e, px, R); ops.append(o); aperte[S.m] = o[1]
    return ops

class Caso(random.Random):
    def __init__(self, seme, p): super().__init__(seme); self.p = p

def media(v): return sum(v) / len(v) if v else 0.0

def misura(ops, taglio, durata):
    net = sorted(o[5] for o in ops)
    cap, calo, curva, fatte = portafoglio([o[:6] for o in ops], RISCHIO, 5, 3.0)
    nf = sorted(o[5] for o in fatte)
    return dict(n=len(fatte) / durata, npr=sum(1 for o in fatte if o[0] < taglio), lordo=media([o[6] for o in ops]),
                netto=media(nf), prova=media([o[5] for o in fatte if o[0] < taglio]), verif=media([o[5] for o in fatte if o[0] >= taglio]),
                s10=media(nf[:-10]), annuo=(cap ** (1 / durata) - 1) if cap > 0 else -1, calo=calo, curva=curva)

def riga(a):
    return (f"{a['n']:>5.0f}{a['lordo']:>+8.3f}{a['netto']:>+8.3f}{a['prova']:>+8.3f}{a['verif']:>+8.3f}{a['s10']:>+8.3f}"
            f"{a['annuo'] * 100:>+7.1f}%{a['calo'] * 100:>+6.0f}%").replace(".", ",")

def anni(curva, a0, a1):
    def val(t):
        x = 1.0
        for tt, c in curva:
            if tt <= t: x = c
            else: break
        return x
    return "".join(f"{(val(calendar.timegm((y + 1, 1, 1, 0, 0, 0))) / val(calendar.timegm((y, 1, 1, 0, 0, 0))) - 1) * 100:>+7.0f}%" for y in range(a0, a1 + 1))

def main():
    SP = spread(); uno = {m: carica(m, 1) for m in ["XBT"] + LIQUIDE12 + NUOVE}
    uno = {m: b for m, b in uno.items() if b and len(b) > 5000}
    serie = {ore: {m: Serie(m, b, ore, SP.get(m, SPREAD_DEFAULT)) for m, b in uno.items()} for ore in (4, 24)}
    btc = {ore: serie[ore].pop("XBT") for ore in (4, 24)}
    gruppi = {ore: {"12": [serie[ore][m] for m in LIQUIDE12 if m in serie[ore]], "17": [serie[ore][m] for m in NUOVE if m in serie[ore]]} for ore in (4, 24)}
    t0 = btc[24].T[0] + 120 * 86400; t1 = btc[24].T[-1]; taglio = t0 + (t1 - t0) * 0.6; durata = (t1 - t0) / (365 * 86400)
    a0, a1 = time.gmtime(t0).tm_year, time.gmtime(t1).tm_year
    d = lambda t: time.strftime("%Y-%m-%d", time.gmtime(t))
    print(f"\n{len(gruppi[24]['12'])} liquide + {len(gruppi[24]['17'])} nuove, dal {d(t0)} al {d(t1)}; prova fino al {d(taglio)}.")
    print("Colonne: op/a, lordo, netto (R per operazione dopo i costi), prova, verifica, senza le 10 migliori, annuo, calo.\n")
    testa = f"{'op/a':>5}{'lordo':>8}{'netto':>8}{'prova':>8}{'verif':>8}{'-top10':>8}{'annuo':>8}{'calo':>7}"
    famiglie = {
        "A trend": [((ore, N, f, tr), lambda g, ore=ore, N=N, f=f, tr=tr, c=None: [o for S in gruppi[ore][g] for o in fam_A(S, btc[ore], N, f, tr, c)])
                    for ore in (4, 24) for N in (20, 55) for f in (False, True) for tr in (3.0, 5.0)],
        "B pullback": [((ore, s, u, f), lambda g, ore=ore, s=s, u=u, f=f, c=None: [o for S in gruppi[ore][g] for o in fam_B(S, btc[ore], s, u, f, c)])
                       for ore in (4, 24) for s in (5, 15) for u in ("trail", "media5") for f in (False, True)],
        "C rotazione": [((24, L, H, f), lambda g, L=L, H=H, f=f, c=None: fam_C(gruppi[24][g], btc[24], L, H, f, c))
                        for L in (14, 30) for H in (7, 14) for f in (False, True)],
    }
    nomi = {"A trend": "tf {0}h | N {1} | BTC {2} | trail {3}", "B pullback": "tf {0}h | RSI2 < {1} | uscita {2} | BTC {3}",
            "C rotazione": "1g | forza {1} g | ogni {2} g | BTC {3}"}
    for fam, varianti in famiglie.items():
        print(f"=== {fam.upper()} ===")
        print(f"   {'variante':<38}{'---------------- 12 LIQUIDE ----------------':^61}  ||{'---- 17 NUOVE ----':^61}")
        print(f"   {'':<38}{testa}  ||{testa}")
        righe = []
        for par, f in varianti:
            filt = "si" if par[-1] is True or (fam == "A trend" and par[2]) else "no"
            nome = nomi[fam].format(par[0], par[1], par[2] if fam != "A trend" else ("si" if par[2] else "no"), par[3] if fam == "A trend" else ("si" if par[3] else "no"))
            a = misura([o for o in f("12") if t0 <= o[0] <= t1], taglio, durata)
            b = misura([o for o in f("17") if t0 <= o[0] <= t1], taglio, durata)
            righe.append((nome, a, b, par, f)); print(f"   {nome:<38}{riga(a)}  ||{riga(b)}", flush=True)
        valide = [r for r in righe if r[1]["npr"] >= 30]
        if not valide: print("   nessuna variante con almeno 30 operazioni in prova\n"); continue
        nome, a, b, par, f = max(valide, key=lambda r: r[1]["prova"])
        # controllo a caso sulle 17 nuove: stessa uscita e frequenza simile
        n_ops = len([o for o in f("17") if t0 <= o[0] <= t1]); ore = par[0]
        candele = sum(1 for S in gruppi[ore]["17"] for t in S.T if t0 <= t <= t1) if fam != "C rotazione" else 1
        caso = []
        for seme in range(20):
            if fam == "C rotazione":
                c = Caso(seme, 1.0); ops = fam_C(gruppi[24]["17"], btc[24], par[1], par[2], par[3], c)
            else:
                c = Caso(seme, n_ops / max(1, candele) * 1.5)
                ops = [o for S in gruppi[ore]["17"] for o in (fam_A(S, btc[ore], par[1], par[2], par[3], c) if fam == "A trend" else fam_B(S, btc[ore], par[1], par[2], par[3], c))]
            caso.append(misura([o for o in ops if t0 <= o[0] <= t1], taglio, durata))
        cc = media([x["netto"] for x in caso])
        ok = b["netto"] > 0.05 and b["s10"] > 0 and b["annuo"] > 0 and b["calo"] >= -0.20 and b["netto"] >= cc + 0.05 and a["verif"] > 0
        print(f"   SCELTA in prova: {nome}")
        print(f"      anno per anno {' '.join(str(y) for y in range(a0, a1 + 1))}:  12 liquide {anni(a['curva'], a0, a1)}  |  17 nuove {anni(b['curva'], a0, a1)}")
        print((f"   VERDETTO: 17 nuove netto {b['netto']:+.3f} (> +0,05), senza 10 {b['s10']:+.3f} (> 0), annuo {b['annuo'] * 100:+.1f} % (> 0), "
               f"calo {b['calo'] * 100:.0f} % (>= -20), a caso {cc:+.3f} (+0,05 in piu'); verifica 12 {a['verif']:+.3f} (> 0) -> "
               f"{'PROMOSSA' if ok else 'BOCCIATA'}\n").replace(".", ","), flush=True)

if __name__ == "__main__":
    main()
