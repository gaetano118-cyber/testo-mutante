<p align="center"><img src="windows/icona.png" width="96" alt="Testo Mutante"></p>

# Testo Mutante

**Messaggi e file cifrati da mandare ovunque**: email, WhatsApp, Telegram, qualsiasi chat o chiavetta.
Il canale non conta: chi intercetta vede solo caratteri senza senso. Può aprirli solo il contatto
con cui ti sei abbinato, e solo per **7 giorni**: poi la chiave di quel giorno viene distrutta.

```
TM1:AQALSmp26E7bXXLYODmO2qyIT3iOKbSzaZgapTBy2g1x73K3v94kImyu6z2QzQKWzsxiGBVb...:
TM_718b071d_parte01di03.tmut   TM_718b071d_parte02di03.tmut   TM_718b071d_parte03di03.tmut
```

## Tre forme, un solo formato

| | Cosa | Dove |
|---|---|---|
| 🖥 **App per Windows** | portatile (un solo EXE) o installata | [Releases](../../releases) · sorgente in `src/` |
| 🌐 **Pagina web** | un solo file HTML, online o aperto dal disco, anche sul telefono | `web/testo_mutante.html` |
| 🧩 **Plugin WordPress** | pubblica la pagina web su un sito, con lo shortcode `[testo_mutante]` | `wordpress/testo-mutante/` |

Si parlano tra loro: un messaggio o un file cifrato da una si apre con le altre.

## Come si presenta

<p align="center">
  <img src="docs/img/web_messaggio.png" width="640" alt="Un messaggio decifrato">
  &nbsp;
  <img src="docs/img/web_telefono.png" width="210" alt="Sul telefono">
</p>
<p align="center">
  <img src="docs/img/web_file.png" width="640" alt="Un file diviso in tre parti e ricomposto">
</p>
<p align="center"><sub>Pagina web: messaggio decifrato · sul telefono · scheda File con un pacchetto diviso in tre parti per la mail</sub></p>
<p align="center">
  <img src="docs/img/app_messaggio.png" width="420" alt="App per Windows: messaggio decifrato">
  &nbsp;
  <img src="docs/img/app_file.png" width="420" alt="App per Windows: più file in un pacchetto">
</p>
<p align="center"><sub>App per Windows: messaggio decifrato · più file insieme in un pacchetto</sub></p>

## In breve

- **Abbinamento** una volta sola per contatto, con un codice di 36 caratteri scambiato di persona
  o in videochiamata, poi distrutto.
- **Messaggi**: scrivi, cifra, copia e incolla dove vuoi. Oppure in un file `.tmut` da allegare.
- **File**: qualsiasi file, **anche più di uno insieme** in un pacchetto, diventa `.tmut`,
  **diviso in parti** se serve (18 MB per la mail); i nomi originali viaggiano cifrati.
  Fino a 4 GB con l'app, 500 MB con la pagina web.
- **Chiave a cricchetto giornaliera**: dopo 7 giorni un messaggio non si apre più, da nessuno.
- **Avviso di riuso** se ti rimandano qualcosa che avevi già aperto.
- **Backup** dei contatti in un file `.tmkey` protetto da password: passa da PC a telefono e viceversa.
- La pagina web **non può collegarsi a nessun server** (Content-Security-Policy): sul server non resta nulla.

📖 **[Guida completa](GUIDA.md)** — abbinamento passo per passo, dove stanno i dati, backup, limiti.
🔧 **[Formato tecnico](FORMATO.md)** — per chi vuole verificare la crittografia.

## Installare

**Windows**: dalle [Releases](../../releases) scarica

- `TestoMutante_Setup_x.y.z.exe` — installer (non chiede l'amministratore; associa i file `.tmut`
  al doppio clic; i dati vanno in `%APPDATA%\TestoMutante`), oppure
- `TestoMutante.exe` — versione portatile: mettila dove vuoi, anche su una chiavetta;
  i dati stanno nella cartella `dati` accanto.

Controlla l'hash SHA-256 pubblicato accanto a ogni file:

```
certutil -hashfile TestoMutante.exe SHA256
```

Gli EXE non sono firmati: SmartScreen o l'antivirus possono segnalarli. È normale per i programmi
gratuiti senza certificato; il sorgente è qui per chi vuole verificare o compilarlo da sé.

**Pagina web**: apri `web/testo_mutante.html` nel browser, oppure caricala sul tuo sito (meglio in HTTPS).
L'hash è in `web/testo_mutante.html.sha256.txt`.

**WordPress**: comprimi la cartella `wordpress/testo-mutante` in uno zip (o scaricalo dalle Releases)
e caricalo da *Plugin → Aggiungi nuovo → Carica plugin*.

## Compilare da sorgente

Serve Python 3.10 o più recente.

```
pip install -r requirements.txt
python src/testo_mutante.py
```

- `windows\crea_exe.bat` → `dist\TestoMutante.exe` (portatile) con il suo hash.
- `windows\crea_installer.bat` → anche `dist\TestoMutante_Setup_x.y.z.exe`
  (serve [Inno Setup 6](https://jrsoftware.org/isdl.php): `winget install JRSoftware.InnoSetup`).
- `python tests/prova_motore.py` → prove automatiche del motore crittografico.
- `python tools\schermate_app.py` → rifà le schermate dell'app in `docs\img` con dati finti
  (serve `pip install pillow`).

## Struttura

```
src/          app per Windows (Python + CustomTkinter): interfaccia, motore, guida
web/          la pagina web, un solo file HTML autosufficiente
wordpress/    il plugin WordPress
windows/      icona, script per EXE e installer (Inno Setup)
tests/        prove del motore
tools/        script di servizio (schermate dell'app)
```

## Nota

Io do il programma, non un servizio: nessuna assistenza, nessuna garanzia ([licenza MIT](LICENSE)).

Ideazione: **Gaetano Bonanno** · Sviluppo con **Claude (Anthropic)**
