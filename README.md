# Trading

📌 **[Stato del progetto](STATO_PROGETTO.md)**: cosa è stato provato, cosa funziona, cosa gira adesso.

Tutti i bot sono **simulati**: seguono i prezzi veri di Kraken e registrano cosa avrebbero fatto, senza ordini reali e senza chiavi API. Ognuno parte con 2.000 simulati.

<!-- RIEPILOGO -->
## 📡 Situazione adesso

BTC **46.594 $** · aggiornato alle **14:21 UTC** del 02/01/2027 (ogni 10 minuti) · ATR 4 h di BTC 846 $

### Quanto manca al prossimo segnale
Il segnale conta solo **alla chiusura della candela**: guarda il movimento della candela in corso rispetto alla chiusura precedente.

| Segnale (bot) | Candela in corso | Movimento adesso | Serve alla chiusura | Manca | Chiude |
|---|---|--:|---|--:|---|
| **Long, BTC oltre 2 ATR** (Cecchino 29, Cecchino 29 Stop, Cecchino + Short) | 4 h dalle 12:00 | **−0,6 ATR** (−1,12 %) | oltre +2,0 ATR → BTC sopra **48.815 $** | **+2,6 ATR** = +2.222 $ (+4,77 %) | 16:00 UTC (tra 1 h 38 min) |
| **Short, BTC sotto −1,5 %** (Cecchino + Short) | 8 h dalle 08:00 | **−0,29 %** | sotto −1,5 % → BTC sotto **46.029 $** e BTC sotto 57.014 $ (media 160 × 1,05): ✅ sì | **−1,21 %** = −564 $ | 16:00 UTC (tra 1 h 38 min) |

### Bot

| Bot | Capitale (equity) | Risultato | Operazioni chiuse | Vinte | Risultato medio | Aperte | Ordini in attesa | Scatti BTC visti |
|---|--:|--:|:-:|:-:|:-:|:-:|:-:|:-:|
| [🎯 Cecchino 29](bot/rev8/README.md) | 🔴 **1.986,89 $** | −0,66 % | **5** | 40 % | -0,17 R | 0 | – | 2 |
| [🎯 Cecchino 29 Stop](bot/rev11/README.md) | 🔴 **1.973,64 $** | −1,32 % | **5** | 40 % | -0,35 R | 0 | 0 | 2 |
| [🎯 Cecchino + Short](bot/rev10/README.md) | 🔴 **1.992,91 $** | −0,35 % | **6** | 50 % | -0,08 R | 0 | – | 18 |

Capitale di partenza 2.000 $ simulati per bot; l'equity comprende le posizioni aperte ai prezzi di adesso.
<!-- /RIEPILOGO -->

## 🛡️ Guardiano
**[Soglie e stato](guardiano/)** · avvisa (non fa ordini) quando la chiusura giornaliera Kraken supera una soglia di [`guardiano/soglie.txt`](guardiano/soglie.txt). Gira insieme ai bot; [avviso di prova](https://github.com/giovanninirta/Trading/actions/workflows/guardiano.yml).

## 🚀 Bot attivi: "BTC guida" (dopo uno scatto forte di BTC)
Perpetui Kraken, simulati. Avviati ogni 10 minuti da cron-job.org ([esecuzioni](https://github.com/giovanninirta/Trading/actions/workflows/bot_btc_guida.yml)).

| Bot | Cosa fa | Monete | Dal | Test 2022-2026 |
|---|---|---|---|---|
| **[🎯 Cecchino 29](bot/rev8/README.md)** | **Long** quando BTC sale di oltre 2 ATR in 4 ore: compra le 5 monete che l'hanno seguito con più forza | 29 | 25/11/2026 | ≈ +31 %/anno, calo −14 % |
| **[🎯 Cecchino 29 Stop](bot/rev11/README.md)** | **Long**, come Cecchino 29 ma non compra subito: ordine stop 0,1 ATR sopra la chiusura, valido 4 ore (compra solo se la moneta continua a salire) | 29 | 27/11/2026 | 2023-2026: ≈ +30 %/anno, calo −12 % |
| **[🎯 Cecchino + Short](bot/rev10/README.md)** | **Long e short insieme** sullo stesso conto: Cecchino 29 + short quando BTC scende di oltre l'1,5 % in 8 ore ed è sotto la sua media | 29 | 26/11/2026 | ≈ +40 %/anno, calo −19 % |

Rischio 0,75 % del capitale per operazione, leva massima 3. I numeri dei test sono ottimisti (regole scelte guardando il passato): dal vivo è normale fare meno. Il confronto dal vivo dirà quale regge.

**Archiviati il 23/12/2026** (in [`bot/archivio`](bot/archivio), non girano più): Cecchino 12 monete (Rev 6), Segugio (Rev 7), Segugio Short (Rev 9, è il lato short di Cecchino + Short), Trend semplice e Trend più forte di BTC (Rev 2 e 3).

## 🧪 Test
- **[Ultimo risultato](test/risultati/ultimo.txt)** · [tutti i risultati](test/risultati/) · [esecuzioni](https://github.com/giovanninirta/Trading/actions/workflows/test.yml)
- Per lanciare un test: scrivere il nome dello script in `test/comando.txt` (una riga per script). GitHub lo esegue e salva l'output in `test/risultati/`.

## 📁 Cartelle
| Cartella | Contenuto |
|---|---|
| [`bot/rev8`](bot/rev8) · [`rev11`](bot/rev11) · [`rev10`](bot/rev10) | Bot attivi: Cecchino 29, Cecchino 29 Stop, Cecchino + Short |
| [`bot/riepilogo.py`](bot/riepilogo.py) | Aggiorna la "Situazione adesso" in cima a questa pagina |
| [`bot/archivio`](bot/archivio) | Bot non più attivi (Rev 2, 3, 6, 7, 9) e il vecchio workflow dei bot trend |
| [`bot/archivio_rev1`](bot/archivio_rev1) | Prima versione (10 monete in USDT), non più attiva |
| [`test/`](test) | Script di verifica delle strategie sui dati storici |

In ogni cartella dei bot: `README.md` = cruscotto, `registro.csv` = tutte le operazioni (compare alla prima operazione), `stato.json` = memoria del bot.
