# 🎯 Cecchino 29
**BTC guida · versione C · Rev 8 · SIMULATO** (nessun ordine reale)

## ⬆️ 2.026,49 $   (+1,32 %)

Capitale di partenza 2.000 $ simulati · attivo da 36 giorni · ultimo controllo 2026-12-31 08:01 UTC

| Posizioni aperte | Operazioni chiuse | Vinte | Risultato medio | Scatti di BTC |
|:-:|:-:|:-:|:-:|:-:|
| **4** | **1** | **0 %** | **-1,13 R** | **2** |

**BTC adesso:** ultima candela 4h chiusa alle 2026-12-31 08:00: **+0,2 ATR (serve oltre 2,0)**

### Posizioni aperte

| | Dal (UTC) | Prezzo d'ingresso | Prezzo ora | Variazione | Risultato | Stop | Fase | Da |
|---|---|--:|--:|--:|--:|--:|:-:|--:|
| 🟢 **XTZ** | 2026-12-31 00:01 | 0,1926 | 0,1960 | +1,8 % | +13,02 $ | 0,1887 | 1 | 8 h |
| 🟢 **AXS** | 2026-12-31 00:01 | 0,5371 | 0,5518 | +2,7 % | +27,44 $ | 0,5462 | 1 | 8 h |
| 🔴 **MANA** | 2026-12-31 00:01 | 0,0456 | 0,0456 | -0,0 % | -0,31 $ | 0,0447 | 1 | 8 h |
| 🟢 **AAVE** | 2026-12-31 00:01 | 96,9400 | 97,5400 | +0,6 % | +3,37 $ | 96,9400 | 1 | 8 h |

**Ultimo scatto di BTC:** 2026-12-31 00:00 UTC, +2,1 ATR (+3,28 %) → SAND (4,1 ATR), XTZ (2,5 ATR), AXS (2,3 ATR), MANA (2,0 ATR), AAVE (1,8 ATR), COMP (1,8 ATR), INJ (1,7 ATR), LINK (1,7 ATR)

### Ultime operazioni chiuse

| | Moneta | Entrata | Uscita | Risultato | R | Motivo |
|---|---|---|---|--:|--:|---|
| ❌ | SAND | 2026-12-31 00:00 | 2026-12-31 06:00 | -17,02 $ | -1,13 | stop iniziale |

---

## Come agisce

**In una frase:** quando Bitcoin fa uno scatto forte verso l'alto, il bot compra per qualche ora le monete che lo hanno seguito con piu' forza, e le rivende quando lo slancio finisce.

**Carattere:** come il Cecchino, ma a ogni scatto sceglie le monete piu' forti tra 29 invece che tra 12.

### 1 · Aspetta lo scatto di BTC
Ogni 4 ore, alla chiusura della candela (01, 05, 09, 13, 17, 21 ora italiana d'inverno; un'ora dopo d'estate), il bot guarda quanto e' salita BTC.
C'e' uno **scatto** quando BTC chiude la candela da 4 ore **in salita di oltre 2,0 volte il suo ATR**. L'ATR e' l'oscillazione media di BTC nelle ultime 14 candele da 4 ore: la soglia si adatta da sola, piu' alta quando il mercato e' agitato, piu' bassa quando e' calmo. Con i prezzi di oggi (ATR di BTC circa 891 $) vuol dire una salita di almeno **1.782 $**, cioe' circa **3,5 %** in 4 ore.
Le candele rosse non contano: il bot compra soltanto (solo long).

### 2 · Sceglie le monete
Guarda 29 monete (tutti i perpetui Kraken con storia lunga, BTC escluso): AAVE, ADA, DOGE, DOT, ETH, LINK, LTC, NEAR, SOL, TRX, UNI, XRP, ALGO, APE, ARB, ATOM, AVAX, AXS, BCH, COMP, CRV, ETC, FIL, INJ, MANA, OP, SAND, XLM, XTZ.
Compra quelle che **nella stessa candela sono salite di oltre 1,7 volte il loro ATR**, cioe' che hanno seguito BTC con forza.
Se sono di piu', prende le **5 piu' forti**. Non compra due volte la stessa moneta, non tiene mai piu' di 5 posizioni insieme,
e la somma delle posizioni non supera 3 volte il capitale.
Entra al primo controllo dopo la chiusura (entro 15-20 minuti). Se il controllo arriva oltre 45 minuti dopo, il segnale si salta: entrare tardi non conviene.

### 3 · Quanto compra
Ogni operazione rischia lo **0,75 % del capitale** (15 $ su 2.000 $): e' quanto si perde se il prezzo tocca lo stop iniziale.
La quantita' si calcola cosi': rischio diviso la distanza dello stop. *Esempio:* ETH a 3.000 $ con ATR di 60 $ → stop 1,0 ATR sotto = 2.940 $;
15 $ / 60 $ = 0,25 ETH, cioe' una posizione da circa 750 $.
Il rischio si ricalcola sul capitale del momento (interesse composto).

### 4 · Come esce
| Situazione | Cosa fa lo stop |
|---|---|
| Subito dopo l'ingresso | **1,0 ATR sotto** il prezzo d'ingresso (se lo tocca: −1 R = −0,75 % del capitale) |
| Il prezzo sale di 1,0 ATR | lo stop va al **pareggio** (prezzo d'ingresso): da qui l'operazione non puo' piu' perdere, a parte i costi |
| Il prezzo continua a salire | lo stop **segue il massimo** raggiunto a 1,5 ATR di distanza, e puo' solo salire |
| Passano 16 ore senza superare +3 ATR | **chiude** al prezzo del momento: lo slancio dello scatto e' finito |
| Supera +3 ATR (**fase 2**) | niente piu' limite di tempo; la distanza dello stop si allarga di 0,10 ATR per ogni ATR oltre 3 (es. a +5 ATR: 1,7 ATR) per lasciarla correre |

Lo stop si controlla ogni 15 minuti sulle candele da 15 minuti.

### 5 · Costi simulati
Compra al prezzo di vendita del mercato (*ask*) e vende a quello di acquisto (*bid*): lo spread vero e' pagato.
In piu' 0,07 % di commissione per ordine e il funding dei perpetui (0,01 % ogni 8 ore).

### Cosa aspettarsi (test sul 2022-2026)
circa 2 scatti di BTC al mese, circa 100 operazioni all'anno, rendimento **+31 % all'anno**, calo massimo **-14 %**.
Questi numeri vengono da un'ottimizzazione sugli stessi dati del passato: **dal vivo e' normale che siano piu' bassi**. Questo bot serve a scoprirlo senza rischiare soldi.
I mesi senza scatti di BTC sono normali: il bot resta fermo.


**Come leggere il cruscotto:** R = risultato diviso il rischio (−1 R = stop iniziale pieno; +2 R = guadagno doppio del rischio). Fase 1 = normale; fase 2 = l'operazione corre oltre +3 ATR. Ogni operazione e' nel file [registro.csv](registro.csv).

<details><summary>Note tecniche</summary>

BOT "CECCHINO 29" (BTC guida, versione C) - Rev 8 - MODALITA' SIMULATA (nessun ordine, nessuna chiave API)  
Rev 8: stessa regola del Cecchino (Rev 6), ma sceglie tra 29 monete invece di 12 (sempre max 5 posizioni).  
  
Regola (perpetui Kraken, solo long, candele da 4 ore):  
  SEGNALE    una candela da 4 ore di BTC chiude in salita di oltre 2 ATR (ATR 14 candele)  
  COSA COMPRA le 29 monete salite di oltre 1,7 ATR nella stessa candela (al massimo 5, le piu' forti),  
             subito dopo la chiusura della candela (se il controllo arriva oltre 45 minuti dopo, il segnale si salta)  
  STOP       1,0 ATR sotto l'ingresso; a pareggio quando il prezzo sale di 1 ATR; poi segue il massimo a 1,5 ATR  
  FASE 1     se dopo 16 ore dalla chiusura del segnale la posizione non ha superato +3 ATR, si chiude  
  FASE 2     sopra +3 ATR: niente limite di tempo, lo stop segue il massimo a 1,5 + 0,10 x (guadagno - 3) ATR  
  RISCHIO    0,75 % del capitale per operazione (se scatta lo stop iniziale si perde lo 0,75 %);  
             al massimo 5 posizioni aperte e posizioni totali al massimo 3 volte il capitale  
Costi simulati: acquisto al prezzo "ask", vendita al "bid" (spread vero), 0,07 % di commissione per ordine,  
funding 0,01 % ogni 8 ore. Lo stop si controlla sulle candele da 15 minuti, come nel test.  
  
Gira ogni 15 minuti su GitHub. File aggiornati:  
  stato.json    memoria del bot      registro.csv  operazioni simulate      README.md  cruscotto
</details>
