#!/usr/bin/env python3
"""
VERIFICA SUL GRUPPO C (strumenti mai usati) - regola universale di rottura - Rev 1  (giornaliero, dal 2005)
Gruppo C: cripto LTC, ADA, DOGE | materie platino, gas naturale, grano | indici CAC 40, FTSE 100, Hang Seng |
          azioni GOOGL, META, WMT, JNJ | valute USD/CHF, NZD/USD, USD/CAD
REGOLE (fissate prima; rottura del massimo/minimo di 20 giorni; stop 2 ATR; pareggio a +1 R; trailing 5 ATR):
  BASE        long e short, solo nel verso della media 200
  BASE LONG   solo long, sopra la media 200
  V2          solo long, sopra la media 200, media 200 in salita (piu' alta di 20 giorni prima) e volatilita' non espansa
              (ATR 14 non sopra la media degli ATR degli ultimi 100 giorni)
COSTI come test_universale_rev1 + finanziamento annuo (cripto 10 %, azioni/indici 6 %, materie 5 %, valute 2 %).
CRITERIO (fissato prima): V2 PROMOSSA se sul gruppo C: positiva in >= 70 % degli strumenti, R netto medio (media degli
  strumenti) > +0,05, media positiva in tutte e 5 le classi, almeno +0,05 sopra il controllo a caso (stessa uscita,
  stessa frequenza, solo long; 20 estrazioni), R medio > BASE, e calo del portafoglio (rischio 0,5 %, max 10) >= -20 %.
Uso (nella cartella dati):  python ../verifica_gruppo_c_rev1.py
"""
import calendar, os, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_universale_rev1 as U

GRUPPO_C = [
    ("LTC", "cripto", "ltcusd", "LTC-USD"), ("ADA", "cripto", "adausd", "ADA-USD"), ("DOGE", "cripto", "dogeusd", "DOGE-USD"),
    ("Platino", "materie", "xptusd", "PL=F"), ("GasNaturale", "materie", "ng.f", "NG=F"), ("Grano", "materie", "zw.f", "ZW=F"),
    ("CAC40", "indici", "^cac", "^FCHI"), ("FTSE100", "indici", "^ukx", "^FTSE"), ("HangSeng", "indici", "^hsi", "^HSI"),
    ("GOOGL", "azioni", "googl.us", "GOOGL"), ("META", "azioni", "meta.us", "META"), ("WMT", "azioni", "wmt.us", "WMT"),
    ("JNJ", "azioni", "jnj.us", "JNJ"), ("USDCHF", "valute", "usdchf", "CHF=X"), ("NZDUSD", "valute", "nzdusd", "NZDUSD=X"),
    ("USDCAD", "valute", "usdcad", "CAD=X"),
]
FIN = {"cripto": 0.10, "azioni": 0.06, "indici": 0.06, "materie": 0.05, "valute": 0.02}
N, TRAIL = 20, 5.0
CLASSI = ["cripto", "materie", "indici", "azioni", "valute"]

def operazioni(S, regola, caso=None):
    C, H, L, A = S.C, S.H, S.L, S.A; s200 = S.sma(200); ops = []; i = 230
    while i < len(C) - 1:
        a = A[i]; d = 0
        if a:
            if caso:
                rng, prob = caso
                if rng.random() < prob: d = 1
            else:
                if C[i] > max(H[i - N:i]): d = 1
                elif regola == "BASE" and C[i] < min(L[i - N:i]): d = -1
                if d and (s200[i] is None or (C[i] - s200[i]) * d <= 0): d = 0
                if d and regola == "V2":
                    a100 = sum(A[i - 100:i]) / 100
                    if not (s200[i] > s200[i - 20] and a <= a100): d = 0
        if not d: i += 1; continue
        e = C[i]; R = 2 * a
        if not 0.002 <= R / e <= 0.5: i += 1; continue
        j, px = U.esci(S, i, d, e, R, trail=TRAIL)
        giorni = (S.T[j] - S.T[i]) / 86400
        netto = (px - e) * d / R - (S.costo + FIN[S.classe] * giorni / 365) / (R / e)
        ops.append((S.T[i], S.T[j], S.nome, d, R / e, netto, (px - e) * d / R, S.classe))
        i = j
    return ops

def media(v): return sum(v) / len(v) if v else 0.0

def portafoglio(ops, rischio=0.005, max_pos=10):
    cap, picco, calo, aperte, curva = 1.0, 1.0, 0.0, [], []
    for o in sorted(ops):
        for p in sorted(aperte):
            if p[0] <= o[0]: cap += p[1] * p[2]; picco = max(picco, cap); calo = min(calo, cap / picco - 1); curva.append((p[0], cap))
        aperte = [p for p in aperte if p[0] > o[0]]
        if len(aperte) >= max_pos: continue
        aperte.append((o[1], cap * rischio, o[5]))
    for p in sorted(aperte): cap += p[1] * p[2]; picco = max(picco, cap); calo = min(calo, cap / picco - 1); curva.append((p[0], cap))
    return cap, calo, curva

def sintesi(per, ops, anni):
    medie = {n: media(v) for n, (c, v) in per.items() if v}
    classi = {c: media([media(v) for n, (cc, v) in per.items() if cc == c and v]) for c in CLASSI}
    cap, calo, curva = portafoglio(ops)
    return dict(pos=sum(x > 0 for x in medie.values()) / max(1, len(medie)), r=media(list(medie.values())), classi=classi,
                annuo=(cap ** (1 / anni) - 1) if cap > 0 else -1, calo=calo, curva=curva, n=len(ops) / anni,
                pooled=media([o[5] for o in ops]), stop=media([1.0 if o[6] <= -0.9 else 0.0 for o in ops]) * 100,
                grandi=media([1.0 if o[6] >= 3 else 0.0 for o in ops]) * 100)

def anni_riga(curva, a0, a1):
    def val(t):
        x = 1.0
        for tt, c in curva:
            if tt <= t: x = c
            else: break
        return x
    return "".join(f"{(val(calendar.timegm((y + 1, 1, 1, 0, 0, 0))) / val(calendar.timegm((y, 1, 1, 0, 0, 0))) - 1) * 100:>+7.1f}%" for y in range(a0, a1 + 1)).replace(".", ",")

def main():
    print("\nScarico i dati giornalieri del gruppo C...")
    strumenti = []
    for nome, classe, s1, s2 in GRUPPO_C:
        dati = U.carica_giornaliero(nome, s1, s2)
        if len(dati) > 600: strumenti.append(U.Strumento(nome, classe, "C", dati))
    t0 = min(S.T[230] for S in strumenti); t1 = max(S.T[-1] for S in strumenti); anni = (t1 - t0) / (365 * 86400)
    a0, a1 = time.gmtime(t0).tm_year, time.gmtime(t1).tm_year
    print(f"\n{len(strumenti)} strumenti. R netti con costi e finanziamento; portafoglio con rischio 0,5 % e max 10 posizioni.\n")
    print(f"   {'regola':<12}{'op/a':>6}{'stop':>7}{'>3R':>6}{'R/op':>8}{'% str.+':>9}{'R medio':>9}{'annuo':>8}{'calo':>7}   " + "  ".join(f"{c[:5]:>6}" for c in CLASSI))
    ris = {}
    for regola in ("BASE", "BASE LONG", "V2"):
        per, tutte = {}, []
        for S in strumenti:
            ops = operazioni(S, regola); per[S.nome] = (S.classe, [o[5] for o in ops]); tutte += ops
        s = sintesi(per, tutte, anni); ris[regola] = (s, per, tutte)
        print((f"   {regola:<12}{s['n']:>6.0f}{s['stop']:>6.0f}%{s['grandi']:>5.0f}%{s['pooled']:>+8.3f}{s['pos'] * 100:>8.0f}%{s['r']:>+9.3f}"
               f"{s['annuo'] * 100:>+7.1f}%{s['calo'] * 100:>+6.0f}%   " + "  ".join(f"{s['classi'][c]:>+6.2f}" for c in CLASSI)).replace(".", ","))
    # controllo a caso per V2 (solo long, stessa frequenza e stessa uscita)
    rc = []
    for seme in range(20):
        rng = random.Random(seme); per = {}
        for S in strumenti:
            vere = [o for o in ris["V2"][2] if o[2] == S.nome]
            ops = operazioni(S, "V2", (rng, len(vere) / max(1, len(S.C) - 230)))
            per[S.nome] = (S.classe, [o[5] for o in ops])
        rc.append(media([media(v) for c, v in per.values() if v]))
    caso = media(rc)
    print(f"   {'a caso (V2)':<12}{'':>36}{caso:>+9.3f}".replace(".", ","))
    print("\n   per strumento (R netto medio per operazione):")
    print(f"   {'':<12}" + "".join(f"{S.nome[:7]:>8}" for S in strumenti))
    for regola in ("BASE", "BASE LONG", "V2"):
        per = ris[regola][1]
        print(f"   {regola:<12}" + "".join(f"{media(per[S.nome][1]):>+8.2f}" for S in strumenti).replace(".", ","))
    print(f"\n   portafoglio anno per anno   " + "".join(f"{y:>8}" for y in range(a0, a1 + 1)))
    for regola in ("BASE", "BASE LONG", "V2"):
        print(f"   {regola:<28}{anni_riga(ris[regola][0]['curva'], a0, a1)}")
    v2, base = ris["V2"][0], ris["BASE"][0]
    ok = (v2["pos"] >= 0.70 and v2["r"] > 0.05 and all(v2["classi"][c] > 0 for c in CLASSI) and v2["r"] >= caso + 0.05
          and v2["r"] > base["r"] and v2["calo"] >= -0.20)
    print((f"\n=== VERDETTO V2: positivi {v2['pos'] * 100:.0f} % (>= 70), R medio {v2['r']:+.3f} (> +0,05), classi tutte positive: "
           f"{'si' if all(v2['classi'][c] > 0 for c in CLASSI) else 'no'}, a caso {caso:+.3f} (serve +0,05 in piu'), BASE {base['r']:+.3f} "
           f"(serve di piu'), calo {v2['calo'] * 100:.0f} % (>= -20) -> {'PROMOSSA' if ok else 'BOCCIATA'} ===").replace(".", ","))

if __name__ == "__main__":
    main()
