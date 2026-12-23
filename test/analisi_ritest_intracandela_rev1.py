#!/usr/bin/env python3
"""
RITEST DENTRO LA CANDELA DI ROTTURA - Rev 1  (perpetui Kraken, 29 monete, solo LONG)
Idea dell'utente: quando una candela chiude sopra il massimo, guardare DENTRO la candela con un timeframe piu' piccolo
se il prezzo ha gia' fatto il ritest: prima una candela piccola CHIUDE sopra il livello, poi una successiva (sempre
dentro la stessa candela grande) torna a toccarlo (minimo <= livello + 0,1 ATR) e la candela grande chiude sopra.
Timeframe: candela GIORNALIERA (dentro: candele da 1 ora) e candela da 4 ORE (dentro: candele da 15 minuti).
Rottura: chiusura sopra il massimo delle 20 candele precedenti, sopra la media 200 dello stesso timeframe.
Uscita: stop 2 ATR, pareggio a +1 R, trailing 5 ATR. Una posizione alla volta per moneta (sui segnali "subito").
Varianti sugli STESSI segnali:
  A subito sempre (riferimento)
  B entra subito SOLO se il ritest e' gia' avvenuto dentro la candela, altrimenti salta
  C entra subito SOLO se il ritest NON e' avvenuto dentro la candela, altrimenti salta
  D ritest gia' fatto -> entra subito; ritest non fatto -> ordine limite sul livello (10 candele, annullato se la
    chiusura scende 1 ATR sotto il livello; stop 1 ATR sotto il livello)
  E ritest gia' fatto -> aspetta un nuovo ritest (ordine limite come sopra); ritest non fatto -> entra subito
Costi perpetui: 0,07 % x2 + spread reale + 0,05 % + funding 0,01 %/8h (circa 11 % annuo, pagato dai long).
Scoperta = 12 liquide, primi 60 % del periodo; conferma = 17 nuove (tutto) + 12 liquide (ultimo 40 %).
R per segnale = somma degli R / numero di segnali (i segnali saltati o non eseguiti valgono 0).
Uso (nella cartella dati):  python ../analisi_ritest_intracandela_rev1.py
"""
import bisect, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from misuratore_ritest_rev1 import carica, atr, COSTO, FUNDING_ORA
from genetico_btc_guida_rev2 import spread, SPREAD_DEFAULT
from trailing_btc_guida_rev1 import scarica_15m
from verifica_monete_nuove_btc_guida_rev1 import LIQUIDE12, NUOVE
import test_universale_rev1 as U

N, TRAIL, W = 20, 5.0, 10

def aggrega(barre, sec):
    out, g, n = [], [], None
    for b in barre:
        if g and g[0][0] // sec != b[0] // sec:
            out.append((g[0][0] // sec * sec, g[0][1], max(x[2] for x in g), min(x[3] for x in g), g[-1][4], len(g))); g = []
        g.append(b)
    return out

class Serie:
    """Candele grandi con l'elenco delle candele piccole al loro interno."""
    def __init__(self, nome, piccole, sec, sp):
        self.nome, self.sp, self.sec = nome, sp, sec
        dentro = {}
        for b in piccole: dentro.setdefault(b[0] // sec * sec, []).append(b)
        attese = sec // (piccole[1][0] - piccole[0][0]) if len(piccole) > 1 else 1
        grandi = [g for g in aggrega(piccole, sec) if g[5] == attese]
        self.T = [g[0] for g in grandi]; self.O = [g[1] for g in grandi]; self.H = [g[2] for g in grandi]
        self.L = [g[3] for g in grandi]; self.C = [g[4] for g in grandi]; self.A = atr(self.H, self.L, self.C)
        self.dentro = [dentro[t] for t in self.T]; self.c = {}
    def sma(self, n):
        if ("s", n) not in self.c: self.c[("s", n)] = U.sma(self.C, n)
        return self.c[("s", n)]

def ritest_dentro(piccole, liv, a):
    rotto = False
    for t, o, h, l, c in piccole:
        if rotto and l <= liv + 0.1 * a: return True
        if c > liv: rotto = True
    return False

def netto(S, e, px, R, i, j):
    ore = (S.T[j] - S.T[i]) / 3600
    return (px - e) / R - (2 * COSTO + S.sp + 0.0005 + FUNDING_ORA * ore) / (R / e)

def limite(S, i, liv):
    """Ordine limite sul livello per W candele; R netto o None."""
    a = S.A[i]
    for j in range(i + 1, min(i + 1 + W, len(S.C))):
        if S.L[j] <= liv:
            e = min(liv, S.O[j]); stop = liv - a; R = e - stop
            if R <= 0 or not 0.002 <= R / e <= 0.5: return None
            if S.L[j] <= stop: return netto(S, e, stop, R, j, j)
            k, px = U.esci(S, j, 1, e, R, trail=TRAIL); return netto(S, e, px, R, j, k)
        if liv - S.C[j] > a: return None
    return None

def segnali(S):
    C, H, A = S.C, S.H, S.A; s200 = S.sma(200); out = []; i = 210
    while i < len(C) - 1:
        a = A[i]
        if a and s200[i] and C[i] > s200[i] and C[i] > max(H[i - N:i]):
            liv = max(H[i - N:i]); e = C[i]; R = 2 * a
            if 0.002 <= R / e <= 0.5:
                j, px = U.esci(S, i, 1, e, R, trail=TRAIL)
                rd = ritest_dentro(S.dentro[i], liv, a)
                out.append(dict(t=S.T[i], sub=netto(S, e, px, R, i, j), rd=rd,
                                lim=limite(S, i, liv)))
                i = j; continue
        i += 1
    return out

def media(v): return sum(v) / len(v) if v else 0.0

def valuta(ev):
    n = max(1, len(ev))
    A_ = sum(e["sub"] for e in ev) / n
    B_ = sum(e["sub"] for e in ev if e["rd"]) / n
    C_ = sum(e["sub"] for e in ev if not e["rd"]) / n
    D_ = sum((e["sub"] if e["rd"] else (e["lim"] or 0.0)) for e in ev) / n
    E_ = sum(((e["lim"] or 0.0) if e["rd"] else e["sub"]) for e in ev) / n
    return A_, B_, C_, D_, E_

def main():
    SP = spread(); risultati = {}
    for nome_tf, sec, sorgente in (("GIORNALIERO (dentro: 1 ora)", 86400, "1h"), ("4 ORE (dentro: 15 min)", 4 * 3600, "15m")):
        gruppi = {"12": [], "17": []}
        for g, lista in (("12", LIQUIDE12), ("17", NUOVE)):
            for m in lista:
                b = carica(m, 1)
                if not b or len(b) < 5000: continue
                piccole = b if sorgente == "1h" else scarica_15m(m, b[0][0], b[-1][0] + 3600)
                if len(piccole) < 5000: continue
                gruppi[g].append(Serie(m, [x[:5] for x in piccole], sec, SP.get(m, SPREAD_DEFAULT)))
        t0 = max(S.T[0] for S in gruppi["12"]); t1 = min(S.T[-1] for S in gruppi["12"]); taglio = t0 + (t1 - t0) * 0.6
        scop, conf = [], []
        for g, monete in gruppi.items():
            for S in monete:
                for e in segnali(S):
                    (scop if (g == "12" and e["t"] < taglio) else conf).append(e)
        print(f"\n=== {nome_tf}: {len(scop)} segnali in scoperta, {len(conf)} in conferma (prova fino al {time.strftime('%Y-%m-%d', time.gmtime(taglio))}) ===")
        for nome, ev in (("scoperta", scop), ("conferma", conf)):
            con = [e for e in ev if e["rd"]]; senza = [e for e in ev if not e["rd"]]
            print((f"   {nome:<9}: ritest gia' dentro la candela nel {len(con) / max(1, len(ev)) * 100:.0f} % dei casi | "
                   f"entrando subito: CON ritest {media([e['sub'] for e in con]):+.3f} R ({len(con)}), SENZA ritest {media([e['sub'] for e in senza]):+.3f} R ({len(senza)}); "
                   f"limite eseguito sui SENZA: {sum(1 for e in senza if e['lim'] is not None) / max(1, len(senza)) * 100:.0f} %").replace(".", ","))
        print(f"   {'R PER SEGNALE':<44}{'scoperta':>10}{'conferma':>10}")
        nomi = ["A subito sempre (oggi)", "B solo con ritest dentro, subito", "C solo senza ritest dentro, subito",
                "D con ritest: subito / senza: aspetta", "E con ritest: aspetta / senza: subito"]
        vs, vc = valuta(scop), valuta(conf)
        for k, n in enumerate(nomi):
            print(f"   {n:<44}{vs[k]:>+10.3f}{vc[k]:>+10.3f}".replace(".", ","))
    print("\nLettura: la variante conviene se il suo R per segnale supera A sia in scoperta sia in conferma.")

if __name__ == "__main__":
    main()
