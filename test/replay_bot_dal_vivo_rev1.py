#!/usr/bin/env python3
"""
REPLAY DEI BOT DAL VIVO SENZA RITARDO DI GITHUB - Rev 1
Rifa' sui prezzi reali di Kraken, dal giorno di partenza di ogni bot a oggi, le stesse regole dei bot "BTC guida",
come se ogni controllo fosse arrivato puntuale alla chiusura della candela (ingresso al prezzo di chiusura).
Dati scaricati freschi (non dalla cache dei test): 1h degli ultimi 130 giorni, 15 min dalla partenza dei bot.
Motore: genetico_cecchino_rev1.simula (long) e genetico_short_rev1.simula (short), gli stessi dei test.
Costi: 0,07 % x2 + spread attuale + 0,05 % ritardo + funding. Rischio 0,75 %, leva 3. Capitale 2.000 $ ciascuno.
Uso (nella cartella dati):  python ../replay_bot_dal_vivo_rev1.py
"""
import calendar, json, os, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from genetico_btc_guida_rev2 import spread, SPREAD_DEFAULT
from verifica_monete_nuove_btc_guida_rev1 import LIQUIDE12, NUOVE
import genetico_cecchino_rev1 as G
import genetico_short_rev1 as S
from cecchino_piu_short_rev1 import portafoglio, SHORT1, CECCHINO

API = "https://futures.kraken.com/api/charts/v1/trade/PF_{m}USD/{tf}?from={a}&to={b}"
PARTENZE = {"Cecchino": "2026-11-24 23:10", "Segugio": "2026-11-24 23:10", "Cecchino 29": "2026-11-25 19:45",
            "Segugio Short": "2026-11-26 16:58", "Cecchino + Short": "2026-11-26 16:58"}
SEGUGIO = dict(CECCHINO, tipo="pct", btc_pct=1.25)

def ts(s): return calendar.timegm(time.strptime(s, "%Y-%m-%d %H:%M"))
def txt(t): return time.strftime("%Y-%m-%d %H:%M", time.gmtime(t))

def scarica(m, tf, da, a):
    passo = {"1h": 3600, "15m": 900}[tf]; out = {}; t = da
    while t < a:
        b = min(t + 1500 * passo, a)
        for tentativo in range(3):
            try:
                req = urllib.request.Request(API.format(m=m, tf=tf, a=t, b=b), headers={"User-Agent": "replay-bot"})
                with urllib.request.urlopen(req, timeout=30) as r: js = json.load(r)
                break
            except Exception:
                js = {}; time.sleep(2 + 3 * tentativo)
        for c in js.get("candles", []):
            x = int(c["time"]) // 1000
            out[x] = (x, float(c["open"]), float(c["high"]), float(c["low"]), float(c["close"]))
        t = b; time.sleep(0.2)
    ora = int(time.time())
    return [out[k] for k in sorted(out) if k + passo <= ora]          # solo candele chiuse

def main():
    ora = int(time.time()); da1h = ora - 130 * 86400; da15 = ts("2026-11-20 00:00")
    SP = spread(); monete = {}
    print(f"\nScarico i dati freschi da Kraken (fino al {txt(ora)} UTC)...")
    for m in ["XBT"] + LIQUIDE12 + NUOVE:
        uno = scarica(m, "1h", da1h, ora)
        q = scarica(m, "15m", da15, ora) if m != "XBT" else []
        if len(uno) < 1000 or (m != "XBT" and len(q) < 500): print(f"   {m}: dati insufficienti, esclusa"); continue
        monete[m] = G.Moneta(m, uno, q, SP.get(m, SPREAD_DEFAULT))
    btc = monete.pop("XBT")
    liq = [monete[m] for m in LIQUIDE12 if m in monete]; tutte = list(monete.values())
    ultimo = min(M.QT[-1] for M in tutte)
    print(f"{len(tutte)} monete. Ultima candela 15 min comune: {txt(ultimo)} UTC.\n")
    bot = {"Cecchino": (CECCHINO, G.simula, liq), "Segugio": (SEGUGIO, G.simula, liq),
           "Cecchino 29": (CECCHINO, G.simula, tutte), "Segugio Short": (SHORT1, S.simula, tutte)}
    risultati = {}
    for nome, (g, sim, gr) in bot.items():
        ops, cap, calo, _ = sim(g, btc, gr, ts(PARTENZE[nome]) - g["ore"] * 3600, ora)
        ops = [o for o in ops if o[0] >= ts(PARTENZE[nome]) - 45 * 60]          # segnali dopo la partenza del bot
        risultati[nome] = ops
    risultati["Cecchino + Short"] = None
    lato = {"Cecchino": "long", "Segugio": "long", "Cecchino 29": "long", "Segugio Short": "short"}
    for nome in PARTENZE:
        if nome == "Cecchino + Short":
            l = [o for o in risultati["Cecchino 29"] if o[0] >= ts(PARTENZE[nome]) - 45 * 60]
            cap, calo, _, prese = portafoglio({"long": l, "short": risultati["Segugio Short"]})
            elenco = [(o, "long") for o in l] + [(o, "short") for o in risultati["Segugio Short"]]
        else:
            cap, calo, _, prese = portafoglio({lato[nome]: risultati[nome]}, leva=3.0)
            elenco = [(o, lato[nome]) for o in risultati[nome]]
        print(f"=== {nome} (dal {PARTENZE[nome]} UTC): {len(prese)} operazioni, capitale {2000 * cap:,.2f} $ "
              f"({(cap - 1) * 100:+.1f} %), calo massimo {calo * 100:.1f} % ===".replace(",", "X").replace(".", ",").replace("X", "."))
        presi = {(p[0], p[1], round(p[2], 9)) for p in prese}
        for o, la in sorted(elenco):
            if (o[0], la, round(o[3], 9)) not in presi: continue          # non presa dal portafoglio comune
            aperta = " (ANCORA APERTA: valutata all'ultimo prezzo)" if o[4] >= ultimo else ""
            print(f"   {txt(o[0])} -> {txt(o[4])}  {la:<5} {o[1]:<5} R netto {o[3]:+.2f}{aperta}".replace(".", ","))
        print()
    print("Nota: R netto = risultato in multipli del rischio (0,75 % del capitale); -1 = stop iniziale pieno.\n"
          "Le operazioni sono quelle che il portafoglio prende (max posizioni, leva 3, una per moneta).")

if __name__ == "__main__":
    main()
