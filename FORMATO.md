# Formato tecnico di Testo Mutante (v1)

Descrizione completa del formato, per chi vuole verificare o reimplementare.
Implementazioni di riferimento: `src/tm_motore.py` (Python) e il motore dentro `web/testo_mutante.html` (WebCrypto).
Tutti gli interi sono big-endian.

## Primitive

| Uso | Algoritmo |
|---|---|
| Cifratura di messaggi, file, archivio, esportazione | AES-256-GCM, nonce casuale di 12 byte, tag di 16 byte |
| Catena delle chiavi | HMAC-SHA256 |
| PIN dell'archivio (app) | scrypt, N = 2^17, r = 8, p = 1 |
| PIN dell'archivio (web) e password `.tmkey` | PBKDF2-HMAC-SHA256, 600.000 iterazioni |

## Giorno

`giorno` = numero ordinale della data **UTC** (1 gennaio dell'anno 1 = 1; come `date.toordinal()` di Python).
`EPOCA` = giorno del 1/1/2026.

## Abbinamento e chiavi

- Segreto: 20 byte casuali.
- Codice: `base32(segreto)` (32 caratteri) + i primi 4 caratteri di `base32(SHA256("TM1-controllo" ‖ segreto)[0:5])`,
  in gruppi da 4 separati da `-`. In lettura: maiuscole; `0→O`, `1→I`, `8→B`; tutto ciò che non è `A-Z2-7` viene ignorato.
- `K(EPOCA) = HMAC(segreto, "TM1-origine")`
- `K(g+1) = HMAC(K(g), "TM1-avanza")` — a senso unico.
- Chiave dei messaggi del giorno g: `HMAC(K(g), "TM1-messaggi")`; dei file: `HMAC(K(g), "TM1-file")`.
- L'archivio conserva, per contatto, solo `K(oggi − 6)` e il suo giorno. Le chiavi precedenti non esistono più.
- Un messaggio del giorno `g` si apre se `oggi − 6 ≤ g ≤ oggi + 1`.

## Messaggio di testo (`TM1:`)

```
"TM1:" + b64(testa ‖ nonce ‖ cifrato) + ":"
testa   = versione (1 byte, = 1) ‖ giorno (4 byte)        ← anche dato aggiuntivo autenticato
chiaro  = ora_ms (8) ‖ numero_unico (8) ‖ lunghezza (4) ‖ testo UTF-8 ‖ zeri fino a multiplo di 64
```

`b64` = Base64 standard con `/` sostituito da `-` e senza `=` finali. In lettura si accettano spazi e a capo.

## File (`.tmut`)

```
"TMUT" (4) ‖ versione (1) ‖ giorno (4) ‖ nonce (12) ‖ cifrato        ← i primi 9 byte sono dato autenticato
chiaro = ora_ms (8) ‖ numero_unico (8) ‖ tipo (1) ‖ gruppo (8) ‖ parte (2) ‖ totale (2)
         ‖ dimensione_totale (8) ‖ lung_nome (2) ‖ nome UTF-8 ‖ lung_dati (4) ‖ dati
         ‖ zeri fino a multiplo di 256
```

- `tipo`: 0 = messaggio di testo (si mostra a schermo), 1 = file, 2 = pacchetto di più file.
- `gruppo`: 8 byte casuali uguali per tutte le parti dello stesso file; `parte` parte da 1.
- Il nome è ripulito alla lettura (niente percorsi, niente caratteri vietati da Windows).
- Ogni parte è cifrata e autenticata da sola; alla ricomposizione si verificano ordine, totale e dimensione.
- Nome dei file: `TM_<primi 8 esadecimali del gruppo>.tmut` oppure `TM_<…>_parteNNdiMM.tmut`.

### Pacchetto (tipo 2)

I dati ricomposti di un pacchetto (il nome registrato è «N file») sono:

```
"TMPK" (4) ‖ numero_file (4) ‖ per ogni file: lung_nome (2) ‖ nome UTF-8 ‖ dimensione (8) ‖ contenuto
```

I nomi dentro un pacchetto sono già resi unici («foto.jpg», «foto (2).jpg»). All'estrazione vengono
ripuliti come sopra e l'app li scrive in una cartella nuova, senza sovrascrivere.

## Archivio locale

App: file `testo_mutante.dat`

```
"TMV1" ‖ sale (16) ‖ nonce (12) ‖ AES-GCM(chiave = scrypt(PIN, sale), JSON, dato autenticato = "TMV1" ‖ sale)
```

Web: in `localStorage["testoMutante.v1"]` un JSON `{v, salt, nonce, ct}` (Base64) con chiave = PBKDF2(PIN, sale).

Contenuto JSON: `{"contatti": {nome: {"k": esadecimale di K(d), "d": giorno, "creato": testo}}, "visti": {numero_unico: giorno}}`.

## Esportazione dei contatti (`.tmkey`)

```
"TMEX" (4) ‖ versione (1) ‖ sale (16) ‖ iterazioni (4) ‖ nonce (12) ‖ AES-GCM(chiave = PBKDF2(password, sale, iterazioni))
dato autenticato = i primi 25 byte
chiaro = JSON {"v": 1, "esportato": testo, "contatti": {…come sopra…}}
```

All'importazione un contatto è "già presente" se, portate le due chiavi allo stesso giorno, coincidono.
