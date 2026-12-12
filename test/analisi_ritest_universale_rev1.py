#!/usr/bin/env python3
"""
INGRESSO SUBITO vs AL RITEST - regola universale di rottura - Rev 1  (24 strumenti, giornaliero)
Segnali: quelli della regola universale (rottura di 20 giorni nel verso della media 200, una posizione per strumento;
stop 2 ATR, pareggio a +1 R, trailing 5 ATR). Per OGNI segnale si confronta:
  SUBITO  ingresso alla chiusura della candela di rottura (come oggi)
  RITEST  ordine limite sul livello rotto (massimo 20 g per i long, minimo per gli short) + tolleranza (0 o 0,25 ATR),
          valido W giorni (5, 10, 20); annullato se la chiusura torna oltre il livello di 1 ATR (rottura fallita).
          Esecuzione al prezzo limite (o all'apertura se il prezzo apre gia' oltre). Stop: "2 ATR" dall'ingresso oppure
          "livello" = 1 ATR oltre il livello rotto. Se nel giorno dell'esecuzione si tocca anche lo stop, si conta lo stop.
          Uscite come la regola: pareggio a +1 R, trailing 5 ATR.
R = distanza dello stop di quell'operazione: con rischio fisso per operazione, R e' gia' confrontabile tra le varianti.
Costi come test_universale_rev1 + finanziamento (cripto 10 %, azioni/indici 6 %, materie 5 %, valute 2 % annuo).
Colonne: % eseguiti; R medio dei ritest eseguiti; R di SUBITO sugli stessi segnali; R di SUBITO sui segnali persi (mai
ritestati); R PER SEGNALE (ritest: somma degli R / numero di segnali; subito: media su tutti i segnali).
Scoperta = primi 60 % della storia del gruppo A; conferma = gruppo B + ultimo 40 % del gruppo A.
Uso (nella cartella dati):  python ../analisi_ritest_universale_rev1.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_universale_rev1 as U

FIN = {"cripto": 0.10, "azioni": 0.06, "indici": 0.06, "materie": 0.05, "valute": 0.02}
N, TRAIL = 20, 5.0

def netto(S, e, px, R, d, i, j):
    giorni = (S.T[j] - S.T[i]) / 86400
    return (px - e) * d / R - (S.costo + FIN[S.classe] * giorni / 365) / (R / e)

def segnali(S):
    """Segnali della regola (una posizione alla volta, come la regola SUBITO). Ritorna (i, d, livello, R subito netto)."""
    C, H, L, A = S.C, S.H, S.L, S.A; s200 = S.sma(200); out = []; i = 210
    while i < len(C) - 1:
        a = A[i]; d = 0
        if a:
            if C[i] > max(H[i - N:i]): d, liv = 1, max(H[i - N:i])
            elif C[i] < min(L[i - N:i]): d, liv = -1, min(L[i - N:i])
            if d and (s200[i] is None or (C[i] - s200[i]) * d <= 0): d = 0
        if not d: i += 1; continue
        e = C[i]; R = 2 * a
        if not 0.002 <= R / e <= 0.5: i += 1; continue
        j, px = U.esci(S, i, d, e, R, trail=TRAIL)
        out.append((i, d, liv, netto(S, e, px, R, d, i, j)))
        i = j
    return out

def ritest(S, i, d, liv, W, tol, stop_modo):
    """Ritorna R netto del ritest, oppure None se non eseguito."""
    C, H, L, O, A = S.C, S.H, S.L, S.O, S.A; a = A[i]
    limite = liv + d * tol * a
    for j in range(i + 1, min(i + 1 + W, len(C))):
        toccato = (L[j] <= limite) if d > 0 else (H[j] >= limite)
        if toccato:
            e = min(limite, O[j]) if d > 0 else max(limite, O[j])
            stop = (e - d * 2 * a) if stop_modo == "2 ATR" else (liv - d * a)
            R = (e - stop) * d
            if R <= 0 or not 0.002 <= R / e <= 0.5: return None
            if (d > 0 and L[j] <= stop) or (d < 0 and H[j] >= stop):
                return netto(S, e, stop, R, d, j, j)
            k, px = U.esci(S, j, d, e, R, trail=TRAIL)
            return netto(S, e, px, R, d, j, k)
        if (liv - C[j]) * d > a: return None              # rottura fallita: ordine annullato
    return None

def media(v): return sum(v) / len(v) if v else 0.0

def main():
    print("\nCarico i dati giornalieri...")
    strumenti = []
    for nome, classe, gruppo, s1, s2 in U.STRUMENTI:
        dati = U.carica_giornaliero(nome, s1, s2)
        if len(dati) > 600: strumenti.append(U.Strumento(nome, classe, gruppo, dati))
    eventi = []
    for S in strumenti:
        for i, d, liv, r_sub in segnali(S):
            eventi.append(dict(S=S, i=i, d=d, liv=liv, sub=r_sub, scop=(S.gruppo == "A" and S.T[i] < S.taglio)))
    print(f"\n{len(eventi)} segnali. R netti con costi e finanziamento.\n")
    for lati in ("long e short", "solo long"):
        ev_l = [e for e in eventi if lati == "long e short" or e["d"] > 0]
        print(f"=== {lati.upper()} ===")
        print(f"   {'variante':<34}| {'SCOPERTA':^58} | {'CONFERMA':^58}")
        testa = f"{'eseg.':>6}{'R ritest':>9}{'R sub.':>8}{'R persi':>9}{'R/segn. rit.':>13}{'R/segn. sub.':>13}"
        print(f"   {'':<34}| {testa:<58} | {testa:<58}")
        for W in (5, 10, 20):
            for tol in (0.0, 0.25):
                for stop_modo in ("2 ATR", "livello"):
                    celle = []
                    for scop in (True, False):
                        g = [e for e in ev_l if e["scop"] == scop]
                        res = [(e, ritest(e["S"], e["i"], e["d"], e["liv"], W, tol, stop_modo)) for e in g]
                        fatti = [(e, r) for e, r in res if r is not None]; persi = [e for e, r in res if r is None]
                        celle.append((f"{len(fatti) / max(1, len(g)) * 100:>5.0f}%{media([r for e, r in fatti]):>+9.2f}{media([e['sub'] for e, r in fatti]):>+8.2f}"
                                      f"{media([e['sub'] for e in persi]):>+9.2f}{sum(r for e, r in fatti) / max(1, len(g)):>+13.3f}{media([e['sub'] for e in g]):>+13.3f}").replace(".", ","))
                    nome = f"attesa {W} g | toll {tol} ATR | stop {stop_modo}".replace(".", ",")
                    print(f"   {nome:<34}| {celle[0]:<58} | {celle[1]:<58}", flush=True)
        print()
    print("Lettura: 'R/segn.' e' quanto rende in media ogni segnale (i ritest non eseguiti valgono 0). Il ritest conviene se\n"
          "'R/segn. rit.' supera 'R/segn. sub.' sia in scoperta sia in conferma. 'R persi' = cosa valevano, entrando subito,\n"
          "le rotture che non sono mai tornate sul livello.")

if __name__ == "__main__":
    main()
