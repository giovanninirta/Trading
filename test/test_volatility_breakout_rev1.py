#!/usr/bin/env python3
"""
TEST "VOLATILITY BREAKOUT & TREND FOLLOWING" - Rev 1  (perpetui Kraken BTC e SOL, candele da 15 min)
Stessa logica dell'EA mt5/VolatilityBreakoutEA.mq5, riscritta per il nostro sistema di test:
  decisioni SOLO alla chiusura della candela (barra [1]); ingresso al prezzo di chiusura (= apertura della successiva);
  stop controllato dentro la candela (come un ordine stop del broker); orari in UTC.
INGRESSO (candela chiusa i):
  ora (di apertura della nuova candela) in [start, end) e prima della chiusura forzata
  ATR_veloce / ATR_lento < ratio_max (compressione di volatilita')
  LONG : chiusura > massimo delle Donchian candele prima (escluso i), ADX > adx_min e in salita, corpo verde > 0,5 ATR
  SHORT: chiusura < minimo delle Donchian candele prima, ADX > adx_min e in salita, corpo rosso > 0,5 ATR
GESTIONE (alla chiusura di ogni candela): chiusura forzata dall'ora force_close (UTC); breakeven quando la chiusura supera
  l'ingresso di be x ATR (SL a ingresso +/- spread); poi Chandelier: massimo (minimo) delle ultime N candele -/+ mult x ATR;
  lo stop si muove solo a favore. Stop iniziale sl x ATR. Una posizione alla volta.
COSTI 0,07 % x2 + spread reale + 0,02 % slippage + funding 0,01 %/8h. Rischio 1 % per operazione (input dell'EA).

PARTE 1: parametri di default dell'EA su BTC (prova = primo 60 %, verifica = ultimo 40 %) e su SOL.
PARTE 2: algoritmo genetico sugli input dell'EA (+ timeframe 15 min / 1 h), SOLO sulla prova di BTC.
  voto = R netto senza le 10 migliori / deviazione x radice(n); almeno 40 operazioni; calo < -20 % = scartata.
  PROMOSSA se: verifica BTC netto > 0 e su SOL (tutto il periodo) netto > +0,05 R, senza le 10 migliori > 0,
  annuo > 0, calo >= -20 %.
Uso (nella cartella dati):  python ../test_volatility_breakout_rev1.py
"""
import calendar, math, os, random, sys, time
from collections import deque
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from misuratore_ritest_rev1 import COSTO, FUNDING_ORA
from genetico_btc_guida_rev2 import spread, SPREAD_DEFAULT
from trailing_btc_guida_rev1 import scarica_15m

RISCHIO, SLIP = 0.01, 0.0002
DEFAULT = dict(tf=15, atr_fast=14, atr_slow=100, ratio_max=0.75, donchian=20, adx_p=14, adx_min=22.0, sl=2.0, be=1.5,
               ch_p=10, ch_mult=2.5, start=8, end=16, force=21)
def passi(a, b, p): return [round(a + p * k, 4) for k in range(int(round((b - a) / p)) + 1)]
GENI = {"tf": [15, 60], "atr_fast": [7, 10, 14, 20, 28], "atr_slow": passi(50, 200, 25), "ratio_max": passi(0.5, 1.5, 0.05),
        "donchian": passi(10, 60, 5), "adx_p": [7, 10, 14, 20, 28], "adx_min": passi(10, 35, 2.5), "sl": passi(1.0, 3.0, 0.25),
        "be": passi(0.5, 3.0, 0.25), "ch_p": passi(5, 30, 5), "ch_mult": passi(1.5, 4.0, 0.25), "start": list(range(24)),
        "end": list(range(1, 25)), "force": [-1] + list(range(24))}
POP, GEN, ELITE, SEMI, MIN_OP = 50, 30, 4, (1, 2, 3), 40

def aggrega(q, minuti):
    if minuti == 15: return q
    L, out, g, n = minuti * 60, [], [], minuti // 15
    for b in q:
        if g and g[0][0] // L != b[0] // L:
            if len(g) == n: out.append((g[0][0] // L * L, g[0][1], max(x[2] for x in g), min(x[3] for x in g), g[-1][4]))
            g = []
        g.append(b)
    return out

def wilder(x, n):
    out, a = [None] * len(x), None
    for i, v in enumerate(x):
        if v is None: continue
        a = v if a is None else (a * (n - 1) + v) / n
        out[i] = a
    return out

class Serie:
    def __init__(self, nome, q, sp):
        self.nome, self.sp, self.q, self.c = nome, sp, q, {}
    def b(self, tf):
        if ("b", tf) not in self.c:
            x = aggrega(self.q, tf)
            self.c[("b", tf)] = tuple([y[k] for y in x] for k in range(5))
        return self.c[("b", tf)]
    def atr(self, tf, n):
        if ("a", tf, n) not in self.c:
            T, O, H, L, C = self.b(tf)
            tr = [H[0] - L[0]] + [max(H[i] - L[i], abs(H[i] - C[i - 1]), abs(L[i] - C[i - 1])) for i in range(1, len(C))]
            self.c[("a", tf, n)] = wilder(tr, n)
        return self.c[("a", tf, n)]
    def adx(self, tf, n):
        if ("x", tf, n) not in self.c:
            T, O, H, L, C = self.b(tf); N = len(C)
            pdm = [0.0] * N; mdm = [0.0] * N; tr = [H[0] - L[0]] + [0.0] * (N - 1)
            for i in range(1, N):
                up, dn = H[i] - H[i - 1], L[i - 1] - L[i]
                pdm[i] = up if up > dn and up > 0 else 0.0; mdm[i] = dn if dn > up and dn > 0 else 0.0
                tr[i] = max(H[i] - L[i], abs(H[i] - C[i - 1]), abs(L[i] - C[i - 1]))
            a, p, m = wilder(tr, n), wilder(pdm, n), wilder(mdm, n)
            dx = [None] * N
            for i in range(N):
                if a[i]:
                    pdi, mdi = 100 * p[i] / a[i], 100 * m[i] / a[i]
                    dx[i] = 100 * abs(pdi - mdi) / (pdi + mdi) if pdi + mdi > 0 else 0.0
            self.c[("x", tf, n)] = wilder(dx, n)
        return self.c[("x", tf, n)]
    def estremi(self, tf, n, incluso):
        """Max H e min L su n candele: incluso=False -> [i-n, i-1] (Donchian); True -> [i-n+1, i] (Chandelier)."""
        k = ("e", tf, n, incluso)
        if k not in self.c:
            T, O, H, L, C = self.b(tf); N = len(C); mx, mn = [None] * N, [None] * N; qh, ql = deque(), deque()
            for i in range(N):
                while qh and H[qh[-1]] <= H[i]: qh.pop()
                qh.append(i)
                while ql and L[ql[-1]] >= L[i]: ql.pop()
                ql.append(i)
                while qh[0] <= i - n: qh.popleft()
                while ql[0] <= i - n: ql.popleft()
                if i >= n - 1:
                    j = i + 1 if not incluso else i            # Donchian per la candela i+1
                    if j < N:
                        mx[j], mn[j] = H[qh[0]], L[ql[0]]
            self.c[k] = (mx, mn)
        return self.c[k]

def finestra(h, start, end):
    return (start <= h < end) if start < end else (h >= start or h < end)

def simula(g, S, da, a_):
    T, O, H, L, C = S.b(g["tf"]); D = g["tf"] * 60; N = len(C)
    AF, AS, X = S.atr(g["tf"], g["atr_fast"]), S.atr(g["tf"], g["atr_slow"]), S.adx(g["tf"], g["adx_p"])
    DU, DL = S.estremi(g["tf"], g["donchian"], False); CU, CL = S.estremi(g["tf"], g["ch_p"], True)
    sp_px = S.sp                                          # spread relativo (per il breakeven)
    ops, pos = [], None
    i0 = next((i for i in range(N) if T[i] >= da), N)
    for i in range(max(i0, 2), N):
        if T[i] > a_: break
        # 1) stop dentro la candela i (stop fissato alla chiusura precedente)
        if pos:
            d = pos["d"]
            if (d > 0 and L[i] <= pos["sl"]) or (d < 0 and H[i] >= pos["sl"]):
                px = min(pos["sl"], O[i]) if d > 0 else max(pos["sl"], O[i])
                ops.append(chiudi(pos, px, T[i] + D, S)); pos = None
        ora = time.gmtime(T[i] + D).tm_hour                # ora all'apertura della nuova candela
        a = AF[i]
        if not a or AS[i] is None or X[i] is None or X[i - 1] is None: continue
        # 2) gestione alla chiusura della candela i
        if pos:
            d = pos["d"]; e = pos["e"]
            if g["force"] >= 0 and ora >= g["force"]:
                ops.append(chiudi(pos, C[i], T[i] + D, S)); pos = None; continue
            be_fatto = (pos["sl"] - e) * d >= 0
            if not be_fatto and (C[i] - e) * d >= g["be"] * a:
                pos["sl"] = e + d * e * sp_px; be_fatto = True
            if be_fatto and CU[i] is not None:
                ch = CU[i] - g["ch_mult"] * a if d > 0 else CL[i] + g["ch_mult"] * a
                if (ch - pos["sl"]) * d > 0: pos["sl"] = ch
            continue                                       # max 1 posizione
        # 3) ingresso
        if not finestra(ora, g["start"], g["end"]): continue
        if g["force"] >= 0 and ora >= g["force"]: continue
        if AF[i] / AS[i] >= g["ratio_max"] or DU[i] is None: continue
        if not (X[i] > g["adx_min"] and X[i] > X[i - 1]): continue
        d = 1 if (C[i] > DU[i] and C[i] - O[i] > 0.5 * a) else (-1 if (C[i] < DL[i] and O[i] - C[i] > 0.5 * a) else 0)
        if d == 0: continue
        e = C[i]; R = g["sl"] * a
        if not (0.001 <= R / e <= 0.15): continue
        pos = dict(d=d, e=e, sl=e - d * R, R=R, t=T[i] + D)
    if pos: ops.append(chiudi(pos, C[min(i, N - 1)], T[min(i, N - 1)] + D, S))
    return ops

def chiudi(pos, px, t, S):
    lordo = (px - pos["e"]) * pos["d"] / pos["R"]; pct = pos["R"] / pos["e"]; ore = (t - pos["t"]) / 3600
    netto = lordo - (2 * COSTO + S.sp + SLIP + FUNDING_ORA * ore) / pct
    return (pos["t"], netto, lordo, t)

def media(v): return sum(v) / len(v) if v else 0.0

def scheda(ops, da, a_):
    cap, picco, calo, cur = 1.0, 1.0, 0.0, []
    for o in ops:
        cap *= 1 + RISCHIO * o[1]; picco = max(picco, cap); calo = min(calo, cap / picco - 1); cur.append((o[3], cap))
    y = (a_ - da) / (365 * 86400); net = sorted(o[1] for o in ops)
    return dict(n=len(ops) / y, lordo=media([o[2] for o in ops]), netto=media(net), s10=media(net[:-10]), vinte=media([1 if x > 0 else 0 for x in net]) * 100,
                annuo=(cap ** (1 / y) - 1) if cap > 0 else -1, calo=calo, cur=cur)

def voto(ops):
    if len(ops) < MIN_OP: return -9.0
    calo = scheda(ops, 0, 365 * 86400)["calo"]
    if calo < -0.20: return -5.0 + calo
    v = sorted(o[1] for o in ops)[:-10]
    if len(v) < 5: return -9.0
    mu = media(v); sd = math.sqrt(sum((x - mu) ** 2 for x in v) / len(v)) or 1e-9
    return mu / sd * math.sqrt(len(v))

def riga(s):
    return (f"{s['n']:>6.0f}{s['vinte']:>6.0f}%{s['lordo']:>+8.3f}{s['netto']:>+8.3f}{s['s10']:>+8.3f}{s['annuo'] * 100:>+8.1f}%{s['calo'] * 100:>+6.0f}%").replace(".", ",")

def anni(cur, a0, a1):
    def val(t):
        x = 1.0
        for tt, c in cur:
            if tt <= t: x = c
            else: break
        return x
    return "".join(f"{(val(calendar.timegm((y + 1, 1, 1, 0, 0, 0))) / val(calendar.timegm((y, 1, 1, 0, 0, 0))) - 1) * 100:>+7.1f}%" for y in range(a0, a1 + 1)).replace(".", ",")

def chiave(g): return tuple(g[k] for k in GENI)

def descrivi(g):
    return (f"{g['tf']} min | ATR {g['atr_fast']}/{g['atr_slow']} < {g['ratio_max']} | Donchian {g['donchian']} | ADX {g['adx_p']} > {g['adx_min']} | "
            f"SL {g['sl']} ATR | BE {g['be']} ATR | Chandelier {g['ch_p']} x {g['ch_mult']} | ingressi {g['start']}-{g['end']} UTC | "
            f"chiusura {('ore ' + str(g['force'])) if g['force'] >= 0 else 'no'}").replace(".", ",")

def main():
    inizio = time.time(); SP = spread()
    btc = Serie("BTC", scarica_15m("XBT", 0, 1), SP.get("XBT", SPREAD_DEFAULT)); sol = Serie("SOL", scarica_15m("SOL", 0, 1), SP.get("SOL", SPREAD_DEFAULT))
    t0 = max(btc.q[0][0], sol.q[0][0]) + 30 * 86400; t1 = min(btc.q[-1][0], sol.q[-1][0])
    taglio = t0 + (t1 - t0) * 0.6; a0, a1 = time.gmtime(t0).tm_year, time.gmtime(t1).tm_year
    d = lambda t: time.strftime("%Y-%m-%d", time.gmtime(t))
    print(f"\nDal {d(t0)} al {d(t1)}; prova BTC fino al {d(taglio)}. Rischio 1 % per operazione. Orari UTC.")
    print(f"Spread usati: BTC {btc.sp * 100:.3f} %, SOL {sol.sp * 100:.3f} %.\n".replace(".", ","))
    testa = f"{'op/a':>6}{'vinte':>7}{'lordo':>8}{'netto':>8}{'-top10':>8}{'annuo':>9}{'calo':>7}"
    print("=== PARTE 1: parametri di default dell'EA ===")
    print(f"   {'':<20}{testa}")
    for nome, S, da, a_ in (("BTC prova", btc, t0, taglio), ("BTC verifica", btc, taglio, t1), ("BTC tutto", btc, t0, t1), ("SOL tutto", sol, t0, t1)):
        s = scheda(simula(DEFAULT, S, da, a_), da, a_); print(f"   {nome:<20}{riga(s)}")
        if nome.endswith("tutto"): print(f"      anno per anno {' '.join(str(y) for y in range(a0, a1 + 1))}:{anni(s['cur'], a0, a1)}")
    print(f"\n=== PARTE 2: algoritmo genetico sugli input dell'EA, solo sulla prova di BTC ===")
    memo = {}
    def valuta(g):
        c = chiave(g)
        if c not in memo: memo[c] = voto(simula(g, btc, t0, taglio))
        return memo[c]
    finali = []
    for seme in SEMI:
        rng = random.Random(seme)
        pop = [dict(DEFAULT)] + [{k: rng.choice(v) for k, v in GENI.items()} for _ in range(POP - 1)]
        for gen in range(GEN):
            pop.sort(key=valuta, reverse=True)
            if gen % 6 == 0 or gen == GEN - 1: print(f"   seme {seme} generazione {gen + 1:>2}: miglior voto {valuta(pop[0]):+.2f}", flush=True)
            nuova = [dict(x) for x in pop[:ELITE]]
            while len(nuova) < POP:
                a = max(rng.sample(pop, 3), key=valuta); b = max(rng.sample(pop, 3), key=valuta)
                f = {k: (a[k] if rng.random() < 0.5 else b[k]) for k in GENI}
                for k, vals in GENI.items():
                    if rng.random() < 0.12:
                        j = min(range(len(vals)), key=lambda x: abs(vals[x] - f[k]) if isinstance(f[k], (int, float)) else 0)
                        f[k] = vals[max(0, min(len(vals) - 1, j + rng.choice((-2, -1, 1, 2))))] if rng.random() < 0.7 else rng.choice(vals)
                nuova.append(f)
            pop = nuova
        pop.sort(key=valuta, reverse=True); finali += pop[:4]
        print(f"   seme {seme}: {descrivi(pop[0])}   [{len(memo)} combinazioni, {(time.time() - inizio) / 60:.0f} min]\n", flush=True)
    migliori = sorted({chiave(g): g for g in finali}.values(), key=valuta, reverse=True)[:5]
    print(f"   {'':<8}{'voto':>6} | {'BTC prova':^52} | {'BTC verifica':^52} | {'SOL tutto':^52}")
    print(f"   {'':<8}{'':>6} | {testa:<52} | {testa:<52} | {testa:<52}")
    sch = []
    for k, g in enumerate(migliori):
        p, v, s = scheda(simula(g, btc, t0, taglio), t0, taglio), scheda(simula(g, btc, taglio, t1), taglio, t1), scheda(simula(g, sol, t0, t1), t0, t1)
        sch.append((g, p, v, s))
        print(f"   #{k + 1:<7}{valuta(g):>+6.2f} | {riga(p):<52} | {riga(v):<52} | {riga(s):<52}")
        print(f"      {descrivi(g)}")
    g, p, v, s = sch[0]
    print(f"\n   anno per anno (#1)   {' '.join(str(y) for y in range(a0, a1 + 1))}")
    print(f"   BTC                {anni(scheda(simula(g, btc, t0, t1), t0, t1)['cur'], a0, a1)}")
    print(f"   SOL                {anni(s['cur'], a0, a1)}")
    ok = v["netto"] > 0 and s["netto"] > 0.05 and s["s10"] > 0 and s["annuo"] > 0 and s["calo"] >= -0.20
    print((f"\n=== VERDETTO #1: BTC verifica netto {v['netto']:+.3f} R (> 0); SOL netto {s['netto']:+.3f} (> +0,05), senza 10 {s['s10']:+.3f} (> 0), "
           f"annuo {s['annuo'] * 100:+.1f} % (> 0), calo {s['calo'] * 100:.0f} % (>= -20) -> {'PROMOSSA' if ok else 'BOCCIATA'} ===").replace(".", ","))
    print(f"Tempo totale {(time.time() - inizio) / 60:.0f} minuti.")

if __name__ == "__main__":
    main()
