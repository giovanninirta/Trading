#!/usr/bin/env python3
"""
TEST CANDELE CON CODA LUNGA (martello / stella cadente) - Rev 1  (perpetui Kraken, 1h e 4h, uscita sui 15 min)
Solo la FORMA della candela, nessun indicatore:
  LONG  (martello)        coda INFERIORE >= K x corpo, >= W x ATR(14), >= 2 x coda superiore
  SHORT (stella cadente)  coda SUPERIORE >= K x corpo, >= W x ATR(14), >= 2 x coda inferiore
  K = 2 o 3; W = 0,5 o 1,0 ATR
  contesto (variante): "estremo10" = la punta della coda e' il minimo (martello) / massimo (stella) delle ultime 10 candele
INGRESSO alla chiusura della candela segnale; STOP 0,1 ATR oltre la punta della coda.
USCITA come Cecchino in R: pareggio a +1 R, trailing 1,5 R dal migliore prezzo, oltre +3 R + 0,10 R per R; nessun limite
       di tempo (tetto tecnico 30 giorni). Una posizione alla volta per moneta.
COSTI 0,07 % x2 + spread reale + 0,05 % ritardo + funding 0,01 %/8h. Portafoglio: rischio 0,75 %, max 5, leva 3.
METODO (fissato prima): scelta = miglior netto in PROVA sulle 13 liquide (almeno 40 operazioni in prova).
  PROMOSSA se sulle 17 NUOVE: netto > +0,05 R, netto senza le 10 migliori > 0, annuo > 0, calo >= -20 %,
  e netto > 0 nella VERIFICA delle 13 liquide.
Uso (nella cartella dati):  python ../test_candele_coda_rev1.py
"""
import bisect, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from misuratore_ritest_rev1 import carica, atr, MONETE, COSTO, FUNDING_ORA
from genetico_btc_guida_rev2 import spread, SPREAD_DEFAULT
from trailing_btc_guida_rev1 import scarica_15m
from test_intraday_rev1 import LIQUIDE, RITARDO, MIN_STOP, MAX_STOP
from verifica_monete_nuove_btc_guida_rev1 import quattro_ore
from test_rottura_ritest_rev1 import gestisci, blocca, misura, anni

NUOVE = [m for m in MONETE if m not in LIQUIDE]

class Moneta:
    def __init__(self, m, uno, q, sp):
        self.m, self.sp, self.Q = m, sp, q; self.QT = [x[0] for x in q]; self.tf = {}
        for ore, barre in ((1, uno), (4, quattro_ore(uno))):
            T = [b[0] for b in barre]; O = [b[1] for b in barre]; H = [b[2] for b in barre]; L = [b[3] for b in barre]; C = [b[4] for b in barre]
            self.tf[ore] = (T, O, H, L, C, atr(H, L, C))

def operazioni(M, ore, d, K, W, contesto):
    T, O, H, L, C, A = M.tf[ore]; D = ore * 3600; ops = []; i = 20
    while i < len(C) - 1:
        a = A[i - 1]; corpo = abs(C[i] - O[i]); sup = H[i] - max(O[i], C[i]); inf = min(O[i], C[i]) - L[i]
        coda, altra = (inf, sup) if d > 0 else (sup, inf)
        ok = a and coda >= K * max(corpo, 1e-12) and coda >= W * a and coda >= 2 * altra
        if ok and contesto == "estremo10":
            ok = (L[i] <= min(L[i - 10:i])) if d > 0 else (H[i] >= max(H[i - 10:i]))
        if not ok: i += 1; continue
        e = C[i]; stop = (L[i] - 0.1 * a) if d > 0 else (H[i] + 0.1 * a); R = (e - stop) * d
        if R <= 0 or not (MIN_STOP <= R / e <= MAX_STOP): i += 1; continue
        t_in = T[i] + D; b = bisect.bisect_left(M.QT, t_in)
        if b >= len(M.Q) - 1: break
        x, r = gestisci(M.Q, b, e, stop, R, d)
        pct = R / e; t_out = M.Q[x][0] + 900; h = (t_out - t_in) / 3600
        costo = (2 * COSTO + M.sp + RITARDO + FUNDING_ORA * h) / pct
        ops.append((t_in, t_out, M.m, d, pct, r - costo, r))
        i = max(i + 1, bisect.bisect_left(T, t_out))
    return ops

def main():
    SP = spread(); gruppi = {"13": [], "17": []}
    for nome, lista in (("13", LIQUIDE), ("17", NUOVE)):
        for m in lista:
            b = carica(m, 1)
            if not b or len(b) < 5000: continue
            q = scarica_15m(m, b[0][0], b[-1][0] + 3600)
            if len(q) >= 20000: gruppi[nome].append(Moneta(m, b, q, SP.get(m, SPREAD_DEFAULT)))
    liq = gruppi["13"]
    t0 = max(max(M.tf[1][0][0], M.Q[0][0]) for M in liq); t1 = min(min(M.tf[1][0][-1], M.Q[-1][0]) for M in liq)
    taglio = t0 + (t1 - t0) * 0.6; durata = (t1 - t0) / (365 * 86400)
    d_ = lambda t: time.strftime("%Y-%m-%d", time.gmtime(t))
    print(f"\n{len(liq)} liquide + {len(gruppi['17'])} nuove, dal {d_(t0)} al {d_(t1)}; prova fino al {d_(taglio)}.")
    print("lordo = R medio prima dei costi; netto/prova/verif = R medio dopo i costi; -top10 = senza le 10 migliori.\n")
    print(f"   {'':<40}{'---------------- 13 LIQUIDE ----------------':^61}   ||{'--------- 17 NUOVE ---------':^37}")
    print(f"   {'tf | lato | K | W | contesto':<40}{'op/a':>6}{'lordo':>8}{'netto':>8}{'prova':>8}{'verif':>8}{'-top10':>8}{'annuo':>8}{'calo':>7}"
          f"   ||{'op/a':>6}{'netto':>8}{'-top10':>8}{'annuo':>8}{'calo':>7}")
    righe = []
    for ore in (1, 4):
        for d in (1, -1):
            for K in (2, 3):
                for W in (0.5, 1.0):
                    for contesto in ("nessuno", "estremo10"):
                        sel = lambda g: blocca([o for M in gruppi[g] for o in operazioni(M, ore, d, K, W, contesto) if t0 <= o[0] <= t1])
                        a, b = misura(sel("13"), taglio, durata), misura(sel("17"), taglio, durata)
                        nome = f"{ore}h | {'LONG martello' if d > 0 else 'SHORT stella'} | {K} | {W} | {contesto}"
                        righe.append((nome, a, b))
                        print((f"   {nome:<40}{a['n']:>6.0f}{a['lordo']:>+8.3f}{a['netto']:>+8.3f}{a['prova']:>+8.3f}{a['verif']:>+8.3f}"
                               f"{a['s10']:>+8.3f}{a['annuo'] * 100:>+7.1f}%{a['calo'] * 100:>+6.0f}%   ||{b['n']:>6.0f}{b['netto']:>+8.3f}"
                               f"{b['s10']:>+8.3f}{b['annuo'] * 100:>+7.1f}%{b['calo'] * 100:>+6.0f}%").replace(".", ","), flush=True)
            print()
    valide = [r for r in righe if r[1]["npr"] >= 40]
    if not valide: print("Nessuna variante con almeno 40 operazioni in prova."); return
    nome, a, b = max(valide, key=lambda r: r[1]["prova"])
    a0, a1 = time.gmtime(t0).tm_year, time.gmtime(t1).tm_year
    print(f"=== SCELTA (miglior netto in PROVA sulle 13 liquide): {nome} ===")
    print(f"   anno per anno           " + "".join(f"{x:>8}" for x in range(a0, a1 + 1)))
    print(f"   13 liquide              {anni(a['curva'], a0, a1)}")
    print(f"   17 nuove                {anni(b['curva'], a0, a1)}")
    ok = b["netto"] > 0.05 and b["s10"] > 0 and b["annuo"] > 0 and b["calo"] >= -0.20 and a["verif"] > 0
    print((f"=== VERDETTO: 17 nuove netto {b['netto']:+.3f} R (> +0,05), senza 10 {b['s10']:+.3f} (> 0), annuo {b['annuo'] * 100:+.1f} % (> 0), "
           f"calo {b['calo'] * 100:.0f} % (>= -20); verifica 13 netto {a['verif']:+.3f} (> 0) -> {'PROMOSSA' if ok else 'BOCCIATA'} ===").replace(".", ","))

if __name__ == "__main__":
    main()
