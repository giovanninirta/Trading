#!/usr/bin/env python3
"""
TEST SISTEMA UNIVERSALE - Rev 1  (candele giornaliere, LONG e SHORT, una regola uguale per ogni strumento)
Ogni strumento e' trattato da solo: la regola guarda SOLO il suo grafico (niente BTC, niente classifiche).
Strumenti (dati giornalieri gratuiti: Stooq, con Yahoo come riserva), divisi in due gruppi per classe:
  gruppo A (per scegliere)                    gruppo B (per verificare, mai visto)
  cripto   BTC, SOL                           ETH, XRP
  materie  oro, petrolio WTI                  argento, rame
  indici   S&P 500, DAX                       Nasdaq 100, Nikkei 225
  azioni   NVDA, AAPL, JPM, XOM               MSFT, AMZN, KO, TSLA
  valute   EUR/USD, USD/JPY                   GBP/USD, AUD/USD
FAMIGLIE (ATR 14 Wilder; ingresso alla chiusura; stop/uscite controllati sulle candele giornaliere, prima lo stop):
  1 ROTTURA  long: chiusura sopra il massimo delle N candele precedenti (N 20/55/100); short: sotto il minimo.
             filtro trend dello strumento (si/no): long solo sopra la media 200, short solo sotto.
             stop 2 ATR, pareggio a +1 R, poi trailing a T ATR dal migliore prezzo (T 3 o 5).
  2 MEDIA    long quando la chiusura incrocia al rialzo la media N (50/100/200), short quando incrocia al ribasso;
             uscita all'incrocio opposto, oppure (variante) anche con trailing 5 ATR; stop iniziale 3 ATR.
  3 PULLBACK long: sopra la media 200 e RSI(2) < S; short: sotto la media 200 e RSI(2) > 100 - S (S 5/10/20);
             uscita quando la chiusura torna oltre la media 5 (sopra per i long, sotto per gli short); stop 2 ATR;
             lati: entrambi / solo long.
COSTI andata e ritorno: cripto 0,25 %, azioni 0,10 %, indici e materie 0,05 %, valute 0,03 %.
R = distanza dello stop iniziale. Una posizione alla volta per strumento.
METODO (fissato prima): per ogni famiglia si sceglie la variante con il miglior R netto medio (media degli strumenti)
  nei PRIMI 60 % della storia di ciascuno strumento del GRUPPO A.
  PROMOSSA se, sul GRUPPO B (tutta la storia) e sull'ULTIMO 40 % del gruppo A insieme: positiva in almeno il 70 % degli
  strumenti, R netto medio > +0,05, R medio positivo in tutte e 5 le classi, e portafoglio (rischio 0,5 %, tutti gli
  strumenti) con calo >= -20 %; e R medio almeno +0,05 sopra il CONTROLLO A CASO (stessa famiglia e uscita, ingressi
  in giorni a caso con la stessa frequenza e la stessa quota di long/short; 10 estrazioni).
Uso (nella cartella dati):  python ../test_universale_rev1.py
"""
import calendar, csv, io, json, os, random, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from misuratore_ritest_rev1 import atr

STRUMENTI = [  # nome, classe, gruppo, simbolo Stooq, simbolo Yahoo
    ("BTC", "cripto", "A", "btcusd", "BTC-USD"), ("SOL", "cripto", "A", "solusd", "SOL-USD"),
    ("ETH", "cripto", "B", "ethusd", "ETH-USD"), ("XRP", "cripto", "B", "xrpusd", "XRP-USD"),
    ("Oro", "materie", "A", "xauusd", "GC=F"), ("Petrolio", "materie", "A", "cl.f", "CL=F"),
    ("Argento", "materie", "B", "xagusd", "SI=F"), ("Rame", "materie", "B", "hg.f", "HG=F"),
    ("S&P500", "indici", "A", "^spx", "^GSPC"), ("DAX", "indici", "A", "^dax", "^GDAXI"),
    ("Nasdaq100", "indici", "B", "^ndx", "^NDX"), ("Nikkei", "indici", "B", "^nkx", "^N225"),
    ("NVDA", "azioni", "A", "nvda.us", "NVDA"), ("AAPL", "azioni", "A", "aapl.us", "AAPL"),
    ("JPM", "azioni", "A", "jpm.us", "JPM"), ("XOM", "azioni", "A", "xom.us", "XOM"),
    ("MSFT", "azioni", "B", "msft.us", "MSFT"), ("AMZN", "azioni", "B", "amzn.us", "AMZN"),
    ("KO", "azioni", "B", "ko.us", "KO"), ("TSLA", "azioni", "B", "tsla.us", "TSLA"),
    ("EURUSD", "valute", "A", "eurusd", "EURUSD=X"), ("USDJPY", "valute", "A", "usdjpy", "JPY=X"),
    ("GBPUSD", "valute", "B", "gbpusd", "GBPUSD=X"), ("AUDUSD", "valute", "B", "audusd", "AUDUSD=X"),
]
COSTI = {"cripto": 0.0025, "azioni": 0.0010, "indici": 0.0005, "materie": 0.0005, "valute": 0.0003}
DAL = "2005-01-01"

def leggi(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (test universale)"})
    with urllib.request.urlopen(req, timeout=40) as r: return r.read().decode("utf-8", "replace")

def da_stooq(sym):
    testo = leggi(f"https://stooq.com/q/d/l/?s={urllib.request.quote(sym)}&i=d")
    righe = list(csv.reader(io.StringIO(testo)))
    if not righe or righe[0][:5] != ["Date", "Open", "High", "Low", "Close"]: return []
    out = []
    for r in righe[1:]:
        try: out.append((calendar.timegm(time.strptime(r[0], "%Y-%m-%d")), float(r[1]), float(r[2]), float(r[3]), float(r[4])))
        except (ValueError, IndexError): pass
    return out

def da_yahoo(sym):
    p1 = calendar.timegm(time.strptime(DAL, "%Y-%m-%d")); p2 = int(time.time())
    js = json.loads(leggi(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(sym)}?period1={p1}&period2={p2}&interval=1d"))
    r = js["chart"]["result"][0]; q = r["indicators"]["quote"][0]; out = []
    for t, o, h, l, c in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"]):
        if None not in (o, h, l, c) and h >= l > 0: out.append((t // 86400 * 86400, o, h, l, c))
    return out

def carica_giornaliero(nome, s_stooq, s_yahoo):
    path = f"UNI_{nome.replace('&', '').replace('/', '')}_1d.csv"
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < 3 * 86400:
        return [(int(float(r[0])),) + tuple(float(x) for x in r[1:5]) for r in csv.reader(open(path))]
    dati, fonte = [], ""
    for f, s in ((da_stooq, s_stooq), (da_yahoo, s_yahoo)):
        try:
            dati = f(s); fonte = f.__name__
            if len(dati) > 500: break
        except Exception as e:
            print(f"   {nome}: {f.__name__} non disponibile ({str(e)[:60]})")
        time.sleep(1)
    dal = calendar.timegm(time.strptime(DAL, "%Y-%m-%d"))
    dati = sorted({d[0]: d for d in dati if d[0] >= dal and d[2] >= d[3] > 0}.values())
    if len(dati) > 500:
        with open(path, "w", newline="") as fh: csv.writer(fh).writerows(dati)
    print(f"   {nome:<10} {len(dati):>5} giorni da {fonte or '-'}" + (f", dal {time.strftime('%Y-%m-%d', time.gmtime(dati[0][0]))}" if dati else ""))
    return dati

def sma(C, n):
    out, acc = [None] * len(C), 0.0
    for i, x in enumerate(C):
        acc += x
        if i >= n: acc -= C[i - n]
        if i >= n - 1: out[i] = acc / n
    return out

def rsi(C, n=2):
    out, ag, al = [None] * len(C), None, None
    for i in range(1, len(C)):
        d = C[i] - C[i - 1]; g, l = max(d, 0), max(-d, 0)
        if ag is None: ag, al = g, l
        else: ag = (ag * (n - 1) + g) / n; al = (al * (n - 1) + l) / n
        if i >= n: out[i] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out

class Strumento:
    def __init__(self, nome, classe, gruppo, dati):
        self.nome, self.classe, self.gruppo, self.costo = nome, classe, gruppo, COSTI[classe]
        self.T = [d[0] for d in dati]; self.O = [d[1] for d in dati]; self.H = [d[2] for d in dati]
        self.L = [d[3] for d in dati]; self.C = [d[4] for d in dati]; self.A = atr(self.H, self.L, self.C); self.c = {}
        self.taglio = self.T[0] + (self.T[-1] - self.T[0]) * 0.6
    def sma(self, n):
        if ("s", n) not in self.c: self.c[("s", n)] = sma(self.C, n)
        return self.c[("s", n)]
    def rsi2(self):
        if "r" not in self.c: self.c["r"] = rsi(self.C, 2)
        return self.c["r"]

def esci(S, i, d, e, R, trail=None, media_incrocio=None, media5=False):
    H, L, C, O, A = S.H, S.L, S.C, S.O, S.A
    stop, best = e - d * R, e; s5 = S.sma(5) if media5 else None
    for j in range(i + 1, len(C)):
        if (d > 0 and L[j] <= stop) or (d < 0 and H[j] >= stop):
            return j, (min(stop, O[j]) if d > 0 else max(stop, O[j]))
        if media_incrocio is not None and media_incrocio[j] is not None and (C[j] - media_incrocio[j]) * d < 0: return j, C[j]
        if media5 and s5[j] is not None and (C[j] - s5[j]) * d > 0: return j, C[j]
        if trail:
            best = max(best, H[j]) if d > 0 else min(best, L[j])
            if (best - e) * d >= R:
                cand = best - d * trail * A[j]
                stop = max(stop, e, cand) if d > 0 else min(stop, e, cand)
    return len(C) - 1, C[-1]

def operazioni(S, fam, p, caso=None):
    """caso = (rng, probabilita' di ingresso al giorno, quota di long): ingressi a caso con la stessa uscita."""
    C, H, L, A = S.C, S.H, S.L, S.A; ops = []; i = 210
    s200 = S.sma(200)
    while i < len(C) - 1:
        a = A[i]; d = 0
        if not a: i += 1; continue
        if caso:
            rng, prob, qlong = caso
            if rng.random() < prob:
                d = 1 if rng.random() < qlong else -1
                e = C[i]
                if fam == "rottura": R = 2 * a; j, px = esci(S, i, d, e, R, trail=p[2])
                elif fam == "media": m = S.sma(p[0]); R = 3 * a; j, px = esci(S, i, d, e, R, trail=p[1], media_incrocio=m)
                else: R = 2 * a; j, px = esci(S, i, d, e, R, media5=True)
        elif fam == "rottura":
            N, filtro, trail = p
            if C[i] > max(H[i - N:i]): d = 1
            elif C[i] < min(L[i - N:i]): d = -1
            if d and filtro and (s200[i] is None or (C[i] - s200[i]) * d <= 0): d = 0
            if d: e = C[i]; R = 2 * a; j, px = esci(S, i, d, e, R, trail=trail)
        elif fam == "media":
            N, trail = p; m = S.sma(N)
            if m[i] is not None and m[i - 1] is not None:
                if C[i] > m[i] and C[i - 1] <= m[i - 1]: d = 1
                elif C[i] < m[i] and C[i - 1] >= m[i - 1]: d = -1
            if d: e = C[i]; R = 3 * a; j, px = esci(S, i, d, e, R, trail=trail, media_incrocio=m)
        else:
            soglia, lati = p; r2 = S.rsi2()
            if s200[i] is not None and r2[i] is not None:
                if C[i] > s200[i] and r2[i] < soglia: d = 1
                elif lati == "entrambi" and C[i] < s200[i] and r2[i] > 100 - soglia: d = -1
            if d: e = C[i]; R = 2 * a; j, px = esci(S, i, d, e, R, media5=True)
        if not d: i += 1; continue
        if not 0.002 <= R / e <= 0.5: i += 1; continue
        lordo = (px - e) * d / R; netto = lordo - S.costo / (R / e)
        ops.append((S.T[i], S.T[j], S.nome, d, R / e, netto, lordo, S.classe))
        i = j
    return ops

VARIANTI = {"rottura": [(N, f, t) for N in (20, 55, 100) for f in (False, True) for t in (3.0, 5.0)],
            "media": [(N, t) for N in (50, 100, 200) for t in (None, 5.0)],
            "pullback": [(s, l) for s in (5, 10, 20) for l in ("entrambi", "solo long")]}

def media(v): return sum(v) / len(v) if v else 0.0

def portafoglio(ops, rischio=0.005, max_pos=10):
    cap, picco, calo, aperte = 1.0, 1.0, 0.0, []
    for o in sorted(ops):
        for p in sorted(aperte):
            if p[0] <= o[0]: cap += p[1] * p[2]; picco = max(picco, cap); calo = min(calo, cap / picco - 1)
        aperte = [p for p in aperte if p[0] > o[0]]
        if len(aperte) >= max_pos: continue
        aperte.append((o[1], cap * rischio, o[5]))
    for p in sorted(aperte): cap += p[1] * p[2]; picco = max(picco, cap); calo = min(calo, cap / picco - 1)
    return cap, calo

def sintesi(per_str, ops_tutte, anni):
    """per_str: {nome: (classe, [netti])}."""
    medie = {n: media(v) for n, (c, v) in per_str.items() if v}
    classi = {}
    for n, (c, v) in per_str.items():
        if v: classi.setdefault(c, []).append(media(v))
    cap, calo = portafoglio(ops_tutte)
    return dict(pos=sum(1 for x in medie.values() if x > 0) / max(1, len(medie)), r=media(list(medie.values())),
                classi={c: media(v) for c, v in classi.items()}, annuo=(cap ** (1 / anni) - 1) if cap > 0 else -1, calo=calo,
                n=len(ops_tutte) / anni)

def main():
    print("\nScarico i dati giornalieri...")
    strumenti = []
    for nome, classe, gruppo, s1, s2 in STRUMENTI:
        dati = carica_giornaliero(nome, s1, s2)
        if len(dati) > 600: strumenti.append(Strumento(nome, classe, gruppo, dati))
    A = [s for s in strumenti if s.gruppo == "A"]; B = [s for s in strumenti if s.gruppo == "B"]
    print(f"\n{len(A)} strumenti nel gruppo A, {len(B)} nel gruppo B. R = distanza dello stop; netto = dopo i costi.\n")
    ordine_classi = ["cripto", "materie", "indici", "azioni", "valute"]
    for fam, varianti in VARIANTI.items():
        print(f"=== FAMIGLIA {fam.upper()} ===")
        print(f"   {'variante':<26}| {'A prova: % positivi, R medio':^30} | {'VERIFICA (B tutto + A ultimo 40 %)':^36} | per classe (verifica)")
        risultati = []
        for p in varianti:
            prova, verif, ops_v = {}, {}, []
            anni_v = 0.0
            for S in strumenti:
                ops = operazioni(S, fam, p)
                if S.gruppo == "A":
                    prova[S.nome] = (S.classe, [o[5] for o in ops if o[0] < S.taglio])
                    v = [o for o in ops if o[0] >= S.taglio]
                    anni_v = max(anni_v, (S.T[-1] - S.taglio) / (365 * 86400))
                else:
                    v = ops; anni_v = max(anni_v, (S.T[-1] - S.T[0]) / (365 * 86400))
                verif[S.nome] = (S.classe, [o[5] for o in v]); ops_v += v
            sp = sintesi(prova, [], 1.0); sv = sintesi(verif, ops_v, anni_v)
            risultati.append((p, sp, sv, verif))
            cl = "  ".join(f"{c[:4]} {sv['classi'].get(c, 0):+.2f}" for c in ordine_classi)
            print((f"   {str(p):<26}| {sp['pos'] * 100:>8.0f} %  {sp['r']:>+8.3f}           | {sv['pos'] * 100:>8.0f} %  {sv['r']:>+8.3f}  "
                   f"calo {sv['calo'] * 100:>4.0f} %      | {cl}").replace(".", ","), flush=True)
        p, sp, sv, verif = max(risultati, key=lambda r: r[1]["r"])
        # controllo a caso sugli stessi strumenti e periodi della verifica
        rc = []
        for seme in range(10):
            rng = random.Random(seme); per = {}
            for S in strumenti:
                vere = operazioni(S, fam, p); giorni = max(1, len(S.C) - 210)
                ql = media([1.0 if o[3] > 0 else 0.0 for o in vere]) if vere else 0.5
                ops = operazioni(S, fam, p, (rng, len(vere) / giorni, ql))
                v = [o for o in ops if o[0] >= S.taglio] if S.gruppo == "A" else ops
                per[S.nome] = (S.classe, [o[5] for o in v])
            rc.append(sintesi(per, [], 1.0)["r"])
        caso_r = media(rc)
        ok = (sv["pos"] >= 0.70 and sv["r"] > 0.05 and all(sv["classi"].get(c, -1) > 0 for c in ordine_classi) and sv["calo"] >= -0.20
              and sv["r"] >= caso_r + 0.05)
        print(f"   SCELTA in prova: {p}")
        print("   per strumento (verifica, R netto medio):  " + "  ".join(f"{n} {media(v):+.2f}" for n, (c, v) in verif.items() if v).replace(".", ","))
        print((f"   VERDETTO: positivi {sv['pos'] * 100:.0f} % (>= 70), R medio {sv['r']:+.3f} (> +0,05), classi tutte positive: "
               f"{'si' if all(sv['classi'].get(c, -1) > 0 for c in ordine_classi) else 'no'}, calo portafoglio {sv['calo'] * 100:.0f} % (>= -20), "
               f"annuo portafoglio {sv['annuo'] * 100:+.1f} %, a caso R medio {caso_r:+.3f} (serve +0,05 in piu') -> {'PROMOSSA' if ok else 'BOCCIATA'}\n").replace(".", ","), flush=True)

if __name__ == "__main__":
    main()
