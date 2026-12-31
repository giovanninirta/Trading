# 🎯 Cecchino 29 Stop
**BTC guida · versione D · Rev 11 · SIMULATO** (nessun ordine reale)

## ⬇️ 1.980,72 $   (-0,96 %)

Capitale di partenza 2.000 $ simulati · attivo da 34 giorni · ultimo controllo 2026-12-31 00:10 UTC

| Posizioni aperte | Ordini in attesa | Operazioni chiuse | Vinte | Risultato medio | Scatti di BTC | Ordini scaduti |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| **5** | **3** | **0** | **0 %** | **+0,00 R** | **2** | **0** |

**BTC adesso:** ultima candela 4h chiusa alle 2026-12-31 00:00: **+2,1 ATR (serve oltre 2,0)**

### Posizioni aperte

| | Dal (UTC) | Prezzo d'ingresso | Prezzo ora | Variazione | Risultato | Stop | Fase | Da |
|---|---|--:|--:|--:|--:|--:|:-:|--:|
| 🔴 **SAND** | 2026-12-31 00:01 | 0,0295 | 0,0293 | -0,6 % | -5,03 $ | 0,0290 | 1 | 0 h |
| 🔴 **XTZ** | 2026-12-31 00:01 | 0,1927 | 0,1911 | -0,8 % | -5,96 $ | 0,1887 | 1 | 0 h |
| 🔴 **MANA** | 2026-12-31 00:01 | 0,0456 | 0,0453 | -0,7 % | -4,70 $ | 0,0446 | 1 | 0 h |
| 🔴 **COMP** | 2026-12-31 00:01 | 10,3101 | 10,2780 | -0,3 % | -3,10 $ | 10,1549 | 1 | 0 h |
| 🔴 **LINK** | 2026-12-31 00:10 | 7,6483 | 7,6430 | -0,1 % | -0,49 $ | 7,4871 | 1 | 0 h |

### Ordini stop in attesa

| Moneta | Compra se sale a | Prezzo ora | Manca | Scade (UTC) |
|---|--:|--:|--:|---|
| **AXS** | 0,5377 | 0,5355 | +0,41 % | 2026-12-31 04:00 |
| **AAVE** | 97,0368 | 96,8900 | +0,15 % | 2026-12-31 04:00 |
| **INJ** | 5,1536 | 5,1270 | +0,52 % | 2026-12-31 04:00 |

**Ultimo scatto di BTC:** 2026-12-31 00:00 UTC, +2,1 ATR (+3,28 %) → SAND (4,1 ATR), XTZ (2,5 ATR), AXS (2,3 ATR), MANA (2,0 ATR), AAVE (1,8 ATR), COMP (1,8 ATR), INJ (1,7 ATR), LINK (1,7 ATR)

---

## Come agisce

**In una frase:** quando Bitcoin fa uno scatto forte verso l'alto, il bot compra per qualche ora le monete che lo hanno seguito con piu' forza, e le rivende quando lo slancio finisce.

**Carattere:** come Cecchino 29, ma non compra subito: mette un ordine un po' sopra il prezzo e compra solo se la moneta continua a salire, cosi' salta le monete che si girano appena finito lo scatto.

### 1 · Aspetta lo scatto di BTC
Ogni 4 ore, alla chiusura della candela (01, 05, 09, 13, 17, 21 ora italiana d'inverno; un'ora dopo d'estate), il bot guarda quanto e' salita BTC.
C'e' uno **scatto** quando BTC chiude la candela da 4 ore **in salita di oltre 2,0 volte il suo ATR**. L'ATR e' l'oscillazione media di BTC nelle ultime 14 candele da 4 ore: la soglia si adatta da sola, piu' alta quando il mercato e' agitato, piu' bassa quando e' calmo. Con i prezzi di oggi (ATR di BTC circa 840 $) vuol dire una salita di almeno **1.679 $**, cioe' circa **3,4 %** in 4 ore.
Le candele rosse non contano: il bot compra soltanto (solo long).

### 2 · Sceglie le monete
Guarda 29 monete (tutti i perpetui Kraken con storia lunga, BTC escluso): AAVE, ADA, DOGE, DOT, ETH, LINK, LTC, NEAR, SOL, TRX, UNI, XRP, ALGO, APE, ARB, ATOM, AVAX, AXS, BCH, COMP, CRV, ETC, FIL, INJ, MANA, OP, SAND, XLM, XTZ.
Compra quelle che **nella stessa candela sono salite di oltre 1,7 volte il loro ATR**, cioe' che hanno seguito BTC con forza.
Se sono di piu', prende le **5 piu' forti**. Non compra due volte la stessa moneta, non tiene mai piu' di 5 posizioni insieme,
e la somma delle posizioni non supera 3 volte il capitale.
**Non compra subito:** per ogni moneta scelta mette un **ordine stop 0,1 ATR sopra la chiusura** della candela
(circa 0,2-0,3 % piu' in alto), valido 4 ore. Compra solo se il prezzo continua a salire fino a quel livello: cosi' salta le monete che si girano appena finito lo scatto.
Se in 4 ore il prezzo non ci arriva, l'ordine scade e l'operazione salta (circa 1 ordine su 4).
Se il controllo arriva oltre 45 minuti dopo la chiusura, il segnale si salta: entrare tardi non conviene.

### 3 · Quanto compra
Ogni operazione rischia lo **0,75 % del capitale** (15 $ su 2.000 $): e' quanto si perde se il prezzo tocca lo stop iniziale.
La quantita' si calcola cosi': rischio diviso la distanza dello stop. *Esempio:* ETH a 3.000 $ con ATR di 60 $ → stop 1,0 ATR sotto = 2.940 $;
15 $ / 60 $ = 0,25 ETH, cioe' una posizione da circa 750 $.
Il rischio si ricalcola sul capitale del momento (interesse composto).

### 4 · Come esce
| Situazione | Cosa fa lo stop |
|---|---|
| Subito dopo l'ingresso | **1,0 ATR sotto** il prezzo pagato (se lo tocca: −1 R = −0,75 % del capitale) |
| Il prezzo sale di 1,0 ATR | lo stop va al **pareggio** (prezzo d'ingresso): da qui l'operazione non puo' piu' perdere, a parte i costi |
| Il prezzo continua a salire | lo stop **segue il massimo** raggiunto a 1,5 ATR di distanza, e puo' solo salire |
| Passano 16 ore senza superare +3 ATR | **chiude** al prezzo del momento: lo slancio dello scatto e' finito |
| Supera +3 ATR (**fase 2**) | niente piu' limite di tempo; la distanza dello stop si allarga di 0,10 ATR per ogni ATR oltre 3 (es. a +5 ATR: 1,7 ATR) per lasciarla correre |

Lo stop si controlla ogni 15 minuti sulle candele da 15 minuti.

### 5 · Costi simulati
Compra al prezzo di vendita del mercato (*ask*) e vende a quello di acquisto (*bid*): lo spread vero e' pagato.
In piu' 0,07 % di commissione per ordine e il funding dei perpetui (0,01 % ogni 8 ore).

### Cosa aspettarsi (test sul 2023-2026, crollo 2022 escluso)
circa 2 scatti di BTC al mese, circa 90 operazioni all'anno (circa 25 ordini all'anno scadono), rendimento **+30 % all'anno (test 2023-2026)**, calo massimo **-12 %**.
Questi numeri vengono da un'ottimizzazione sugli stessi dati del passato: **dal vivo e' normale che siano piu' bassi**. Questo bot serve a scoprirlo senza rischiare soldi,
confrontandolo con [Cecchino 29](../rev8/README.md) che riceve gli stessi segnali ma compra subito.
I mesi senza scatti di BTC sono normali: il bot resta fermo.


**Come leggere il cruscotto:** R = risultato diviso il rischio (−1 R = stop iniziale pieno; +2 R = guadagno doppio del rischio). Fase 1 = normale; fase 2 = l'operazione corre oltre +3 ATR. Ogni operazione e' nel file [registro.csv](registro.csv).

<details><summary>Note tecniche</summary>

BOT "CECCHINO 29 STOP" (BTC guida, versione D) - Rev 11 - MODALITA' SIMULATA (nessun ordine, nessuna chiave API)  
Rev 11: regola identica a Cecchino 29 (Rev 8), cambia SOLO l'ingresso: invece di comprare subito alla chiusura della  
candela, mette un ORDINE STOP 0,1 ATR sopra la chiusura, valido 4 ore. Compra solo se il prezzo continua a salire  
fino a quel livello; altrimenti l'ordine scade e l'operazione salta. Lo stop si mette a 1 ATR sotto il prezzo pagato.  
Test 2023-2026 (test/cecchino_29_stop_ingresso_rev1.py): +29,9 %/anno, calo -12 % contro +29,7 % e -14 % di Rev 8;  
migliore in tutti e tre i gruppi (12 liquide, 17 nuove, 29). Gira accanto a Rev 8 per confrontarli dal vivo.  
  
Regola (perpetui Kraken, solo long, candele da 4 ore):  
  SEGNALE    una candela da 4 ore di BTC chiude in salita di oltre 2 ATR (ATR 14 candele)  
  COSA COMPRA le 29 monete salite di oltre 1,7 ATR nella stessa candela (al massimo 5, le piu' forti), con un  
             ordine stop 0,1 ATR sopra la chiusura valido 4 ore (se il controllo arriva oltre 45 minuti dopo la chiusura,  
             il segnale si salta). Eseguito sulle candele da 15 minuti (al livello, o all'apertura se il prezzo ci  
             salta sopra) o sul prezzo "ask" del momento; +0,03 % di slittamento.  
  STOP       1,0 ATR sotto il prezzo pagato; a pareggio quando il prezzo sale di 1 ATR; poi segue il massimo a 1,5 ATR  
  FASE 1     se dopo 16 ore dalla chiusura del segnale la posizione non ha superato +3 ATR, si chiude  
  FASE 2     sopra +3 ATR: niente limite di tempo, lo stop segue il massimo a 1,5 + 0,10 x (guadagno - 3) ATR  
  RISCHIO    0,75 % del capitale per operazione (se scatta lo stop iniziale si perde lo 0,75 %);  
             al massimo 5 posizioni aperte e posizioni totali al massimo 3 volte il capitale  
Costi simulati: acquisto al prezzo "ask" (o al livello dell'ordine + mezzo spread + 0,03 %), vendita al "bid" (spread vero), 0,07 % di commissione per ordine,  
funding 0,01 % ogni 8 ore. Lo stop si controlla sulle candele da 15 minuti, come nel test.  
  
Gira ogni 15 minuti su GitHub. File aggiornati:  
  stato.json    memoria del bot      registro.csv  operazioni simulate      README.md  cruscotto
</details>
