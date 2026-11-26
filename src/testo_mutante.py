"""
Testo Mutante - testo e file cifrati da mandare ovunque (email, WhatsApp, qualsiasi chat)
Ideazione: Gaetano Bonanno - Sviluppo con Claude (Anthropic) - Licenza MIT
"""

import datetime as dt
import os
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk

import tm_motore as M
from guida import GUIDA

NOME_APP = "Testo Mutante"
INATTIVITA_SEC = 600      # blocco automatico dopo 10 minuti
APPUNTI_SEC = 30          # svuotamento appunti
MONO = ("Consolas", 13)
ROSSO, ARANCIO, VERDE, GRIGIO = "#ff6b6b", "#f0a030", "#4cd17a", "gray60"
TAB_MSG, TAB_FILE = "✉  Messaggio", "📎  File"


def cartella_app():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def risorsa(nome):
    """File incluso nell'EXE (PyInstaller) oppure preso dal repository."""
    for base in (getattr(sys, "_MEIPASS", ""), cartella_app(),
                 os.path.join(cartella_app(), "..", "windows")):
        p = os.path.join(base, nome)
        if base and os.path.isfile(p):
            return p
    return None


def installata():
    """L'installer mette 'installato.ini' accanto all'EXE: allora i dati vanno in %APPDATA%."""
    return os.path.isfile(os.path.join(cartella_app(), "installato.ini"))


def cartella_appdata():
    d = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "TestoMutante")
    os.makedirs(d, exist_ok=True)
    return d


def cartella_dati():
    """Portatile: cartella 'dati' accanto all'app. Installata (o non scrivibile): %APPDATA%\\TestoMutante.
    La variabile d'ambiente TM_DATI la sostituisce (serve allo script delle schermate)."""
    if os.environ.get("TM_DATI"):
        os.makedirs(os.environ["TM_DATI"], exist_ok=True)
        return os.environ["TM_DATI"]
    if installata():
        return cartella_appdata()
    d = os.path.join(cartella_app(), "dati")
    try:
        os.makedirs(d, exist_ok=True)
        prova = os.path.join(d, ".scrivibile")
        with open(prova, "w") as f:
            f.write("ok")
        os.remove(prova)
        return d
    except OSError:
        return cartella_appdata()


ICONA = risorsa("icona.ico")


def metti_icona(finestra):
    if ICONA and sys.platform == "win32":
        try:
            finestra.iconbitmap(ICONA)
        except tk.TclError:
            pass


def vis(p):
    """Percorso da mostrare: barre tutte uguali (Windows: \\)."""
    return os.path.normpath(p)


def quando(ts):
    return dt.datetime.fromtimestamp(ts).strftime("%d/%m/%Y alle %H:%M")


# ====================================================================== finestrelle

class Finestrella(ctk.CTkToplevel):
    def __init__(self, app, titolo, larg, alt):
        super().__init__(app)
        self.app = app
        self.title(titolo)
        self.geometry(f"{larg}x{alt}")
        self.resizable(False, False)
        self.transient(app)
        self.after(150, self._modale)
        self.after(250, lambda: metti_icona(self))

    def _modale(self):
        try:
            self.grab_set()
            self.focus_force()
        except tk.TclError:
            pass

    def etichetta(self, testo, **kw):
        lbl = ctk.CTkLabel(self, text=testo, justify="left", wraplength=560, **kw)
        lbl.pack(anchor="w", padx=20, pady=(12, 4))
        return lbl


class FinestraCrea(Finestrella):
    def __init__(self, app):
        super().__init__(app, "Crea abbinamento", 620, 470)
        self.seed, codice = M.nuovo_abbinamento()

        self.etichetta("1. Nome del contatto (resta solo sul tuo PC, lui può chiamarti come vuole):")
        self.e_nome = ctk.CTkEntry(self, width=300)
        self.e_nome.pack(anchor="w", padx=20)

        self.etichetta("2. Codice di abbinamento da dare al contatto:")
        self.e_cod = ctk.CTkEntry(self, width=580, font=("Consolas", 17), justify="center")
        self.e_cod.insert(0, codice)
        self.e_cod.configure(state="readonly")
        self.e_cod.pack(anchor="w", padx=20)
        ctk.CTkButton(self, text="Copia codice", width=140,
                      command=lambda: self.app.copia(codice, "Codice")).pack(anchor="w", padx=20, pady=6)

        self.etichetta(
            "⚠ Daglielo DI PERSONA o leggilo in VIDEOCHIAMATA. Non mandarlo sulla chat o sulla mail "
            "dove poi viaggeranno i messaggi.\n"
            "Chi possiede questo codice può calcolare TUTTE le chiavi, passate e future: dopo "
            "l'abbinamento distruggete foglietti, foto e copie. L'app non lo conserva.\n"
            "Se vuoi lo stesso contatto anche su un altro dispositivo (es. il telefono), importalo lì ADESSO.",
            text_color=ARANCIO)

        self.etichetta("3. Quando lui lo ha importato, premi Salva.")
        ctk.CTkButton(self, text="Salva contatto", width=180, command=self.salva).pack(anchor="w", padx=20, pady=8)
        self.e_nome.bind("<Return>", lambda e: self.salva())
        self.after(200, self.e_nome.focus_set)

    def salva(self):
        nome = self.e_nome.get().strip()
        try:
            self.app.archivio.aggiungi_contatto(nome, self.seed)
        except M.ErroreTM as e:
            messagebox.showerror(NOME_APP, str(e), parent=self)
            return
        self.seed = None
        self.app.aggiorna_contatti(nome)
        self.app.stato(f"✔ Contatto '{nome}' abbinato.", VERDE)
        self.destroy()


class FinestraImporta(Finestrella):
    def __init__(self, app):
        super().__init__(app, "Importa abbinamento", 620, 330)
        self.etichetta("1. Nome del contatto (resta solo sul tuo PC):")
        self.e_nome = ctk.CTkEntry(self, width=300)
        self.e_nome.pack(anchor="w", padx=20)
        self.etichetta("2. Codice che ti ha dato (trattini e spazi non contano, maiuscole o minuscole uguale):")
        self.e_cod = ctk.CTkEntry(self, width=580, font=("Consolas", 17), justify="center")
        self.e_cod.pack(anchor="w", padx=20)
        self.etichetta("Dopo l'importazione distruggete il codice: l'app non lo conserva.", text_color=ARANCIO)
        ctk.CTkButton(self, text="Importa", width=180, command=self.importa).pack(anchor="w", padx=20, pady=10)
        self.e_cod.bind("<Return>", lambda e: self.importa())
        self.after(200, self.e_nome.focus_set)

    def importa(self):
        nome = self.e_nome.get().strip()
        try:
            seed = M.leggi_codice(self.e_cod.get())
            self.app.archivio.aggiungi_contatto(nome, seed)
        except M.ErroreTM as e:
            messagebox.showerror(NOME_APP, str(e), parent=self)
            return
        self.app.aggiorna_contatti(nome)
        self.app.stato(f"✔ Contatto '{nome}' importato.", VERDE)
        self.destroy()


class FinestraPin(Finestrella):
    def __init__(self, app):
        super().__init__(app, "Cambia PIN", 420, 300)
        self.etichetta("PIN attuale:")
        self.e_old = ctk.CTkEntry(self, show="•", width=300)
        self.e_old.pack(anchor="w", padx=20)
        self.etichetta("Nuovo PIN (almeno 6 caratteri), due volte:")
        self.e_new = ctk.CTkEntry(self, show="•", width=300)
        self.e_new.pack(anchor="w", padx=20)
        self.e_new2 = ctk.CTkEntry(self, show="•", width=300)
        self.e_new2.pack(anchor="w", padx=20, pady=6)
        ctk.CTkButton(self, text="Cambia", width=180, command=self.cambia).pack(anchor="w", padx=20, pady=10)
        self.after(200, self.e_old.focus_set)

    def cambia(self):
        if not self.app.archivio.verifica_pin(self.e_old.get()):
            messagebox.showerror(NOME_APP, "PIN attuale errato.", parent=self)
            return
        n = self.e_new.get()
        if len(n) < 6:
            messagebox.showerror(NOME_APP, "Il nuovo PIN deve avere almeno 6 caratteri.", parent=self)
            return
        if n != self.e_new2.get():
            messagebox.showerror(NOME_APP, "I due PIN non coincidono.", parent=self)
            return
        self.app.archivio.cambia_pin(n)
        self.app.stato("✔ PIN cambiato.", VERDE)
        self.destroy()


class FinestraGuida(ctk.CTkToplevel):
    def __init__(self, app):
        super().__init__(app)
        self.title(f"Guida di {NOME_APP} v{M.VERSIONE}")
        self.geometry("780x720")
        self.transient(app)
        self.after(250, lambda: metti_icona(self))
        t = ctk.CTkTextbox(self, wrap="word", font=("Segoe UI", 14))
        t.pack(fill="both", expand=True, padx=12, pady=(12, 6))
        t.tag_config("titolo", foreground=VERDE, spacing1=14, spacing3=4)
        t.tag_config("elenco", lmargin1=14, lmargin2=34)
        for riga in GUIDA.strip().splitlines():
            if riga.startswith("## "):
                t.insert("end", riga[3:].upper() + "\n", "titolo")
            elif riga.startswith("• ") or riga[:2].rstrip(".").isdigit():
                t.insert("end", riga + "\n", "elenco")
            else:
                t.insert("end", riga + "\n")
        t.insert("end", f"\nI tuoi dati, su questo PC: {vis(app.archivio.percorso)}\n", "titolo")
        t.configure(state="disabled")
        ctk.CTkButton(self, text="Chiudi", width=120, command=self.destroy).pack(pady=(0, 12))


class FinestraBackup(Finestrella):
    def __init__(self, app):
        super().__init__(app, "Backup: dati, esportazione e importazione", 640, 640)
        modo = "installata" if installata() else "portatile"
        self.etichetta(f"DOVE STANNO I TUOI DATI (app {modo})", font=ctk.CTkFont(weight="bold"))
        self.e_percorso = e = ctk.CTkEntry(self, width=600)
        e.insert(0, vis(app.archivio.percorso))
        e.configure(state="readonly")
        e.pack(anchor="w", padx=20)
        r = ctk.CTkFrame(self, fg_color="transparent")
        r.pack(anchor="w", padx=20, pady=4)
        if sys.platform == "win32":
            ctk.CTkButton(r, text="📂 Apri la cartella", width=150,
                          command=lambda: os.startfile(os.path.dirname(app.archivio.percorso))).pack(side="left")
        self.etichetta("Un solo file, cifrato col tuo PIN: contatti, chiavi del giorno ed elenco dei messaggi "
                       "già aperti. Niente messaggi, niente file, niente codici.", text_color=GRIGIO)

        self.etichetta("ESPORTA I CONTATTI (file .tmkey)", font=ctk.CTkFont(weight="bold"))
        self.etichetta("Per un nuovo PC, per il telefono (pagina web) o come copia di sicurezza. "
                       "Scegli una password di almeno 10 caratteri, due volte:")
        self.e_pw1 = ctk.CTkEntry(self, show="•", width=300)
        self.e_pw1.pack(anchor="w", padx=20)
        self.e_pw2 = ctk.CTkEntry(self, show="•", width=300)
        self.e_pw2.pack(anchor="w", padx=20, pady=4)
        ctk.CTkButton(self, text="⤒ Esporta…", width=160, command=self.esporta).pack(anchor="w", padx=20, pady=4)
        self.etichetta("⚠ Chi ha il file .tmkey e la password legge i messaggi degli ultimi giorni e tutti quelli "
                       "FUTURI. Non mandarlo per mail o chat e cancellalo appena hai importato.", text_color=ARANCIO)

        self.etichetta("IMPORTA I CONTATTI", font=ctk.CTkFont(weight="bold"))
        r2 = ctk.CTkFrame(self, fg_color="transparent")
        r2.pack(anchor="w", padx=20, pady=(0, 12))
        self.e_pwi = ctk.CTkEntry(r2, show="•", width=300, placeholder_text="password del file .tmkey")
        self.e_pwi.pack(side="left")
        ctk.CTkButton(r2, text="⤓ Importa…", width=140, command=self.importa).pack(side="left", padx=10)

    def esporta(self):
        pw = self.e_pw1.get()
        if pw != self.e_pw2.get():
            messagebox.showerror(NOME_APP, "Le due password non coincidono.", parent=self)
            return
        try:
            blob, n = self.app.archivio.esporta_contatti(pw)
        except M.ErroreTM as e:
            messagebox.showerror(NOME_APP, str(e), parent=self)
            return
        p = filedialog.asksaveasfilename(parent=self, title="Salva l'esportazione",
                                         defaultextension=M.ESTENSIONE_CHIAVI,
                                         initialfile="contatti_testo_mutante" + M.ESTENSIONE_CHIAVI,
                                         filetypes=[("Contatti Testo Mutante", "*" + M.ESTENSIONE_CHIAVI)])
        if not p:
            return
        try:
            with open(p, "wb") as f:
                f.write(blob)
        except OSError as e:
            messagebox.showerror(NOME_APP, f"Non riesco a salvare: {e}", parent=self)
            return
        self.e_pw1.delete(0, "end")
        self.e_pw2.delete(0, "end")
        self.app.stato(f"✔ Esportati {n} contatti in {vis(p)}. Ricorda di cancellarlo dopo l'importazione.", VERDE)
        self.destroy()

    def importa(self):
        pw = self.e_pwi.get()
        if not pw:
            messagebox.showerror(NOME_APP, "Scrivi prima la password del file .tmkey.", parent=self)
            return
        p = filedialog.askopenfilename(parent=self, title="Scegli il file .tmkey",
                                       filetypes=[("Contatti Testo Mutante", "*" + M.ESTENSIONE_CHIAVI),
                                                  ("Tutti i file", "*.*")])
        if not p:
            return
        try:
            with open(p, "rb") as f:
                aggiunti, gia, quando_exp = self.app.archivio.importa_contatti(f.read(), pw)
        except (M.ErroreTM, OSError, ValueError) as e:
            messagebox.showerror(NOME_APP, str(e), parent=self)
            return
        self.app.aggiorna_contatti(aggiunti[0] if aggiunti else None)
        testo = f"Esportazione del {quando_exp}.\n\n"
        testo += ("Aggiunti: " + ", ".join(aggiunti)) if aggiunti else "Nessun contatto nuovo."
        if gia:
            testo += "\nGià presenti: " + ", ".join(gia)
        testo += "\n\nOra puoi cancellare il file .tmkey."
        messagebox.showinfo(NOME_APP, testo, parent=self)
        self.app.stato(f"✔ Importazione completata: {len(aggiunti)} contatti aggiunti.", VERDE)
        self.destroy()


# ============================================================================= app

class App(ctk.CTk):
    def __init__(self, da_aprire=None):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("green")
        self.title(f"{NOME_APP} v{M.VERSIONE}")
        self.geometry("960x800")
        self.minsize(920, 680)
        metti_icona(self)

        self.archivio = M.Archivio(cartella_dati())
        self.frame = None
        self._copiato = None
        self._id_copia = 0
        self._ultima_attivita = time.time()
        self._occupato = False
        self._da_aprire = list(da_aprire or [])
        self._file_scelti = []
        self._da_ricomporre = []

        self.protocol("WM_DELETE_WINDOW", self.esci)
        for ev in ("<KeyPress>", "<Button>", "<Motion>"):
            self.bind_all(ev, self._attivita, add="+")
        self.after(15000, self._controlla_inattivita)
        self.mostra_pin()

    # ------------------------------------------------------------ schermata PIN
    def _nuovo_frame(self, **pack):
        if self.frame is not None:
            self.frame.destroy()
        self.frame = ctk.CTkFrame(self, fg_color="transparent")
        self.frame.pack(**pack)
        return self.frame

    def mostra_pin(self):
        f = self._nuovo_frame(expand=True)
        nuovo = not self.archivio.esiste()
        ctk.CTkLabel(f, text="🔐 Testo Mutante", font=ctk.CTkFont(size=30, weight="bold")).pack(pady=(0, 6))
        ctk.CTkLabel(f, text="Crea il tuo PIN (almeno 6 caratteri)" if nuovo else "Inserisci il PIN",
                     text_color=GRIGIO).pack(pady=(0, 14))
        self.e_pin = ctk.CTkEntry(f, show="•", width=300, placeholder_text="PIN")
        self.e_pin.pack(pady=4)
        self.e_pin2 = None
        if nuovo:
            self.e_pin2 = ctk.CTkEntry(f, show="•", width=300, placeholder_text="Ripeti il PIN")
            self.e_pin2.pack(pady=4)
            self.e_pin2.bind("<Return>", lambda e: self._sblocca())
        ctk.CTkButton(f, text="Crea" if nuovo else "Sblocca", width=300, command=self._sblocca).pack(pady=10)
        self.l_pin = ctk.CTkLabel(f, text="", text_color=ROSSO)
        self.l_pin.pack()
        if self._da_aprire:
            n = len(self._da_aprire)
            ctk.CTkLabel(f, text=f"Dopo lo sblocco apro {n} file .tmut.", text_color=VERDE).pack()
        if nuovo:
            ctk.CTkLabel(f, text="Il PIN non si salva da nessuna parte e non si recupera.\n"
                                 "Se lo dimentichi, rifai gli abbinamenti con i tuoi contatti.",
                         text_color=GRIGIO, justify="center").pack(pady=(10, 0))
        ctk.CTkLabel(f, text="Ideazione: Gaetano Bonanno · Sviluppo con Claude (Anthropic)",
                     text_color="gray40").pack(pady=(30, 0))
        self.e_pin.bind("<Return>", lambda e: self._sblocca())
        self.after(150, self.e_pin.focus_set)

    def _sblocca(self):
        pin = self.e_pin.get()
        nuovo = self.e_pin2 is not None
        if nuovo:
            if len(pin) < 6:
                self.l_pin.configure(text="Il PIN deve avere almeno 6 caratteri.", text_color=ROSSO)
                return
            if pin != self.e_pin2.get():
                self.l_pin.configure(text="I due PIN non coincidono.", text_color=ROSSO)
                return
        self.l_pin.configure(text="Un momento…", text_color=GRIGIO)
        self.update_idletasks()
        try:
            if nuovo:
                self.archivio.crea(pin)
            else:
                self.archivio.apri(pin)
        except M.PinErrato:
            self.e_pin.delete(0, "end")
            self.l_pin.configure(text="PIN errato.", text_color=ROSSO)
            return
        except (M.ErroreTM, OSError, ValueError) as e:
            self.l_pin.configure(text=f"Errore: {e}", text_color=ROSSO)
            return
        self._ultima_attivita = time.time()
        self.mostra_principale()
        if self._da_aprire:
            percorsi, self._da_aprire = self._da_aprire, []
            self.after(300, lambda: self.apri_tmut(percorsi))

    # ------------------------------------------------------- schermata principale
    def mostra_principale(self):
        f = self._nuovo_frame(fill="both", expand=True, padx=14, pady=10)
        f.grid_columnconfigure(0, weight=1)
        f.grid_rowconfigure(1, weight=1)

        # barra contatti
        b = ctk.CTkFrame(f)
        b.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        ctk.CTkLabel(b, text="Con chi parlo:").pack(side="left", padx=(10, 6), pady=8)
        self.om = ctk.CTkOptionMenu(b, values=["—"], width=170, command=lambda _: self._aggiorna_bottoni())
        self.om.pack(side="left")
        ctk.CTkButton(b, text="＋ Abbina", width=90,
                      command=lambda: FinestraCrea(self)).pack(side="left", padx=(10, 4))
        ctk.CTkButton(b, text="⤓ Importa codice", width=130,
                      command=lambda: FinestraImporta(self)).pack(side="left", padx=4)
        ctk.CTkButton(b, text="🗑", width=40, fg_color="#7a2e2e", hover_color="#9a3a3a",
                      command=self.elimina_contatto).pack(side="left", padx=4)
        ctk.CTkButton(b, text="🔒 Blocca", width=85, command=self.blocca).pack(side="right", padx=(4, 10))
        ctk.CTkButton(b, text="PIN", width=50, command=lambda: FinestraPin(self)).pack(side="right", padx=4)
        ctk.CTkButton(b, text="⇅ Backup", width=85, fg_color="gray30", hover_color="gray40",
                      command=lambda: FinestraBackup(self)).pack(side="right", padx=4)
        ctk.CTkButton(b, text="📖 Guida", width=80, fg_color="gray30", hover_color="gray40",
                      command=lambda: FinestraGuida(self)).pack(side="right", padx=4)

        self.tabs = ctk.CTkTabview(f)
        self.tabs.grid(row=1, column=0, sticky="nsew")
        self._crea_scheda_messaggio(self.tabs.add(TAB_MSG))
        self._crea_scheda_file(self.tabs.add(TAB_FILE))
        self.tabs.set(TAB_MSG)
        try:  # linguette più grandi e leggibili
            for bottone in self.tabs._segmented_button._buttons_dict.values():
                bottone.configure(font=ctk.CTkFont(size=15, weight="bold"), height=34, width=150)
        except (AttributeError, ValueError, tk.TclError):
            pass

        self.l_stato = ctk.CTkLabel(f, text="", anchor="w", justify="left", wraplength=840)
        self.l_stato.grid(row=2, column=0, sticky="ew", pady=(6, 0))

        self.aggiorna_contatti()
        self.stato("Scrivi o incolla nel riquadro INGRESSO, oppure vai su «File». Ctrl+Invio per eseguire.")
        self.after(150, self.t_in.focus_set)

    def _crea_scheda_messaggio(self, t):
        t.grid_columnconfigure(0, weight=1)
        t.grid_rowconfigure(1, weight=1)
        t.grid_rowconfigure(4, weight=1)
        grassetto = ctk.CTkFont(size=14, weight="bold")

        r = ctk.CTkFrame(t, fg_color="transparent")
        r.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(r, text="INGRESSO", font=grassetto).pack(side="left")
        self.l_modo = ctk.CTkLabel(r, text="", text_color=GRIGIO)
        self.l_modo.pack(side="left", padx=12)
        self.t_in = ctk.CTkTextbox(t, font=MONO, wrap="word")
        self.t_in.grid(row=1, column=0, sticky="nsew", pady=(4, 6))
        self.t_in.bind("<KeyRelease>", lambda e: self._aggiorna_bottoni())
        self.t_in.bind("<Control-Return>", self._ctrl_invio)

        a = ctk.CTkFrame(t, fg_color="transparent")
        a.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        ctk.CTkButton(a, text="📋 Incolla", width=100, command=self.incolla).pack(side="left")
        ctk.CTkButton(a, text="📂 Apri .txt", width=100, command=self.apri_txt).pack(side="left", padx=6)
        ctk.CTkButton(a, text="✖ Pulisci", width=90, fg_color="gray30", hover_color="gray40",
                      command=self.pulisci).pack(side="left")
        self.b_esegui = ctk.CTkButton(a, text="Cifra / Decifra", width=220, height=38,
                                      font=ctk.CTkFont(size=15, weight="bold"), command=self.esegui)
        self.b_esegui.pack(side="right")
        self.b_infile = ctk.CTkButton(a, text="📎 Cifra in un file .tmut", width=170, height=38,
                                      command=self.cifra_testo_in_file)
        self.b_infile.pack(side="right", padx=6)

        ctk.CTkLabel(t, text="USCITA", font=grassetto).grid(row=3, column=0, sticky="w")
        self.t_out = ctk.CTkTextbox(t, font=MONO, wrap="word", state="disabled")
        self.t_out.grid(row=4, column=0, sticky="nsew", pady=(4, 6))

        u = ctk.CTkFrame(t, fg_color="transparent")
        u.grid(row=5, column=0, sticky="ew")
        ctk.CTkButton(u, text="📄 Copia", width=100, command=self.copia_uscita).pack(side="left")
        ctk.CTkButton(u, text="💾 Salva .txt", width=110, command=self.salva_txt).pack(side="left", padx=6)
        ctk.CTkButton(u, text="↑ In ingresso", width=110, fg_color="gray30", hover_color="gray40",
                      command=self.sposta_su).pack(side="left")

    def _crea_scheda_file(self, t):
        t.grid_columnconfigure(0, weight=1)
        t.grid_rowconfigure(3, weight=1)
        grassetto = ctk.CTkFont(size=14, weight="bold")

        # --- cifra
        c = ctk.CTkFrame(t)
        c.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkLabel(c, text="CIFRA FILE (qualsiasi tipo, anche più di uno)", font=grassetto).grid(
            row=0, column=0, columnspan=3, sticky="w", padx=12, pady=(10, 6))
        sf = ctk.CTkFrame(c, fg_color="transparent")
        sf.grid(row=1, column=0, sticky="w", padx=12)
        ctk.CTkButton(sf, text="📁 Scegli file…", width=130, command=self.scegli_file).pack(side="left")
        ctk.CTkButton(sf, text="＋ Aggiungi", width=100, command=lambda: self.scegli_file(aggiungi=True)).pack(
            side="left", padx=6)
        ctk.CTkButton(sf, text="✖", width=36, fg_color="gray30", hover_color="gray40",
                      command=self.svuota_file).pack(side="left")
        self.l_file = ctk.CTkLabel(c, text="nessun file scelto", text_color=GRIGIO, anchor="w",
                                   justify="left", wraplength=560)
        self.l_file.grid(row=1, column=1, columnspan=2, sticky="w", padx=6)
        ctk.CTkLabel(c, text="Dividi in parti da:").grid(row=2, column=0, sticky="w", padx=12, pady=10)
        self.om_parti = ctk.CTkOptionMenu(c, values=[e for e, _ in M.DIM_PARTI], width=280)
        self.om_parti.set(M.DIM_PARTI[0][0])
        self.om_parti.grid(row=2, column=1, sticky="w", padx=6)
        self.b_cifra_file = ctk.CTkButton(c, text="🔒 Cifra file", width=200, height=36,
                                          font=ctk.CTkFont(size=14, weight="bold"), command=self.cifra_file)
        self.b_cifra_file.grid(row=2, column=2, sticky="e", padx=12)
        c.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(c, text="Più file scelti insieme diventano un unico pacchetto: chi lo apre li ritrova tutti "
                             "in una cartella. WhatsApp accetta documenti fino a 2 GB; la mail di solito sta sotto "
                             "i 20-25 MB. I nomi dei file viaggiano cifrati.",
                     text_color=GRIGIO, wraplength=780, justify="left").grid(
            row=3, column=0, columnspan=3, sticky="w", padx=12, pady=(0, 10))

        # --- apri
        d = ctk.CTkFrame(t)
        d.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkLabel(d, text="APRI FILE .tmut", font=grassetto).pack(anchor="w", padx=12, pady=(10, 6))
        r = ctk.CTkFrame(d, fg_color="transparent")
        r.pack(fill="x", padx=12, pady=(0, 10))
        self.b_apri_tmut = ctk.CTkButton(r, text="📂 Scegli i file .tmut…", width=200, height=36,
                                         font=ctk.CTkFont(size=14, weight="bold"),
                                         command=self.scegli_tmut)
        self.b_apri_tmut.pack(side="left")
        ctk.CTkLabel(r, text="Se il file è diviso, seleziona tutte le parti insieme (Ctrl+A nella cartella).",
                     text_color=GRIGIO).pack(side="left", padx=12)

        # --- avanzamento e resoconto
        self.pb = ctk.CTkProgressBar(t)
        self.pb.set(0)
        self.pb.grid(row=2, column=0, sticky="ew", pady=(0, 6))
        self.t_log = ctk.CTkTextbox(t, font=("Consolas", 12), wrap="word", state="disabled", height=120)
        self.t_log.grid(row=3, column=0, sticky="nsew")

    # ----------------------------------------------------------------- supporto
    def stato(self, testo, colore=None):
        if self.frame is not None and hasattr(self, "l_stato") and self.l_stato.winfo_exists():
            self.l_stato.configure(text=testo, text_color=colore or GRIGIO)

    def log(self, riga):
        self.t_log.configure(state="normal")
        self.t_log.insert("end", riga + "\n")
        self.t_log.see("end")
        self.t_log.configure(state="disabled")

    def _contatto(self):
        v = self.om.get()
        return v if self.archivio.aperto and v in self.archivio.dati["contatti"] else None

    def aggiorna_contatti(self, seleziona=None):
        nomi = self.archivio.nomi()
        self.om.configure(values=nomi or ["—"])
        if seleziona in nomi:
            self.om.set(seleziona)
        elif self.om.get() not in nomi:
            self.om.set(nomi[0] if nomi else "—")
        self._aggiorna_bottoni()

    def _testo_in(self):
        return self.t_in.get("1.0", "end").strip()

    def _scrivi_out(self, testo):
        self.t_out.configure(state="normal")
        self.t_out.delete("1.0", "end")
        self.t_out.insert("1.0", testo)
        self.t_out.configure(state="disabled")

    def _aggiorna_bottoni(self):
        if not hasattr(self, "b_esegui") or not self.b_esegui.winfo_exists():
            return
        nome = self._contatto()
        t = self._testo_in()
        self.b_infile.configure(state="disabled")
        if not t:
            self.l_modo.configure(text="scrivi o incolla qui", text_color=GRIGIO)
            self.b_esegui.configure(text="Cifra / Decifra", state="disabled")
        elif M.trova_token(t) is not None:
            self.l_modo.configure(text="testo cifrato riconosciuto → verrà DECIFRATO", text_color=VERDE)
            self.b_esegui.configure(text="🔓 Decifra", state="normal")
        elif nome is None:
            self.l_modo.configure(text="crea o importa prima un contatto", text_color=ARANCIO)
            self.b_esegui.configure(text="🔒 Cifra", state="disabled")
        else:
            self.l_modo.configure(text=f"testo in chiaro → verrà CIFRATO per {nome}", text_color=GRIGIO)
            self.b_esegui.configure(text=f"🔒 Cifra per {nome}", state="normal")
            self.b_infile.configure(state="normal")
        stato_f = "normal" if (nome and self._file_scelti and not self._occupato) else "disabled"
        self.b_cifra_file.configure(state=stato_f, text=f"🔒 Cifra file per {nome}" if nome else "🔒 Cifra file")
        self.b_apri_tmut.configure(state="disabled" if self._occupato else "normal")
        if self._occupato:
            self.b_esegui.configure(state="disabled")
            self.b_infile.configure(state="disabled")

    def _ctrl_invio(self, _e):
        self.after(1, self.esegui)
        return "break"

    # ------------------------------------------------------------ lavori lunghi
    def _lavora(self, lavoro, fine):
        """Esegue 'lavoro(progresso)' in un thread; poi 'fine(risultato, errore)' nella finestra."""
        self._occupato = True
        self._aggiorna_bottoni()
        self.pb.set(0)

        def progresso(x):
            self.after(0, lambda: self.pb.set(x))

        def corpo():
            try:
                r, e = lavoro(progresso), None
            except Exception as ex:          # riportato nella finestra
                r, e = None, ex
            self.after(0, lambda: self._fine_lavoro(fine, r, e))

        threading.Thread(target=corpo, daemon=True).start()

    def _fine_lavoro(self, fine, r, e):
        self._occupato = False
        self._ultima_attivita = time.time()
        if self.archivio.aperto and self.frame is not None and hasattr(self, "pb") and self.pb.winfo_exists():
            self._aggiorna_bottoni()
            fine(r, e)

    # ----------------------------------------------------------- azioni messaggio
    def esegui(self):
        t = self._testo_in()
        if not t or self._occupato:
            return
        try:
            if M.trova_token(t) is not None:
                r = self.archivio.decifra(t)
                self._scrivi_out(r["testo"])
                msg = (f"✔ Decifrato — conversazione con {r['contatto']} — scritto il {quando(r['scritto'])}. "
                       f"Si potrà aprire fino al {M.scade_il(r['giorno'])}.")
                if r["gia_letto"]:
                    self.stato(msg + "\n⚠ Questo messaggio l'hai GIÀ aperto prima: se te lo hanno "
                                     "rimandato, potrebbe essere un riuso fuori contesto.", ARANCIO)
                else:
                    self.stato(msg, VERDE)
            else:
                nome = self._contatto()
                if nome is None:
                    raise M.ErroreTM("Crea o importa prima un contatto.")
                out, g = self.archivio.cifra(nome, t)
                self._scrivi_out(out)
                self.stato(f"✔ Cifrato per {nome}. Copialo e mandalo dove vuoi: email, WhatsApp, "
                           f"qualsiasi chat. Si potrà aprire fino al {M.scade_il(g)}.", VERDE)
        except M.Scaduto as e:
            self._scrivi_out("")
            self.stato(f"⌛ {e}", ARANCIO)
        except M.ErroreTM as e:
            self._scrivi_out("")
            self.stato(f"✖ {e}", ROSSO)

    def cifra_testo_in_file(self):
        t, nome = self._testo_in(), self._contatto()
        if not t or nome is None or M.trova_token(t) is not None or self._occupato:
            return
        cartella = filedialog.askdirectory(parent=self, title="Dove salvo il file cifrato?")
        if not cartella:
            return
        try:
            p, g = self.archivio.cifra_testo_file(nome, t, cartella)
        except (M.ErroreTM, OSError) as e:
            self.stato(f"✖ {e}", ROSSO)
            return
        self.stato(f"✔ Messaggio cifrato per {nome} nel file «{os.path.basename(p)}» in {vis(cartella)}. "
                   f"Allegalo dove vuoi. Si potrà aprire fino al {M.scade_il(g)}.", VERDE)

    def incolla(self):
        try:
            t = self.clipboard_get()
        except tk.TclError:
            self.stato("Gli appunti sono vuoti.", ARANCIO)
            return
        self.t_in.delete("1.0", "end")
        self.t_in.insert("1.0", t)
        self._aggiorna_bottoni()

    def pulisci(self):
        self.t_in.delete("1.0", "end")
        self._scrivi_out("")
        self._aggiorna_bottoni()
        self.stato("", GRIGIO)

    def sposta_su(self):
        t = self.t_out.get("1.0", "end").strip()
        if not t:
            return
        self.t_in.delete("1.0", "end")
        self.t_in.insert("1.0", t)
        self._scrivi_out("")
        self._aggiorna_bottoni()

    def apri_txt(self):
        p = filedialog.askopenfilename(parent=self, title="Apri testo",
                                       filetypes=[("Testo", "*.txt"), ("Tutti i file", "*.*")])
        if not p:
            return
        try:
            with open(p, "r", encoding="utf-8", errors="replace") as f:
                t = f.read()
        except OSError as e:
            self.stato(f"✖ Non riesco ad aprire il file: {e}", ROSSO)
            return
        self.t_in.delete("1.0", "end")
        self.t_in.insert("1.0", t)
        self._aggiorna_bottoni()

    def salva_txt(self):
        t = self.t_out.get("1.0", "end").strip()
        if not t:
            return
        cifrato = M.trova_token(t) is not None
        if not cifrato and not messagebox.askyesno(
                NOME_APP, "Stai per salvare il testo IN CHIARO su disco.\n"
                          "Resterà leggibile da chiunque abbia accesso al file. Continuo?", parent=self):
            return
        p = filedialog.asksaveasfilename(
            parent=self, title="Salva testo", defaultextension=".txt",
            initialfile="messaggio_cifrato.txt" if cifrato else "messaggio.txt",
            filetypes=[("Testo", "*.txt")])
        if not p:
            return
        try:
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write(t + "\n")
        except OSError as e:
            self.stato(f"✖ Non riesco a salvare: {e}", ROSSO)
            return
        self.stato(f"✔ Salvato in {vis(p)}", VERDE)

    # -------------------------------------------------------------- azioni file
    def scegli_file(self, aggiungi=False):
        ps = filedialog.askopenfilenames(parent=self, title="Scegli i file da cifrare (anche più di uno, con Ctrl)")
        if not ps:
            return
        scelti = list(self._file_scelti) if aggiungi else []
        for p in ps:
            p = os.path.abspath(p)
            if p not in scelti:
                scelti.append(p)
        tot = sum(os.path.getsize(p) for p in scelti)
        if tot > M.DIM_MAX_TOTALE:
            self.stato(f"✖ Troppo grande: massimo {M.DIM_MAX_TOTALE >> 30} GB in tutto.", ROSSO)
            return
        if len(scelti) > M.MAX_FILE_PACCHETTO:
            self.stato(f"✖ Troppi file: massimo {M.MAX_FILE_PACCHETTO}.", ROSSO)
            return
        self._file_scelti = scelti
        self._mostra_scelti()

    def svuota_file(self):
        self._file_scelti = []
        self._mostra_scelti()

    def _mostra_scelti(self):
        fs = self._file_scelti
        if not fs:
            self.l_file.configure(text="nessun file scelto", text_color=GRIGIO)
        else:
            tot = M.dim_leggibile(sum(os.path.getsize(p) for p in fs if os.path.isfile(p)))
            corto = lambda n: n if len(n) <= 28 else n[:18] + "…" + n[-8:]  # noqa: E731
            if len(fs) == 1:
                testo = f"{corto(os.path.basename(fs[0]))}  ({tot})"
            else:
                nomi = ", ".join(corto(os.path.basename(p)) for p in fs[:2])
                altri = f" e altri {len(fs) - 2}" if len(fs) > 2 else ""
                testo = f"{len(fs)} file, {tot} → un pacchetto\n{nomi}{altri}"
            self.l_file.configure(text=testo, text_color="white")
        self._aggiorna_bottoni()

    def cifra_file(self):
        nome, fs = self._contatto(), list(self._file_scelti)
        if not nome or not fs or self._occupato:
            return
        spariti = [os.path.basename(p) for p in fs if not os.path.isfile(p)]
        if spariti:
            self.stato("✖ Questi file non esistono più: " + ", ".join(spariti), ROSSO)
            return
        dim_parte = dict(M.DIM_PARTI)[self.om_parti.get()]
        cartella = filedialog.askdirectory(parent=self, initialdir=os.path.dirname(fs[0]),
                                           title="Dove salvo i file cifrati?")
        if not cartella:
            return
        cosa = f"«{os.path.basename(fs[0])}»" if len(fs) == 1 else f"{len(fs)} file (pacchetto)"
        self.log(f"— Cifro {cosa} per {nome}…")

        def fine(r, e):
            if e is not None:
                self.log(f"✖ {e}")
                self.stato(f"✖ {e}", ROSSO)
                return
            parti, g = r
            for q in parti:
                self.log(f"   {os.path.basename(q)}  ({M.dim_leggibile(os.path.getsize(q))})")
            n = len(parti)
            self.log(f"✔ Fatto: {n} file .tmut in {vis(cartella)}")
            self.stato(f"✔ {cosa} cifrato per {nome} in {n} file .tmut "
                       f"({'manda tutte le parti' if n > 1 else 'allegalo dove vuoi'}). "
                       f"Si potrà aprire fino al {M.scade_il(g)}.", VERDE)
            self.svuota_file()

        if len(fs) == 1:
            lavoro = lambda prog: self.archivio.cifra_file(nome, fs[0], dim_parte, cartella, prog)  # noqa: E731
        else:
            lavoro = lambda prog: self.archivio.cifra_pacchetto(nome, fs, dim_parte, cartella, prog)  # noqa: E731
        self._lavora(lavoro, fine)

    def scegli_tmut(self):
        ps = filedialog.askopenfilenames(parent=self, title="Scegli i file .tmut (tutte le parti)",
                                         filetypes=[("Testo Mutante", "*.tmut"), ("Tutti i file", "*.*")])
        if ps:
            self.apri_tmut(list(ps))

    def apri_tmut(self, percorsi):
        if self._occupato or not percorsi:
            return
        percorsi = M.con_parti_sorelle(percorsi)
        self.tabs.set(TAB_FILE)
        self.log(f"— Apro {len(percorsi)} file…")

        def fine(r, e):
            if e is not None:
                self.log(f"✖ {e}")
                self.stato(f"✖ {e}", ROSSO)
                return
            gruppi, errori = r
            for nomef, msg in errori:
                self.log(f"✖ {nomef}: {msg}")
            self._da_ricomporre = list(gruppi.values())
            if not gruppi:
                self.stato("✖ Nessun file si è potuto aprire: vedi il resoconto.", ROSSO)
                return
            self._prossimo_gruppo()

        self._lavora(lambda prog: self.archivio.analizza_file(percorsi, prog), fine)

    def _prossimo_gruppo(self):
        if not self._da_ricomporre:
            return
        G = self._da_ricomporre.pop(0)
        da = f"da {G['contatto']}, scritto il {quando(G['scritto'])}, apribile fino al {M.scade_il(G['giorno'])}"
        avviso = ("\n⚠ L'avevi GIÀ aperto prima: se te lo hanno rimandato, potrebbe essere un riuso fuori contesto."
                  if G["gia_letto"] else "")
        if G["tipo"] == M.TIPO_TESTO:
            self._scrivi_out(G["testo"])
            self.tabs.set(TAB_MSG)
            self.log(f"✔ Messaggio {da}: mostrato nella scheda Messaggio.")
            self.stato(f"✔ Messaggio decifrato — {da}.{avviso}", ARANCIO if avviso else VERDE)
            self._prossimo_gruppo()
            return
        if G["mancanti"]:
            m = ", ".join(map(str, G["mancanti"]))
            self.log(f"✖ «{G['nome']}» ({M.dim_leggibile(G['dim'])}): mancano le parti {m} di {G['totale']}. "
                     "Riprova scegliendole tutte insieme.")
            self.stato(f"✖ «{G['nome']}»: mancano le parti {m} di {G['totale']}.", ROSSO)
            self._prossimo_gruppo()
            return
        primo = G["parti"][1]
        if G["tipo"] == M.TIPO_PACCHETTO:
            self._estrai(G, da, avviso, os.path.dirname(primo))
            return
        dest = filedialog.asksaveasfilename(parent=self, title="Dove salvo il file decifrato?",
                                            initialdir=os.path.dirname(primo), initialfile=G["nome"])
        if not dest:
            self.log(f"   «{G['nome']}»: salvataggio annullato.")
            self._prossimo_gruppo()
            return

        def fine(r, e):
            if e is not None:
                self.log(f"✖ «{G['nome']}»: {e}")
                self.stato(f"✖ {e}", ROSSO)
            else:
                self.log(f"✔ «{G['nome']}» ({M.dim_leggibile(G['dim'])}) {da} → {vis(dest)}")
                self.stato(f"✔ File decifrato e salvato: {vis(dest)} — {da}.{avviso}", ARANCIO if avviso else VERDE)
            self._prossimo_gruppo()

        self._lavora(lambda prog: self.archivio.ricomponi(G, dest, prog), fine)

    def _estrai(self, G, da, avviso, vicino):
        cartella = filedialog.askdirectory(parent=self, initialdir=vicino,
                                           title=f"Dove metto i {G['nome']}? (creo una cartella nuova lì dentro)")
        if not cartella:
            self.log(f"   Pacchetto di {G['nome']}: estrazione annullata.")
            self._prossimo_gruppo()
            return

        def fine(r, e):
            if e is not None:
                self.log(f"✖ Pacchetto di {G['nome']}: {e}")
                self.stato(f"✖ {e}", ROSSO)
            else:
                sotto, creati = r
                self.log(f"✔ Pacchetto di {G['nome']} {da} → {vis(sotto)}")
                for c in creati:
                    self.log(f"   {os.path.basename(c)}  ({M.dim_leggibile(os.path.getsize(c))})")
                self.stato(f"✔ {len(creati)} file decifrati nella cartella «{os.path.basename(sotto)}» — {da}. "
                           f"Ricorda che sono in chiaro.{avviso}", ARANCIO if avviso else VERDE)
                if sys.platform == "win32":
                    try:
                        os.startfile(sotto)
                    except OSError:
                        pass
            self._prossimo_gruppo()

        self._lavora(lambda prog: self.archivio.estrai_pacchetto(G, cartella, prog), fine)

    # ---------------------------------------------------------------- appunti
    def copia_uscita(self):
        t = self.t_out.get("1.0", "end").strip()
        if t:
            self.copia(t, "Testo cifrato" if M.trova_token(t) else "Testo")

    def copia(self, testo, cosa):
        self.clipboard_clear()
        self.clipboard_append(testo)
        self.update()
        self._copiato = testo
        self._id_copia += 1
        n = self._id_copia
        self.after(APPUNTI_SEC * 1000, lambda: self._svuota_appunti(n))
        self.stato(f"✔ {cosa} copiato. Gli appunti si svuotano da soli tra {APPUNTI_SEC} secondi.", VERDE)

    def _svuota_appunti(self, n=None):
        if self._copiato is None or (n is not None and n != self._id_copia):
            return
        try:
            attuale = self.clipboard_get()
        except tk.TclError:
            attuale = None
        if attuale == self._copiato:
            self.clipboard_clear()
            self.clipboard_append("")
            self.update()
        self._copiato = None

    # ------------------------------------------------------------------- varie
    def elimina_contatto(self):
        nome = self._contatto()
        if nome is None or self._occupato:
            return
        if not messagebox.askyesno(
                NOME_APP, f"Eliminare '{nome}'?\n\nLa sua chiave viene distrutta: i messaggi e i file "
                          "scambiati con lui non si potranno più aprire, e per riparlarvi "
                          "servirà un nuovo abbinamento.", parent=self):
            return
        self.archivio.elimina_contatto(nome)
        self.aggiorna_contatti()
        self.stato(f"Contatto '{nome}' eliminato, chiave distrutta.", ARANCIO)

    def blocca(self):
        if self._occupato:
            self.stato("Attendi la fine del lavoro in corso prima di bloccare.", ARANCIO)
            return
        self._svuota_appunti()
        self.archivio.chiudi()
        self._file_scelti = []
        for w in self.winfo_children():
            if isinstance(w, ctk.CTkToplevel):
                w.destroy()
        self.mostra_pin()

    def _attivita(self, _e=None):
        self._ultima_attivita = time.time()

    def _controlla_inattivita(self):
        if (self.archivio.aperto and not self._occupato
                and time.time() - self._ultima_attivita > INATTIVITA_SEC):
            self.blocca()
        self.after(15000, self._controlla_inattivita)

    def esci(self):
        if self._occupato and not messagebox.askyesno(
                NOME_APP, "C'è un lavoro in corso: se chiudi ora il file resta incompleto. Chiudo lo stesso?",
                parent=self):
            return
        self._svuota_appunti()
        self.archivio.chiudi()
        self.destroy()


if __name__ == "__main__":
    da_aprire = [os.path.abspath(p) for p in sys.argv[1:]
                 if p.lower().endswith(M.ESTENSIONE) and os.path.isfile(p)]
    if sys.platform == "win32":
        try:  # icona giusta nella barra delle applicazioni
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("TestoMutante.App")
        except (AttributeError, OSError):
            pass
    App(da_aprire).mainloop()
