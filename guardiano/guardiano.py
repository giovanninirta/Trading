#!/usr/bin/env python3
"""
GUARDIANO - Rev 1. Solo avvisi: nessun ordine, nessuna chiave API di Kraken.

Dopo la chiusura giornaliera (00:00 UTC) confronta le chiusure Kraken con le soglie di soglie.txt.
Se una scatta manda un avviso:
  - una "issue" su GitHub assegnata al proprietario (arriva nell'app GitHub e per email)
  - una notifica ntfy sull'iPhone, se il segreto NTFY_TOPIC e' impostato
Ogni soglia avvisa una volta sola (cambiando la riga in soglie.txt si riarma).
Controlla anche le chiusure dei giorni eventualmente saltati. Stato in stato.json, cruscotto in README.md.

Uso:  python guardiano/guardiano.py            controllo normale (se oggi ha gia' controllato, esce subito)
      python guardiano/guardiano.py --prova    manda un avviso di prova sui canali configurati
Solo libreria standard.
"""
import json, os, sys, time, urllib.request
from datetime import datetime, timezone

QUI = os.path.dirname(os.path.abspath(__file__))
SOGLIE, STATO, CRUSCOTTO = (os.path.join(QUI, f) for f in ("soglie.txt", "stato.json", "README.md"))
NOMI = {"XBTUSDC": "BTC/USDC", "ZECUSD": "ZEC/USD", "SOLXBT": "SOL/BTC", "XBTUSD": "BTC/USD"}
GIORNO = 86400

def data(t): return datetime.fromtimestamp(t, timezone.utc).strftime("%d/%m/%Y")
def num(x): return (f"{x:,.2f}" if x >= 10 else f"{x:.6f}").replace(",", "X").replace(".", ",").replace("X", ".")

def leggi_soglie(path=SOGLIE):
    out = []
    with open(path, encoding="utf-8") as f:
        for n, riga in enumerate(f, 1):
            riga = riga.strip()
            if not riga or riga.startswith("#"): continue
            p = [x.strip() for x in riga.split(";")]
            try:
                if p[0].upper() == "SCADENZA":
                    t = datetime.strptime(p[1], "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()
                    out.append({"tipo": "scadenza", "giorno": int(t), "azione": p[2], "id": f"SCADENZA {p[1]}"})
                else:
                    coppia, verso, prezzo = p[0].upper(), p[1].lower(), float(p[2])
                    if verso not in ("sopra", "sotto") or prezzo <= 0: raise ValueError
                    out.append({"tipo": "prezzo", "coppia": coppia, "verso": verso, "prezzo": prezzo, "azione": p[3],
                                "id": f"{coppia} {verso} {p[2]}"})
            except (ValueError, IndexError):
                raise SystemExit(f"soglie.txt, riga {n} scritta male: {riga}")
    if not out: raise SystemExit("soglie.txt non contiene soglie")
    return out

def scarica(url, dati=None, intestazioni=None):
    errore = None
    for tentativo in range(3):
        try:
            req = urllib.request.Request(url, data=dati, headers={"User-Agent": "guardiano", **(intestazioni or {})})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:
            errore = e; time.sleep(3 * (tentativo + 1))
    raise RuntimeError(f"richiesta non riuscita: {errore}")

def chiusure(coppia, ora):
    """Candele giornaliere CHIUSE: [(inizio, chiusura)]."""
    js = scarica(f"https://api.kraken.com/0/public/OHLC?pair={coppia}&interval=1440")
    if js.get("error"): raise RuntimeError(f"Kraken, coppia {coppia}: {js['error']}")
    righe = next(v for k, v in js["result"].items() if k != "last")
    return [(int(c[0]), float(c[4])) for c in righe if int(c[0]) + GIORNO <= ora]

def avvisa(titolo, testo):
    """True se almeno un canale ha consegnato l'avviso."""
    riuscito = False
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if topic:
        try:   # formato JSON: accetta accenti ed emoji nel titolo
            corpo = json.dumps({"topic": topic, "title": titolo, "message": testo, "priority": 5,
                                "tags": ["rotating_light"]}).encode()
            scarica("https://ntfy.sh/", corpo, {"Content-Type": "application/json"}); riuscito = True
            print("avviso ntfy inviato")
        except Exception as e:
            print(f"ntfy non riuscito: {e}")
    repo, token = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_TOKEN")
    if repo and token:
        try:
            padrone = repo.split("/")[0]
            corpo = json.dumps({"title": titolo, "body": f"@{padrone}\n\n{testo}", "assignees": [padrone]}).encode()
            scarica(f"https://api.github.com/repos/{repo}/issues", corpo,
                    {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
            riuscito = True; print("issue GitHub creata")
        except Exception as e:
            print(f"issue GitHub non riuscita: {e}")
    if not riuscito: print("ATTENZIONE: nessun canale ha consegnato l'avviso")
    return riuscito

def controlla(soglie, stato, ora, prendi=chiusure, manda=avvisa):
    """Aggiorna stato e manda gli avvisi. Restituisce (righe per il cruscotto, tutto consegnato)."""
    oggi = ora - ora % GIORNO; ieri = oggi - GIORNO
    da = stato.get("controllato_fino", ieri - GIORNO) + GIORNO      # primo giorno di candela da controllare
    scattate = stato.setdefault("scattate", {})
    cache, righe, ok = {}, [], True
    for s in soglie:
        if s["tipo"] == "scadenza":
            if s["id"] not in scattate and ora >= s["giorno"]:
                if manda(f"Guardiano: scadenza del {data(s['giorno'])}", s["azione"]): scattate[s["id"]] = data(ora)
                else: ok = False
            stato_txt = f"⏰ avvisato il {scattate[s['id']]}" if s["id"] in scattate else f"tra {(s['giorno'] - oggi) // GIORNO} giorni"
            righe.append(f"| Scadenza {data(s['giorno'])} | | {stato_txt} | {s['azione']} |")
            continue
        c = s["coppia"]
        if c not in cache: cache[c] = prendi(c, ora)
        if not cache[c] or cache[c][-1][0] != ieri: raise RuntimeError(f"{c}: manca la chiusura del {data(ieri)}")
        nome = NOMI.get(c, c); ultima = cache[c][-1][1]
        oltre = lambda x: x > s["prezzo"] if s["verso"] == "sopra" else x < s["prezzo"]
        if s["id"] not in scattate:
            for t, x in cache[c]:
                if t >= da and oltre(x):
                    testo = (f"{nome} ha chiuso il {data(t)} a {num(x)} ({s['verso']} {num(s['prezzo'])}).\n"
                             f"DA FARE: {s['azione']}.\nSe nel frattempo il prezzo e' cambiato, controlla prima di agire.")
                    if manda(f"Guardiano: {nome} {s['verso']} {num(s['prezzo'])}", testo): scattate[s["id"]] = data(ora)
                    else: ok = False
                    break
        dist = (s["prezzo"] / ultima - 1) * 100
        stato_txt = f"🚨 scattata (avvisato il {scattate[s['id']]})" if s["id"] in scattate else f"manca {dist:+.1f} %".replace(".", ",")
        righe.append(f"| {nome} {s['verso']} {num(s['prezzo'])} | {num(ultima)} | {stato_txt} | {s['azione']} |")
    if ok: stato["controllato_fino"] = ieri
    return righe, ok

def main():
    if "--prova" in sys.argv:
        sys.exit(0 if avvisa("Guardiano: prova", "Se leggi questo sul telefono, gli avvisi funzionano.") else 1)
    ora = int(time.time())
    soglie = leggi_soglie()
    stato = {}
    if os.path.exists(STATO):
        with open(STATO) as f: stato = json.load(f)
    impronta = [s["id"] for s in soglie]
    ieri = ora - ora % GIORNO - GIORNO
    if stato.get("controllato_fino") == ieri and stato.get("soglie") == impronta:
        print("gia' controllato oggi"); return
    stato["soglie"] = impronta
    righe, ok = controlla(soglie, stato, ora)
    with open(STATO, "w") as f: json.dump(stato, f, indent=1)
    with open(CRUSCOTTO, "w", encoding="utf-8") as f:
        f.write("\n".join(["# 🛡️ Guardiano", "", f"Ultima chiusura controllata: **{data(ieri)}** (00:00 UTC). "
                           "Solo avvisi, nessun ordine. Soglie modificabili in [soglie.txt](soglie.txt).", "",
                           "| Soglia | Chiusura | Stato | Cosa fare |", "|---|--:|---|---|"] + righe) + "\n")
    print("\n".join(righe))
    if not ok: sys.exit(1)

if __name__ == "__main__":
    main()
