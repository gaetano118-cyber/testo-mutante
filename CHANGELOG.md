# Novità

## 1.4.0 — 26/11/2026
- Più file insieme: si scelgono con Ctrl, o da cartelle diverse con «＋ Aggiungi», e diventano
  un unico pacchetto `.tmut` (diviso in parti se serve). Fino a 1000 file.
- Apertura di un pacchetto: con l'app i file vengono estratti in una cartella nuova
  («Da Mario 26-11-2026 15.02»), senza mai sovrascrivere niente; nella pagina web ogni file
  ha il suo Salva, più «Salva tutti».

## 1.3.0 — 26/11/2026
- Installer per Windows (Inno Setup): senza amministratore, associazione dei file `.tmut`,
  dati in `%APPDATA%\TestoMutante`, alla disinstallazione chiede se cancellarli.
- Guida completa dentro l'app e la pagina web (e in `GUIDA.md`): abbinamento passo per passo,
  dove stanno i dati, backup, limiti.
- Backup: esporta e importa i contatti in un file `.tmkey` protetto da password, uguale tra app e pagina web.
- Doppio clic su una sola parte di un file diviso: le altre vengono trovate da sole.
- Icona; pulsanti rinominati («＋ Abbina», «⤓ Importa codice», «📖 Guida», «⇅ Backup»).
- Hash SHA-256 dell'EXE calcolato con PowerShell (prima usciva vuoto).

## 1.2.0
- File `.tmut`: qualsiasi file cifrato, diviso in parti (10, 18, 95 MB o intero), nome cifrato.
- «Cifra in un file .tmut» anche per i messaggi.

## 1.1.0
- Pagina web compatibile con l'app, utilizzabile online o offline, anche sul telefono.
- Plugin WordPress.

## 1.0.0
- Prima versione: messaggi `TM1:`, abbinamento, chiave a cricchetto giornaliera, avviso di riuso.
