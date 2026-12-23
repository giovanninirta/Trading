#!/usr/bin/env python3
"""
ALGORITMO GENETICO "FORMA DELLA CANDELA" SOLO SU BTC - Rev 1  (perpetuo PF_XBTUSD, uscite sulle candele da 15 min)
Validazione su SOL (PF_SOLUSD), mai vista dall'algoritmo.

GENI
  tf        durata candela: 1, 2, 4, 8, 24 ore
  lato      long / short
  coda      coda segnale: inferiore / superiore
  k_corpo   coda >= K x corpo: 0,5 - 5 passo 0,5
  w_atr     coda >= W x ATR: 0 - 2 passo 0,25
  corpo_max corpo <= X x ATR: nessuno, 0,2 - 2 passo 0,2
  colore    corpo qualsiasi / verde / rosso
  altra     coda opposta <= Y x coda segnale: 0,25 / 0,5 / 1 / nessuno
  atr_p     periodo ATR: 7, 10, 14, 20, 28
  trend     nessuno / su (chiusura sopra la media) / giu' (sotto)
  trend_p   periodo della media: 10 - 200 passo 10
  estremo   la punta della coda e' il minimo (coda inferiore) o massimo (superiore) delle ultime N candele: no, 5, 10, 20
  stop      stop oltre l'estremo della candela segnale dal lato opposto al trade: 0 - 0,5 ATR passo 0,1
            (long: sotto il minimo della candela; short: sopra il massimo)
  pari      pareggio a +X R: 0,5 - 2 passo 0,5
  trail     trailing a Y R dal migliore prezzo (oltre +3 R si allarga di 0,10 R per R): 1 - 3 passo 0,5
  tempo     uscita a tempo dopo N candele: nessuna, 2, 4, 8, 16, 32
INGRESSO alla chiusura della candela segnale. Una posizione alla volta. Costi: 0,07 % x2 + spread reale + 0,05 % + funding.
Rischio 0,75 % per operazione (portafoglio a una moneta, interesse composto).

METODO (fissato prima)
  - l'algoritmo vede SOLO la prova di BTC (primo 60 % del periodo)
  - voto = R netto medio senza le 10 migliori / deviazione x radice(n); almeno 40 operazioni; calo < -20 % = scartata
  - 3 corse con semi diversi
  - PROMOSSA se su SOL (tutto il periodo): netto > +0,05 R, senza le 10 migliori > 0, annuo > 0, calo >= -20 %,
    netto almeno +0,05 R sopra il controllo a caso (stesso lato, stessa uscita, stessa frequenza, ingresso in candele
    a caso con stop alla stessa distanza mediana in ATR; 30 estrazioni); e netto > 0 nella VERIFICA di BTC.
Uso (nella cartella dati):  python ../genetico_candele_btc_rev1.py
"""
import bisect, calendar, math, os, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from misuratore_ritest_rev1 import carica, atr, COSTO, FUNDING_ORA
from genetico_btc_guida_rev2 import spread, SPREAD_DEFAULT
from trailing_btc_guida_rev1 import scarica_15m

def passi(a, b, p): return [round(a + p * k, 4) for k in range(int(round((b - a) / p)) + 1)]
GENI = {"tf": [1, 2, 4, 8, 24], "lato": [1, -1], "coda": ["inf", "sup"], "k_corpo": passi(0.5, 5, 0.5), "w_atr": passi(0, 2, 0.25),
        "corpo_max": [None] + passi(0.2, 2.0, 0.2), "colore": ["qualsiasi", "verde", "rosso"], "altra": [0.25, 0.5, 1.0, None],
        "atr_p": [7, 10, 14, 20, 28], "trend": ["nessuno", "su", "giu"], "trend_p": passi(10, 200, 10), "estremo": [0, 5, 10, 20],
        "stop": passi(0, 0.5, 0.1), "pari": passi(0.5, 2.0, 0.5), "trail": passi(1.0, 3.0, 0.5), "tempo": [0, 2, 4, 8, 16, 32]}
RISCHIO, RITARDO, TETTO, MIN_OP = 0.0075, 0.0005, 30 * 96, 40
POP, GEN, ELITE, SEMI = 60, 35, 4, (1, 2, 3)

def aggrega(barre, ore):
    if ore == 1: return barre
    out, g, Lh = [], [], ore * 3600
    for b in barre:
        if g and g[0][0] // Lh != b[0] // Lh:
            if len(g) == ore: out.append((g[0][0] // Lh * Lh, g[0][1], max(x[2] for x in g), min(x[3] for x in g), g[-1][4]))
            g = []
        g.append(b)
    return out

class Moneta:
    def __init__(self, m, uno, q, sp):
        self.m, self.sp, self.Q, self.uno = m, sp, q, uno; self.QT = [x[0] for x in q]; self.c = {}
    def barre(self, tf):
        if ("b", tf) not in self.c:
            b = aggrega(self.uno, tf); self.c[("b", tf)] = ([x[0] for x in b], [x[1] for x in b], [x[2] for x in b], [x[3] for x in b], [x[4] for x in b])
        return self.c[("b", tf)]
    def atr(self, tf, p):
        if ("a", tf, p) not in self.c:
            T, O, H, L, C = self.barre(tf); self.c[("a", tf, p)] = atr(H, L, C, p)
        return self.c[("a", tf, p)]
    def sma(self, tf, p):
        if ("s", tf, p) not in self.c:
            C = self.barre(tf)[4]; out = [None] * len(C); acc = 0.0
            for i, x in enumerate(C):
                acc += x
                if i >= p: acc -= C[i - p]
                if i >= p - 1: out[i] = acc / p
            self.c[("s", tf, p)] = out
        return self.c[("s", tf, p)]

USCITE = {}
def esci(M, b, e, stop0, R, d, pari, trail, limite_t):
    chiave = (M.m, b, e, stop0, d, pari, trail, limite_t)
    if chiave in USCITE: return USCITE[chiave]
    Q = M.Q; stop, best = stop0, e; res = None
    for x in range(b, min(len(Q), b + TETTO)):
        t, o, h, l, c = Q[x]
        if limite_t and t >= limite_t: res = (x, (o - e) * d / R); break
        if (d > 0 and l <= stop) or (d < 0 and h >= stop):
            res = (x, ((min(stop, o) if d > 0 else max(stop, o)) - e) * d / R); break
        nuovo = h if d > 0 else l
        if (nuovo - best) * d > 0:
            best = nuovo; g = (best - e) * d / R
            if g >= pari:
                dist = trail + (0.10 * (g - 3.0) if g >= 3.0 else 0.0)
                cand = best - d * dist * R
                stop = max(stop, e, cand) if d > 0 else min(stop, e, cand)
    if res is None:
        x = min(len(Q), b + TETTO) - 1; res = (x, (Q[x][4] - e) * d / R)
    USCITE[chiave] = res
    return res

def segnale(g, O, H, L, C, A, S, i):
    a = A[i - 1]
    if not a: return False
    corpo = abs(C[i] - O[i]); sup = H[i] - max(O[i], C[i]); inf = min(O[i], C[i]) - L[i]
    coda, altra = (inf, sup) if g["coda"] == "inf" else (sup, inf)
    if coda < g["k_corpo"] * corpo or coda < g["w_atr"] * a or coda <= 0: return False
    if g["corpo_max"] is not None and corpo > g["corpo_max"] * a: return False
    if g["colore"] == "verde" and C[i] < O[i]: return False
    if g["colore"] == "rosso" and C[i] > O[i]: return False
    if g["altra"] is not None and altra > g["altra"] * coda: return False
    if g["trend"] != "nessuno":
        s = S[i]
        if s is None or (g["trend"] == "su" and C[i] <= s) or (g["trend"] == "giu" and C[i] >= s): return False
    n = g["estremo"]
    if n:
        if g["coda"] == "inf" and L[i] > min(L[i - n:i]): return False
        if g["coda"] == "sup" and H[i] < max(H[i - n:i]): return False
    return True

def simula(g, M, da, a_, casuali=None):
    """Ritorna la lista di operazioni (t_in, netto, lordo, R_in_ATR). casuali = (rng, frazione, stop_atr) per il controllo."""
    T, O, H, L, C = M.barre(g["tf"]); A = M.atr(g["tf"], g["atr_p"]); S = M.sma(g["tf"], g["trend_p"])
    D = g["tf"] * 3600; d = g["lato"]; ops = []
    i = max(bisect.bisect_left(T, da), 30)
    while i < len(C) - 1 and T[i] <= a_:
        if casuali:
            rng, fraz, satr = casuali
            ok = rng.random() < fraz
        else:
            ok = segnale(g, O, H, L, C, A, S, i)
        if not ok: i += 1; continue
        a = A[i]; e = C[i]
        if casuali: stop = e - d * satr * a
        else: stop = (L[i] - g["stop"] * a) if d > 0 else (H[i] + g["stop"] * a)
        R = (e - stop) * d
        if R <= 0 or not (0.002 <= R / e <= 0.15): i += 1; continue
        t_in = T[i] + D; b = bisect.bisect_left(M.QT, t_in)
        if b >= len(M.Q) - 1: break
        limite = t_in + g["tempo"] * D if g["tempo"] else 0
        x, r = esci(M, b, e, stop, R, d, g["pari"], g["trail"], limite)
        pct = R / e; t_out = M.Q[x][0] + 900; ore = (t_out - t_in) / 3600
        netto = r - (2 * COSTO + M.sp + RITARDO + FUNDING_ORA * ore) / pct
        ops.append((t_in, netto, r, R / a, t_out))
        i = max(i + 1, bisect.bisect_left(T, t_out))
    return ops

def media(v): return sum(v) / len(v) if v else 0.0

def curva(ops):
    cap, picco, calo, cur = 1.0, 1.0, 0.0, []
    for o in ops:
        cap *= 1 + RISCHIO * o[1]; picco = max(picco, cap); calo = min(calo, cap / picco - 1); cur.append((o[4], cap))
    return cap, calo, cur

def voto(ops):
    if len(ops) < MIN_OP: return -9.0
    _, calo, _ = curva(ops)
    if calo < -0.20: return -5.0 + calo
    v = sorted(o[1] for o in ops)[:-10]
    if len(v) < 5: return -9.0
    mu = media(v); sd = math.sqrt(sum((x - mu) ** 2 for x in v) / len(v)) or 1e-9
    return mu / sd * math.sqrt(len(v))

def chiave(g): return tuple(g[k] for k in GENI)

def evolvi(seme, valuta):
    rng = random.Random(seme)
    pop = [{k: rng.choice(v) for k, v in GENI.items()} for _ in range(POP)]
    for gen in range(GEN):
        pop.sort(key=valuta, reverse=True)
        if gen % 7 == 0 or gen == GEN - 1: print(f"   seme {seme} generazione {gen + 1:>2}: miglior voto {valuta(pop[0]):+.2f}", flush=True)
        nuova = [dict(x) for x in pop[:ELITE]]
        while len(nuova) < POP:
            a = max(rng.sample(pop, 3), key=valuta); b = max(rng.sample(pop, 3), key=valuta)
            f = {k: (a[k] if rng.random() < 0.5 else b[k]) for k in GENI}
            for k, vals in GENI.items():
                if rng.random() < 0.12:
                    i = vals.index(f[k])
                    f[k] = vals[max(0, min(len(vals) - 1, i + rng.choice((-2, -1, 1, 2))))] if rng.random() < 0.7 else rng.choice(vals)
            nuova.append(f)
        pop = nuova
    pop.sort(key=valuta, reverse=True)
    return pop

def descrivi(g):
    s = (f"{g['tf']}h | {'LONG' if g['lato'] > 0 else 'SHORT'} | coda {g['coda']} >= {g['k_corpo']} corpi e >= {g['w_atr']} ATR | "
         f"corpo {'<= ' + str(g['corpo_max']) + ' ATR' if g['corpo_max'] else 'libero'} | {g['colore']} | altra coda "
         f"{'<= ' + str(g['altra']) + ' x' if g['altra'] else 'libera'} | ATR {g['atr_p']} | trend {g['trend']}"
         f"{' (media ' + str(g['trend_p']) + ')' if g['trend'] != 'nessuno' else ''} | estremo {g['estremo'] or 'no'} | stop +{g['stop']} ATR | "
         f"pari {g['pari']} R | trail {g['trail']} R | tempo {str(g['tempo']) + ' candele' if g['tempo'] else 'no'}")
    return s.replace(".", ",")

def main():
    inizio = time.time(); SP = spread(); M = {}
    for m in ("XBT", "SOL"):
        b = carica(m, 1); q = scarica_15m(m, b[0][0], b[-1][0] + 3600)
        M[m] = Moneta(m, b, q, SP.get(m, SPREAD_DEFAULT))
    btc, sol = M["XBT"], M["SOL"]
    t0 = max(btc.uno[0][0], btc.Q[0][0]) + 60 * 86400; t1 = min(btc.uno[-1][0], btc.Q[-1][0]) - 3 * 86400
    taglio = t0 + (t1 - t0) * 0.6
    d = lambda t: time.strftime("%Y-%m-%d", time.gmtime(t))
    comb = 1
    for v in GENI.values(): comb *= len(v)
    print(f"\nBTC dal {d(t0)} al {d(t1)}. L'algoritmo vede solo la prova fino al {d(taglio)}. Validazione su SOL (tutto il periodo).")
    print(f"{len(GENI)} geni, {comb:.1e} combinazioni.\n")
    memo = {}
    def valuta(g):
        c = chiave(g)
        if c not in memo: memo[c] = voto(simula(g, btc, t0, taglio))
        return memo[c]
    finali = []
    for seme in SEMI:
        pop = evolvi(seme, valuta); finali += pop[:5]
        print(f"   seme {seme}: {descrivi(pop[0])}   [{len(memo)} combinazioni, {(time.time() - inizio) / 60:.0f} min]\n", flush=True)
    unici = {chiave(g): g for g in finali}
    migliori = sorted(unici.values(), key=valuta, reverse=True)[:6]
    anni_t = lambda a, b: (b - a) / (365 * 86400)
    def scheda(ops, a, b):
        cap, calo, cur = curva(ops); net = sorted(o[1] for o in ops); y = anni_t(a, b)
        return dict(n=len(ops) / y, lordo=media([o[2] for o in ops]), netto=media(net), s10=media(net[:-10]),
                    annuo=(cap ** (1 / y) - 1) if cap > 0 else -1, calo=calo, cur=cur)
    print("=== LE MIGLIORI ===")
    print(f"   {'':<6}{'voto':>6} | {'BTC prova: op/a netto annuo calo':^34} | {'BTC verifica: op/a netto annuo calo':^37} | {'SOL tutto: op/a lordo netto -top10 annuo calo':^48}")
    schede = []
    for k, g in enumerate(migliori):
        p, v, s = scheda(simula(g, btc, t0, taglio), t0, taglio), scheda(simula(g, btc, taglio, t1), taglio, t1), scheda(simula(g, sol, t0, t1), t0, t1)
        schede.append((g, p, v, s))
        print((f"   #{k + 1:<4}{valuta(g):>+6.2f} | {p['n']:>5.0f}{p['netto']:>+8.3f}{p['annuo'] * 100:>+8.1f}%{p['calo'] * 100:>+6.0f}%     | "
               f"{v['n']:>5.0f}{v['netto']:>+8.3f}{v['annuo'] * 100:>+8.1f}%{v['calo'] * 100:>+6.0f}%        | {s['n']:>5.0f}{s['lordo']:>+8.3f}{s['netto']:>+8.3f}"
               f"{s['s10']:>+8.3f}{s['annuo'] * 100:>+8.1f}%{s['calo'] * 100:>+6.0f}%").replace(".", ","))
        print(f"      {descrivi(g)}")
    g, p, v, s = schede[0]
    # controllo a caso su SOL: stessa frequenza, stesso lato e uscita, stop alla distanza mediana in ATR
    ops_sol = simula(g, sol, t0, t1)
    T = sol.barre(g["tf"])[0]; n_candele = sum(1 for t in T if t0 <= t <= t1)
    satr = sorted(o[3] for o in ops_sol)[len(ops_sol) // 2] if ops_sol else 1.0
    fraz = len(ops_sol) / max(1, n_candele) * 1.3
    caso = [scheda(simula(g, sol, t0, t1, (random.Random(x), fraz, satr)), t0, t1) for x in range(30)]
    cc = {k: media([c[k] for c in caso]) for k in ("n", "netto", "annuo", "calo")}
    print((f"\n   controllo a caso su SOL (#1, 30 estrazioni): {cc['n']:.0f} op/a, netto {cc['netto']:+.3f} R, annuo {cc['annuo'] * 100:+.1f} %, "
           f"calo {cc['calo'] * 100:.0f} %").replace(".", ","))
    a0, a1 = time.gmtime(t0).tm_year, time.gmtime(t1).tm_year
    def anni(cur):
        def val(t):
            x = 1.0
            for tt, c in cur:
                if tt <= t: x = c
                else: break
            return x
        return "".join(f"{(val(calendar.timegm((y + 1, 1, 1, 0, 0, 0))) / val(calendar.timegm((y, 1, 1, 0, 0, 0))) - 1) * 100:>+7.1f}%" for y in range(a0, a1 + 1))
    print(f"\n   anno per anno (#1)  " + "".join(f"{y:>8}" for y in range(a0, a1 + 1)))
    print(f"   BTC                   {anni(scheda(simula(g, btc, t0, t1), t0, t1)['cur'])}".replace(".", ","))
    print(f"   SOL                   {anni(s['cur'])}".replace(".", ","))
    ok = s["netto"] > 0.05 and s["s10"] > 0 and s["annuo"] > 0 and s["calo"] >= -0.20 and s["netto"] >= cc["netto"] + 0.05 and v["netto"] > 0
    print((f"\n=== VERDETTO #1: SOL netto {s['netto']:+.3f} R (> +0,05), senza 10 {s['s10']:+.3f} (> 0), annuo {s['annuo'] * 100:+.1f} % (> 0), "
           f"calo {s['calo'] * 100:.0f} % (>= -20), caso {cc['netto']:+.3f} (serve +0,05 in piu'); BTC verifica netto {v['netto']:+.3f} (> 0) -> "
           f"{'PROMOSSA' if ok else 'BOCCIATA'} ===").replace(".", ","))
    print(f"Tempo totale {(time.time() - inizio) / 60:.0f} minuti.")

if __name__ == "__main__":
    main()
