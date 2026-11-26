"""Schermate dell'app per il README, con dati FINTI.

    python tools\\schermate_app.py

Lavora in una cartella temporanea (cancellata alla fine): niente dei tuoi contatti, file o percorsi
finisce nelle immagini. Crea in docs\\img: app_messaggio.png, app_file.png, app_guida.png, app_backup.png.
Serve Pillow:  pip install pillow      (solo Windows)
Durante l'esecuzione non toccare mouse e tastiera: le finestre vengono fotografate dallo schermo.
"""

import ctypes
import os
import shutil
import sys
import tempfile

QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.path.dirname(QUI)
sys.path.insert(0, os.path.join(RADICE, "src"))

TMP = tempfile.mkdtemp(prefix="tm_schermate_")
os.environ["TM_DATI"] = os.path.join(TMP, "dati")      # l'app usa questa cartella, non la tua

from PIL import ImageGrab          # noqa: E402
import tm_motore as M              # noqa: E402
import testo_mutante as T          # noqa: E402

USCITA = os.path.join(RADICE, "docs", "img")
PIN = "schermate-finte"
PERCORSO_FINTO = r"C:\TestoMutante\dati\testo_mutante.dat"


def prepara():
    os.makedirs(os.environ["TM_DATI"], exist_ok=True)
    io = M.Archivio(os.environ["TM_DATI"])
    io.crea(PIN)
    os.makedirs(os.path.join(TMP, "mario"))
    mario = M.Archivio(os.path.join(TMP, "mario"))
    mario.crea(PIN)
    seed, _ = M.nuovo_abbinamento()
    io.aggiungi_contatto("Mario", seed)
    mario.aggiungi_contatto("Gaetano", seed)
    io.aggiungi_contatto("Anna", M.nuovo_abbinamento()[0])
    msg, _ = mario.cifra("Gaetano", "Ciao! Ti confermo l'appuntamento di venerdì alle 18:00.\n"
                                    "Porta i documenti che ti ho detto. 😉")
    cartella = os.path.join(TMP, "file")
    os.makedirs(cartella)
    files = []
    for nome, dim in (("Preventivo cucina.pdf", 2_400_000), ("foto_vacanze_01.jpg", 3_100_000),
                      ("foto_vacanze_02.jpg", 2_800_000), ("Contratto affitto.docx", 450_000)):
        p = os.path.join(cartella, nome)
        with open(p, "wb") as f:
            f.write(os.urandom(dim))
        files.append(p)
    io.chiudi()
    return msg, files


def foto(finestra, nome):
    """Fotografa la finestra intera (bordi compresi) e la salva in docs\\img."""
    finestra.attributes("-topmost", True)
    finestra.lift()
    finestra.update()
    hwnd = ctypes.windll.user32.GetParent(finestra.winfo_id()) or finestra.winfo_id()
    r = ctypes.wintypes.RECT()
    # DWMWA_EXTENDED_FRAME_BOUNDS = 9: il rettangolo vero, senza l'ombra
    if ctypes.windll.dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(r), ctypes.sizeof(r)) != 0:
        ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(r))
    img = ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom), all_screens=True)
    os.makedirs(USCITA, exist_ok=True)
    img.save(os.path.join(USCITA, nome), optimize=True)
    finestra.attributes("-topmost", False)
    print("  creata", nome)


def main():
    if sys.platform != "win32":
        sys.exit("Questo script funziona solo su Windows.")
    import ctypes.wintypes  # noqa: F401
    msg, files = prepara()
    app = T.App()
    app.geometry("960x800+60+40")
    app.archivio.apri(PIN)
    app.mostra_principale()
    passi = []

    def poi(ms, f):
        passi.append((ms, f))

    # 1. messaggio ricevuto da Mario, decifrato
    def messaggio():
        app.om.set("Mario")
        app.t_in.insert("1.0", msg)
        app._aggiorna_bottoni()
        app.esegui()
    poi(800, messaggio)
    poi(900, lambda: foto(app, "app_messaggio.png"))

    # 2. scheda File con quattro file scelti (pacchetto) e un resoconto d'esempio
    def scheda_file():
        app.tabs.set(T.TAB_FILE)
        app._file_scelti = list(files)
        app._mostra_scelti()
        app.pb.set(1)
        app.log("— Apro 3 file…")
        app.log("✔ Pacchetto di 4 file da Mario, scritto il 26/11/2026 alle 15:02 → Documenti\\Da Mario 26-11-2026 15.02")
        for p in files:
            app.log(f"   {os.path.basename(p)}  ({M.dim_leggibile(os.path.getsize(p))})")
        app.stato("✔ 4 file decifrati nella cartella «Da Mario 26-11-2026 15.02». Ricorda che sono in chiaro.", T.VERDE)
    poi(600, scheda_file)
    poi(900, lambda: foto(app, "app_file.png"))

    # 3. guida
    finestre = {}

    def guida():
        finestre["g"] = T.FinestraGuida(app)
        finestre["g"].geometry("780x720+120+60")
    poi(400, guida)
    poi(1200, lambda: foto(finestre["g"], "app_guida.png"))
    poi(200, lambda: finestre["g"].destroy())

    # 4. backup, con un percorso di esempio al posto del tuo
    def backup():
        finestre["b"] = b = T.FinestraBackup(app)
        b.geometry("+140+80")
        b.e_percorso.configure(state="normal")
        b.e_percorso.delete(0, "end")
        b.e_percorso.insert(0, PERCORSO_FINTO)
        b.e_percorso.configure(state="readonly")
    poi(400, backup)
    poi(1200, lambda: foto(finestre["b"], "app_backup.png"))
    poi(200, lambda: finestre["b"].destroy())
    poi(300, app.destroy)

    def esegui(i=0):
        if i < len(passi):
            ms, f = passi[i]
            app.after(ms, lambda: (f(), esegui(i + 1)))

    print("Creo le schermate (non toccare mouse e tastiera)…")
    esegui()
    app.mainloop()


if __name__ == "__main__":
    try:
        main()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print("Fatto. Controlla le immagini in docs\\img prima di pubblicarle.")
