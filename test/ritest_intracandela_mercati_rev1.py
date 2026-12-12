#!/usr/bin/env python3
"""
RITEST DENTRO LA CANDELA - VERIFICA SUI MERCATI NON CRIPTO - Rev 1  (giornaliero + 1 ora degli ultimi 2 anni, Yahoo)
Regola (solo long): chiusura giornaliera sopra il massimo delle 20 candele precedenti, sopra la media 200; stop 2 ATR,
pareggio a +1 R, trailing 5 ATR. Una posizione alla volta per strumento.
"Ritest dentro la candela": guardando le candele da 1 ora della giornata di rottura (data della borsa), una candela
oraria CHIUDE sopra il livello e una successiva torna a toccarlo (minimo <= livello + 0,1 ATR giornaliero).
Si analizzano solo le rotture per cui ci sono i dati orari (circa gli ultimi 2 anni).
Varianti sugli stessi segnali: A subito sempre; B subito solo con ritest dentro; C subito solo senza ritest;
D con ritest subito / senza ordine limite sul livello (10 giorni, annullato 1 ATR sotto, stop 1 ATR sotto il livello).
Costi e finanziamento come verifica_gruppo_c_rev1.
CRITERIO (fissato prima): CONFERMATA se R per segnale di B > A, rotture CON ritest almeno +0,20 R sopra quelle SENZA,
e la stessa direzione (CON > SENZA) in almeno 3 classi su 4.
Uso (nella cartella dati):  python ../ritest_intracandela_mercati_rev1.py
"""
import json, os, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_universale_rev1 as U
from verifica_gruppo_c_rev1 import GRUPPO_C, FIN

N, TRAIL, W = 20, 5.0, 10
STRUMENTI = [(n, c, s1, s2) for n, c, g, s1, s2 in U.STRUMENTI if c != "cripto"] + [x for x in GRUPPO_C if x[1] != "cripto"]

def orarie(sym):
    """Candele da 1 ora degli ultimi 730 giorni da Yahoo, con la data locale della borsa."""
    js = json.loads(U.leggi(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(sym)}?range=730d&interval=1h"))
    r = js["chart"]["result"][0]; q = r["indicators"]["quote"][0]; off = r["meta"].get("gmtoffset", 0); out = {}
    for t, o, h, l, c in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"]):
        if None in (o, h, l, c): continue
        out.setdefault((t + off) // 86400, []).append((t, o, h, l, c))
    return out, off

def netto(S, e, px, R, i, j):
    giorni = (S.T[j] - S.T[i]) / 86400
    return (px - e) / R - (S.costo + FIN[S.classe] * giorni / 365) / (R / e)

def limite(S, i, liv):
    a = S.A[i]
    for j in range(i + 1, min(i + 1 + W, len(S.C))):
        if S.L[j] <= liv:
            e = min(liv, S.O[j]); stop = liv - a; R = e - stop
            if R <= 0 or not 0.002 <= R / e <= 0.5: return 0.0
            if S.L[j] <= stop: return netto(S, e, stop, R, j, j)
            k, px = U.esci(S, j, 1, e, R, trail=TRAIL); return netto(S, e, px, R, j, k)
        if liv - S.C[j] > a: return 0.0
    return 0.0

def media(v): return sum(v) / len(v) if v else 0.0

def main():
    print("\nScarico i dati (giornalieri e orari)...")
    eventi = []
    for nome, classe, s1, s2 in STRUMENTI:
        dati = U.carica_giornaliero(nome, s1, s2)
        if len(dati) < 600: continue
        try: ore, off = orarie(s2)
        except Exception as e: print(f"   {nome}: dati orari non disponibili ({str(e)[:50]})"); continue
        time.sleep(1)
        S = U.Strumento(nome, classe, "M", dati)
        C, H, A = S.C, S.H, S.A; s200 = S.sma(200); i = 210; n_ev = 0
        primo = min(ore) if ore else 10 ** 9
        while i < len(C) - 1:
            a = A[i]
            if a and s200[i] and C[i] > s200[i] and C[i] > max(H[i - N:i]):
                liv = max(H[i - N:i]); e = C[i]; R = 2 * a
                if 0.002 <= R / e <= 0.5:
                    j, px = U.esci(S, i, 1, e, R, trail=TRAIL)
                    giorno = S.T[i] // 86400                  # le giornaliere sono gia' salvate con la data (UTC a mezzanotte)
                    dentro = ore.get(giorno)
                    if giorno >= primo and dentro and len(dentro) >= 3:
                        rotto, rd = False, False
                        for t, o, h, l, c in sorted(dentro):
                            if rotto and l <= liv + 0.1 * a: rd = True; break
                            if c > liv: rotto = True
                        eventi.append(dict(nome=nome, classe=classe, sub=netto(S, e, px, R, i, j), rd=rd, lim=limite(S, i, liv)))
                        n_ev += 1
                    i = j; continue
            i += 1
        print(f"   {nome:<12} {classe:<8} {len(ore):>4} giorni con dati orari, {n_ev} rotture analizzate")
    print(f"\n{len(eventi)} rotture con dati orari. R netti con costi e finanziamento.\n")
    def tab(ev, nome):
        con = [e for e in ev if e["rd"]]; senza = [e for e in ev if not e["rd"]]; n = max(1, len(ev))
        A_ = sum(e["sub"] for e in ev) / n; B_ = sum(e["sub"] for e in con) / n; C_ = sum(e["sub"] for e in senza) / n
        D_ = sum(e["sub"] if e["rd"] else e["lim"] for e in ev) / n
        print((f"   {nome:<10}{len(ev):>5}{len(con) / n * 100:>7.0f}%{media([e['sub'] for e in con]):>+9.3f}{media([e['sub'] for e in senza]):>+9.3f}"
               f"{A_:>+9.3f}{B_:>+9.3f}{C_:>+9.3f}{D_:>+9.3f}").replace(".", ","))
        return media([e['sub'] for e in con]), media([e['sub'] for e in senza]), A_, B_
    print(f"   {'':<10}{'rott.':>5}{'% rit.':>8}{'R CON':>9}{'R SENZA':>9}{'A':>9}{'B':>9}{'C':>9}{'D':>9}")
    print(f"   {'':<10}{'':>5}{'':>8}{'(subito)':>9}{'(subito)':>9}{'---- R per segnale ----':>36}")
    con, senza, A_, B_ = tab(eventi, "TUTTI")
    direzioni = 0
    for c in ("materie", "indici", "azioni", "valute"):
        cc, ss, _, _ = tab([e for e in eventi if e["classe"] == c], c)
        direzioni += cc > ss
    ok = B_ > A_ and con >= senza + 0.20 and direzioni >= 3
    print((f"\n=== VERDETTO: B {B_:+.3f} contro A {A_:+.3f} (serve B > A); CON {con:+.3f} contro SENZA {senza:+.3f} (serve +0,20); "
           f"classi con CON > SENZA: {direzioni} su 4 (serve >= 3) -> {'CONFERMATA' if ok else 'NON CONFERMATA'} ===").replace(".", ","))

if __name__ == "__main__":
    main()
