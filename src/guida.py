"""Guida di Testo Mutante: lo stesso testo e' mostrato dall'app, dalla pagina web e in GUIDA.md.
Righe che iniziano con '## ' = titoli; righe che iniziano con '• ' o con un numero = elenchi."""

GUIDA = """## Cos'è Testo Mutante
Testo Mutante cifra messaggi e file da mandare dove vuoi: email, WhatsApp, Telegram, una chiavetta. Il canale non conta: chi intercetta vede solo caratteri senza senso. Può aprirli solo il contatto con cui ti sei abbinato, e solo per 7 giorni.
Esiste in tre forme che si parlano tra loro:
• l'app per Windows, portatile o installata;
• la pagina web, online o scaricata, anche sul telefono;
• il plugin per WordPress, che pubblica la pagina web su un sito.

## L'abbinamento, passo per passo
Prima di scambiarvi qualsiasi cosa, tu e il tuo contatto dovete abbinarvi. Si fa una volta sola.
1. Uno dei due preme «＋ Abbina», scrive un nome per l'altro e ottiene un codice di 36 caratteri, tipo KPAS-GY7T-DOJR-…
2. Glielo comunica DI PERSONA, a voce, oppure leggendolo in VIDEOCHIAMATA. Non per mail o chat: il codice è la chiave di tutto, e chi lo intercetta potrebbe leggere i vostri messaggi.
3. L'altro preme «⤓ Importa codice», scrive un nome per te e digita il codice. Trattini, spazi, maiuscole e minuscole non contano. Le ultime 4 lettere sono un controllo: se sbaglia anche una sola lettera, l'app se ne accorge.
4. Chi ha creato il codice preme «Salva contatto».
5. Provate subito: uno cifra un «ciao», l'altro lo decifra. Se funziona, siete abbinati.
6. Distruggete il codice: foglietti, foto, note, file di testo. L'app non lo conserva.
Cosa succede dietro: il codice è un segreto casuale di 160 bit. Da quel segreto entrambi calcolate la stessa catena di chiavi, una per ogni giorno. L'app tiene solo le chiavi che servono (gli ultimi 7 giorni) e ogni giorno distrugge la più vecchia. Il codice invece permette di ricalcolarle tutte, passate e future: per questo va distrutto.
Il nome del contatto è solo tuo e non viaggia nei messaggi: tu puoi chiamarlo «Mario», lui può chiamarti «Gae».
Stesso contatto su più dispositivi (per esempio PC e telefono): importa il codice su tutti prima di distruggerlo, oppure usa l'esportazione (vedi più avanti).

## Messaggi
Scrivi nel riquadro INGRESSO, scegli con chi parli e premi «Cifra» (o Ctrl+Invio). Nell'USCITA compare un blocco che inizia con TM1: e finisce con i due punti: copialo e incollalo dove vuoi. Contiene solo lettere, cifre, + e -, così le chat non lo rovinano; può anche arrivare spezzato su più righe.
Chi riceve lo incolla nell'INGRESSO: l'app lo riconosce da sola e il pulsante diventa «Decifra». Sotto compare chi l'ha scritto, quando, e fino a quando si potrà aprire.
In alternativa, «Cifra in un file .tmut» mette il messaggio dentro un file da allegare: chi lo apre lo vede subito a schermo.

## File
Nella scheda File scegli uno o più file qualsiasi (foto, PDF, video, documenti), la dimensione delle parti e premi «Cifra file». Ottieni uno o più file .tmut, tipo TM_718b071d_parte01di03.tmut. I nomi originali viaggiano cifrati.
Più file insieme: nella finestra di scelta selezionali tenendo premuto Ctrl; per prenderli da cartelle diverse usa «＋ Aggiungi» (e «✖» per ricominciare). Diventano un unico pacchetto.
• 18 MB: va bene anche per la mail (gli allegati di solito si fermano a 20-25 MB).
• WhatsApp accetta documenti fino a 2 GB: lì puoi anche non dividere.
• Limiti: 4 GB in tutto con l'app, 500 MB con la pagina web; fino a 1000 file per pacchetto.
Chi riceve sceglie TUTTE le parti insieme (nella pagina web può anche trascinarle) e riottiene il file originale, col suo nome. Se ne manca una, l'app dice quale. Un pacchetto, con l'app, viene estratto in una cartella nuova («Da Mario 26-11-2026 15.02») dentro quella che scegli, così non si mescola con altri file; nella pagina web ogni file ha il suo pulsante Salva, più «Salva tutti». Con l'app installata basta un doppio clic su una sola parte: le altre le trova da sola nella stessa cartella.
Il file decifrato che salvi è in chiaro: cancellalo quando non ti serve più.

## Dove stanno i tuoi dati
Testo Mutante conserva un solo archivio. Dentro ci sono i tuoi contatti con la loro chiave del giorno e l'elenco dei messaggi già aperti (serve ad avvisarti dei riusi e si svuota da solo dopo 7 giorni). Non ci sono messaggi, file o codici di abbinamento.
L'archivio è cifrato con il tuo PIN (AES-256-GCM). Il PIN non viene salvato da nessuna parte: se lo dimentichi non si recupera nulla e dovete rifare gli abbinamenti.
• App portatile: file testo_mutante.dat nella cartella «dati» accanto a TestoMutante.exe. Copiando la cartella dell'app, per esempio su una chiavetta, ti porti dietro tutto.
• App installata: file testo_mutante.dat in %APPDATA%\\TestoMutante (incolla questo percorso nella barra di Esplora file). Quando disinstalli, ti viene chiesto se cancellarlo.
• Pagina web: nella memoria del browser (localStorage) legata al sito da cui l'hai aperta, o al file se l'hai aperta dal disco. Se cancelli i dati del browser per quel sito, contatti e chiavi spariscono.
Il percorso esatto lo vedi sempre in «⇅ Backup».

## Esportare e importare i contatti
Serve per passare a un nuovo PC, per avere gli stessi contatti su PC e telefono, o come copia di sicurezza. App e pagina web usano lo stesso formato.
1. «⇅ Backup» → scegli una password (almeno 10 caratteri) → «Esporta». Ottieni un file .tmkey.
2. Sull'altro dispositivo: «⇅ Backup» → «Importa», scegli il file e scrivi la password.
3. Cancella il file .tmkey.
Se un contatto c'è già, non viene duplicato; se c'è un omonimo diverso, quello importato prende il nome «Mario (2)».
Attenzione: il file .tmkey contiene le chiavi dei tuoi contatti. Chi lo ha e conosce la password può leggere i messaggi degli ultimi giorni e tutti quelli FUTURI, finché non rifate l'abbinamento. Usa una password lunga, non mandarlo per mail o chat e cancellalo appena hai importato.

## Perché dopo 7 giorni non si apre più
Ogni giorno la chiave avanza con una funzione a senso unico e quella vecchia viene distrutta: da oggi non si torna a ieri. I messaggi più vecchi di 7 giorni rimasti nelle chat diventano illeggibili per tutti, anche per voi due e anche per chi un giorno dovesse rubare il PC.
Il giorno cambia all'1:00 di notte in inverno e alle 2:00 in estate: l'app usa l'ora universale (UTC), uguale in tutto il mondo.
Se la data del dispositivo è molto sbagliata, l'app se ne accorge e avvisa.

## Avvisi che puoi vedere
• «L'hai GIÀ aperto prima»: ti hanno rimandato un messaggio che avevi già letto. Può essere innocuo, oppure qualcuno che lo riusa fuori contesto.
• «Nessuno dei tuoi contatti riesce ad aprirlo»: non è per te, oppure è stato modificato anche di un solo carattere.
• «La chiave di quel giorno è stata distrutta»: è più vecchio di 7 giorni.
• «Mancano le parti»: non hai scelto tutte le parti del file.

## Sicurezza: cosa protegge e cosa no
Protegge il contenuto e il nome dei file da chiunque li intercetti; protegge i messaggi vecchi anche se un giorno ti rubano il PC o il PIN; rifiuta qualsiasi modifica, anche di un solo byte.
Non protegge:
• da chi usa il tuo dispositivo mentre l'app è sbloccata: usa «🔒 Blocca» (si blocca da sola dopo 10 minuti);
• quello che copi o salvi in chiaro: gli appunti si svuotano dopo 30 secondi, ma la cronologia appunti di Windows (Win+V) e le tastiere del telefono possono tenerne una copia;
• i metadati: la chat vede chi manda qualcosa a chi, quando e quanto pesa;
• da un dispositivo già infetto da programmi spia.
Tecnica: AES-256-GCM; chiave giornaliera derivata con HMAC-SHA256; PIN protetto con scrypt (app) o PBKDF2-SHA256 (pagina web e file .tmkey). I dettagli sono in FORMATO.md.

## Crediti
Ideazione: Gaetano Bonanno · Sviluppo con Claude (Anthropic) · Licenza MIT.
Programma gratuito, senza assistenza e senza garanzia.
"""
