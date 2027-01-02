#!/usr/bin/env python3
"""Prove del guardiano con prezzi finti:  python guardiano/prova_guardiano.py"""
import guardiano as G

D = G.GIORNO
S = G.leggi_soglie()
T0 = next(s for s in S if s["tipo"] == "scadenza")["giorno"] - 20 * D   # 11/01/2027
PREZZI = {"XBTUSDC": 47000.0, "ZECUSD": 990.0, "SOLXBT": 0.00122}
serie = lambda valori: lambda c, ora: [(t, x) for t, x in valori[c] if t + D <= ora]
piatta = lambda **mod: {c: [(T0 + i * D, mod.get(c, {}).get(i, p)) for i in range(30)] for c, p in PREZZI.items()}

def giro(stato, giorno, valori, consegna=True):
    mandati = []
    _, ok = G.controlla(S, stato, T0 + giorno * D + 300, serie(valori),
                        lambda titolo, testo: (mandati.append(titolo), consegna)[1])
    return mandati, ok

st = {}
assert giro(st, 5, piatta())[0] == []                                           # niente scatta
assert len(giro(st, 6, piatta(ZECUSD={5: 929.0}))[0]) == 1                      # ZEC sotto 930
assert giro(st, 7, piatta(ZECUSD={5: 929.0, 6: 900.0}))[0] == []                # una volta sola
st = {}; giro(st, 5, piatta())
assert len(giro(st, 9, piatta(XBTUSDC={6: 52000.0}))[0]) == 1                   # recupera i giorni saltati
st = {}
assert giro(st, 5, piatta(ZECUSD={1: 800.0}))[0] == []                          # storia vecchia ignorata
assert giro(st, 5, piatta(ZECUSD={4: 930.0, 5: 500.0}))[0] == []                # uguale alla soglia e candela aperta: no
st = {}
m, ok = giro(st, 6, piatta(SOLXBT={5: 0.00119}), consegna=False); assert len(m) == 1 and not ok
assert len(giro(st, 6, piatta(SOLXBT={5: 0.00119}))[0]) == 1                    # se non consegnato riprova
st = {}
assert len(giro(st, 20, piatta())[0]) == 1                                      # scadenza
assert giro(st, 21, piatta())[0] == []
print("tutte le prove superate")
