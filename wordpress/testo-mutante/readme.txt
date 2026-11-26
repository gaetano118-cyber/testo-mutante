=== Testo Mutante ===
Contributors: gaetanobonanno
Tags: cifratura, crittografia, privacy, messaggi, aes
Requires at least: 5.8
Requires PHP: 7.4
Stable tag: 1.4.1
License: MIT

Messaggi e file cifrati da mandare ovunque: email, WhatsApp, qualsiasi chat.

== Description ==

Pubblica la pagina Testo Mutante a un indirizzo dedicato (predefinito: /testo-mutante/),
servita senza tema né altri plugin e con una Content-Security-Policy che le impedisce di
collegarsi a qualsiasi server. Tutto avviene nel browser di chi la usa: sul sito non resta nulla.

Compatibile al 100% con l'app per PC Testo Mutante (formato TM1).

* AES-256-GCM, chiave a cricchetto giornaliera: dopo 7 giorni un messaggio non si apre più, da nessuno.
* Abbinamento con ogni contatto tramite un codice scambiato di persona o in videochiamata.
* Qualsiasi file, anche più insieme in un pacchetto, diventa .tmut, diviso in parti se serve (es. 18 MB per la mail).
* Avviso se ti rimandano un messaggio già letto.

Shortcode: [testo_mutante] (opzioni: testo, descrizione="no", scarica="no", hash="si").

Ideazione: Gaetano Bonanno · Sviluppo con Claude (Anthropic).
Nessuna assistenza, nessuna garanzia.

== Installation ==

1. Carica la cartella testo-mutante in /wp-content/plugins/ (o lo zip da Plugin > Aggiungi nuovo > Carica).
2. Attiva il plugin.
3. Impostazioni > Testo Mutante: indirizzo, hash, istruzioni.
4. Metti [testo_mutante] in una pagina.
