#!/usr/bin/env python3
"""
ANALISI DELLE OPERAZIONI IN PERDITA - regola universale di rottura - Rev 1  (24 strumenti, giornaliero)
Regola: rottura del massimo (minimo) di 20 giorni, solo nel verso della media 200 dello strumento; stop 2 ATR;
pareggio a +1 R; trailing 5 ATR. Una posizione alla volta per strumento.
Costi: come test_universale_rev1 + FINANZIAMENTO per giorno di posizione (stima annua: cripto 10 %, azioni e indici 6 %,
materie 5 %, valute 2 %; pagato sia dai long sia dagli short, per prudenza).

Per ogni operazione si misurano all'ingresso circa 15 caratteristiche e si confronta l'esito:
  "stop" = uscita allo stop iniziale (circa -1 R), "pari" = uscita al pareggio, "vince" = trailing in guadagno, "grande" = oltre +3 R.
SCOPERTA: primi 60 % della storia degli strumenti del gruppo A. CONFERMA: gruppo B + ultimo 40 % del gruppo A.
Le fasce (quintili) sono calcolate sulla scoperta e applicate uguali alla conferma.
Un pattern "regge" se la fascia peggiore ha R medio almeno 0,25 sotto la media sia nella scoperta sia nella conferma.
Infine: il filtro singolo migliore trovato nella SCOPERTA (escludere una fascia estrema di una caratteristica) viene
applicato alla CONFERMA, con il controllo a caso.
Uso (nella cartella dati):  python ../analisi_perdenti_universale_rev1.py
"""
import os, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_universale_rev1 as U

FIN = {"cripto": 0.10, "azioni": 0.06, "indici": 0.06, "materie": 0.05, "valute": 0.02}
N, TRAIL = 20, 5.0

def adx(H, L, C, n=14):
    def w(x):
        out, a = [None] * len(x), None
        for i, v in enumerate(x):
            a = v if a is None else (a * (n - 1) + v) / n; out[i] = a
        return out
    pdm, mdm, tr = [0.0], [0.0], [H[0] - L[0]]
    for i in range(1, len(C)):
        up, dn = H[i] - H[i - 1], L[i - 1] - L[i]
        pdm.append(up if up > dn and up > 0 else 0.0); mdm.append(dn if dn > up and dn > 0 else 0.0)
        tr.append(max(H[i] - L[i], abs(H[i] - C[i - 1]), abs(L[i] - C[i - 1])))
    a, p, m = w(tr), w(pdm), w(mdm)
    dx = [100 * abs(p[i] - m[i]) / (p[i] + m[i]) if a[i] and p[i] + m[i] > 0 else 0.0 for i in range(len(C))]
    return w(dx)

def caratteristiche(S, i, d, cache):
    C, H, L, O, A, T = S.C, S.H, S.L, S.O, S.A, S.T
    if "adx" not in cache: cache["adx"] = adx(H, L, C); cache["rsi14"] = U.rsi(C, 14)
    s200 = S.sma(200); s50 = S.sma(50); a = A[i]
    a100 = sum(A[i - 100:i]) / 100
    prev_max = max(H[i - N:i]); prev_min = min(L[i - N:i])
    ultima = None
    for k in range(i - 1, max(i - 120, N), -1):                   # giorni dall'ultima rottura nello stesso verso
        if (d > 0 and C[k] > max(H[k - N:k])) or (d < 0 and C[k] < min(L[k - N:k])): ultima = i - k; break
    rng = H[i] - L[i]
    return {
        "distanza dalla media 200 (ATR)": (C[i] - s200[i]) * d / a,
        "pendenza media 200 in 20 g (%)": (s200[i] / s200[i - 20] - 1) * 100 * d,
        "media 50 vs media 200 (%)": (s50[i] / s200[i] - 1) * 100 * d,
        "volatilita' ATR (% del prezzo)": a / C[i] * 100,
        "regime volatilita' (ATR / media ATR 100 g)": a / a100,
        "forza della rottura (ATR oltre il canale)": ((C[i] - prev_max) if d > 0 else (prev_min - C[i])) / a,
        "corpo della candela (ATR, nel verso)": (C[i] - O[i]) * d / a,
        "chiusura nella candela (1 = estremo nel verso)": ((C[i] - L[i]) / rng if d > 0 else (H[i] - C[i]) / rng) if rng > 0 else 0.5,
        "rendimento 20 g prima (ATR, nel verso)": (C[i] - C[i - 20]) * d / a,
        "rendimento 60 g prima (ATR, nel verso)": (C[i] - C[i - 60]) * d / a,
        "larghezza canale 20 g (ATR)": (prev_max - prev_min) / a,
        "giorni dall'ultima rottura": ultima if ultima is not None else 999,
        "RSI 14 (nel verso)": cache["rsi14"][i] if d > 0 else 100 - cache["rsi14"][i],
        "ADX 14": cache["adx"][i],
        "giorno della settimana (0 = lun)": time.gmtime(T[i]).tm_wday,
    }

def operazioni(S, caso=None):
    C, H, L, A = S.C, S.H, S.L, S.A; s200 = S.sma(200); ops = []; i = 230; cache = {}
    while i < len(C) - 1:
        a = A[i]; d = 0
        if a:
            if caso:
                rng, prob, ql = caso
                if rng.random() < prob: d = 1 if rng.random() < ql else -1
            else:
                if C[i] > max(H[i - N:i]): d = 1
                elif C[i] < min(L[i - N:i]): d = -1
                if d and (s200[i] is None or (C[i] - s200[i]) * d <= 0): d = 0
        if not d: i += 1; continue
        e = C[i]; R = 2 * a
        if not 0.002 <= R / e <= 0.5: i += 1; continue
        j, px = U.esci(S, i, d, e, R, trail=TRAIL)
        lordo = (px - e) * d / R; giorni = (S.T[j] - S.T[i]) / 86400
        netto = lordo - (S.costo + FIN[S.classe] * giorni / 365) / (R / e)
        esito = "stop" if lordo <= -0.9 else ("pari" if lordo < 0.3 else ("grande" if lordo >= 3 else "vince"))
        f = caratteristiche(S, i, d, cache) if not caso else {}
        f["classe"] = S.classe; f["lato"] = "long" if d > 0 else "short"
        ops.append(dict(t=S.T[i], nome=S.nome, gruppo=S.gruppo, scoperta=(S.gruppo == "A" and S.T[i] < S.taglio),
                        netto=netto, lordo=lordo, esito=esito, giorni=giorni, f=f))
        i = j
    return ops

def media(v): return sum(v) / len(v) if v else 0.0

def quintili(valori):
    v = sorted(valori); return [v[int(len(v) * k / 5)] for k in (1, 2, 3, 4)]

def fascia(x, soglie):
    for k, s in enumerate(soglie):
        if x < s: return k
    return 4

def riga_gruppo(ops):
    n = len(ops)
    if not n: return f"{0:>5}{'':>8}{'':>7}{'':>7}"
    return (f"{n:>5}{media([o['netto'] for o in ops]):>+8.2f}{sum(o['esito'] == 'stop' for o in ops) / n * 100:>6.0f}%"
            f"{sum(o['esito'] == 'grande' for o in ops) / n * 100:>6.0f}%").replace(".", ",")

def main():
    print("\nCarico i dati giornalieri...")
    strumenti = []
    for nome, classe, gruppo, s1, s2 in U.STRUMENTI:
        dati = U.carica_giornaliero(nome, s1, s2)
        if len(dati) > 600: strumenti.append(U.Strumento(nome, classe, gruppo, dati))
    tutte = [o for S in strumenti for o in operazioni(S)]
    scop = [o for o in tutte if o["scoperta"]]; conf = [o for o in tutte if not o["scoperta"]]
    print(f"\n{len(tutte)} operazioni: {len(scop)} nella scoperta, {len(conf)} nella conferma. Netto con costi e finanziamento.\n")
    print("=== COME FINISCONO LE OPERAZIONI ===")
    for nome, g in (("scoperta", scop), ("conferma", conf)):
        n = len(g)
        print((f"   {nome:<9}: stop iniziale {sum(o['esito'] == 'stop' for o in g) / n * 100:.0f} % | pareggio {sum(o['esito'] == 'pari' for o in g) / n * 100:.0f} % | "
               f"trailing in guadagno {sum(o['esito'] == 'vince' for o in g) / n * 100:.0f} % | oltre +3 R {sum(o['esito'] == 'grande' for o in g) / n * 100:.0f} % | "
               f"R netto medio {media([o['netto'] for o in g]):+.3f} | durata media {media([o['giorni'] for o in g]):.0f} giorni").replace(".", ","))
    for chiave in ("classe", "lato"):
        print(f"\n   per {chiave}:           {'SCOPERTA: n  R netto  stop  >3R':<34}{'CONFERMA: n  R netto  stop  >3R'}")
        for v in sorted({o["f"][chiave] for o in tutte}):
            print(f"   {v:<20}{riga_gruppo([o for o in scop if o['f'][chiave] == v]):<34}{riga_gruppo([o for o in conf if o['f'][chiave] == v])}")
    print("\n=== CARATTERISTICHE ALL'INGRESSO, PER FASCE (quintili della scoperta) ===")
    print("   colonne per gruppo: n operazioni, R netto medio, % stop iniziale, % oltre +3 R")
    base_s, base_c = media([o["netto"] for o in scop]), media([o["netto"] for o in conf])
    reggono, filtri = [], []
    for k in [k for k in scop[0]["f"] if k not in ("classe", "lato")]:
        soglie = quintili([o["f"][k] for o in scop])
        print(f"\n   {k}   (soglie: {', '.join(f'{s:.2f}' for s in soglie)})".replace(".", ","))
        rs, rc = [], []
        for q in range(5):
            gs = [o for o in scop if fascia(o["f"][k], soglie) == q]; gc = [o for o in conf if fascia(o["f"][k], soglie) == q]
            rs.append(media([o["netto"] for o in gs])); rc.append(media([o["netto"] for o in gc]))
            nome = ["fascia 1 (piu' bassa)", "fascia 2", "fascia 3", "fascia 4", "fascia 5 (piu' alta)"][q]
            print(f"      {nome:<22}{riga_gruppo(gs):<30}{riga_gruppo(gc)}")
        peggiore = min(range(5), key=lambda q: rs[q])
        if rs[peggiore] <= base_s - 0.25 and rc[peggiore] <= base_c - 0.25:
            reggono.append((k, peggiore, rs[peggiore], rc[peggiore]))
        for q in (0, 4):                                    # filtri candidati: escludere una fascia estrema
            resto = [o for o in scop if fascia(o["f"][k], soglie) != q]
            filtri.append((media([o["netto"] for o in resto]), k, q, soglie))
    print("\n=== PATTERN CHE REGGONO (fascia peggiore almeno 0,25 R sotto la media in scoperta E conferma) ===")
    if not reggono: print("   nessuno")
    for k, q, a, b in reggono:
        print(f"   {k}: fascia {q + 1}  scoperta {a:+.2f} R (media {base_s:+.2f}), conferma {b:+.2f} R (media {base_c:+.2f})".replace(".", ","))
    migliore = max(filtri)
    _, k, q, soglie = migliore
    print(f"\n=== FILTRO MIGLIORE TROVATO NELLA SCOPERTA: escludere '{k}' fascia {q + 1} ===")
    for nome, g in (("scoperta", scop), ("conferma", conf)):
        tenute = [o for o in g if fascia(o["f"][k], soglie) != q]; tolte = [o for o in g if fascia(o["f"][k], soglie) == q]
        print((f"   {nome:<9}: senza filtro {media([o['netto'] for o in g]):+.3f} R ({len(g)} op.) -> con filtro {media([o['netto'] for o in tenute]):+.3f} R "
               f"({len(tenute)} op.); le escluse valevano {media([o['netto'] for o in tolte]):+.3f} R").replace(".", ","))
    # controllo a caso sulla conferma (stessa uscita, stessa frequenza)
    rc = []
    for seme in range(10):
        rng = random.Random(seme); g = []
        for S in strumenti:
            vere = [o for o in tutte if o["nome"] == S.nome]
            ql = media([1.0 if o["f"]["lato"] == "long" else 0.0 for o in vere]) if vere else 0.5
            g += [o for o in operazioni(S, (rng, len(vere) / max(1, len(S.C) - 210), ql)) if not o["scoperta"]]
        rc.append(media([o["netto"] for o in g]))
    print(f"   conferma, ingressi a caso con la stessa uscita: {media(rc):+.3f} R".replace(".", ","))

if __name__ == "__main__":
    main()
