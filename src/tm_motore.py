"""
Testo Mutante - motore crittografico
Ideazione: Gaetano Bonanno - Sviluppo con Claude (Anthropic)

Schema:
- Abbinamento: un segreto casuale di 160 bit, scambiato UNA volta (di persona /
  videochiamata) come codice di 36 caratteri (32 + 4 di controllo).
- Chiave a cricchetto giornaliera: K(giorno+1) = HMAC(K(giorno), "avanza").
  Si va solo avanti: dalla chiave di oggi non si torna a quella di ieri.
- Sul disco resta, per ogni contatto, solo la chiave del giorno piu' vecchio
  della finestra (oggi - 6). Le chiavi precedenti non esistono piu' da nessuna
  parte: i messaggi piu' vecchi di 7 giorni diventano illeggibili per tutti.
- Messaggio: AES-256-GCM con chiave del giorno. Dentro: data/ora, numero unico
  (contro il riuso), testo, imbottitura a blocchi di 64 byte.
- Archivio locale (contatti + messaggi gia' visti): AES-256-GCM con chiave
  derivata dal PIN tramite scrypt. Il PIN non viene mai salvato.
"""

import base64
import datetime as dt
import hashlib
import hmac
import json
import os
import re
import secrets
import struct
import time

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

VERSIONE = "1.4"
PREFISSO = "TM1:"
FINE = ":"
FINESTRA = 7            # giorni leggibili: oggi + 6 precedenti
FUTURO_OK = 1           # tolleranza per orologi/fusi avanti di un giorno
EPOCA = dt.date(2026, 1, 1).toordinal()
NOME_FILE = "testo_mutante.dat"

FILE_MAGIC = b"TMUT"
ESTENSIONE = ".tmut"
DIM_MAX_PARTE = 500 << 20          # 500 MB per parte
DIM_MAX_TOTALE = 4 << 30           # 4 GB per file (app PC)
DIM_PARTI = [                      # (etichetta, byte)
    ("18 MB — va bene anche per la mail", 18 << 20),
    ("10 MB", 10 << 20),
    ("95 MB", 95 << 20),
    ("Non dividere (fino a 500 MB)", DIM_MAX_PARTE),
]
TIPO_TESTO, TIPO_FILE, TIPO_PACCHETTO = 0, 1, 2
_PK_MAGIC = b"TMPK"
MAX_FILE_PACCHETTO = 1000
ESTENSIONE_CHIAVI = ".tmkey"
_EXP_MAGIC = b"TMEX"
_PBKDF2_ITER = 600_000              # come la pagina web: i .tmkey passano da PC a telefono

_VER = 1
_MAGIC = b"TMV1"
_BLOCCO_FILE = 256
_INT_F = struct.Struct(">Q8sB8sHHQH")   # ora, numero, tipo, gruppo, parte, totale, dim, len nome
_SCRYPT_N = 2 ** 17
_BLOCCO = 64


class ErroreTM(Exception):
    pass


class PinErrato(ErroreTM):
    pass


class Scaduto(ErroreTM):
    pass


# ---------------------------------------------------------------- utilita'

def oggi():
    """Giorno corrente (UTC) come numero ordinale: uguale per tutti i fusi."""
    return dt.datetime.now(dt.timezone.utc).date().toordinal()


def data_giorno(g):
    return dt.date.fromordinal(g).strftime("%d/%m/%Y")


def _hm(k, m):
    return hmac.new(k, m, hashlib.sha256).digest()


def _avanza(k, passi):
    for _ in range(passi):
        k = _hm(k, b"TM1-avanza")
    return k


def _chiave_messaggi(k):
    return _hm(k, b"TM1-messaggi")


def _chiave_file(k):
    return _hm(k, b"TM1-file")


# Base64 "sicuro per le chat": niente "/" (link), niente "_" "*" "~" (formattazione
# WhatsApp/Telegram), niente "=" finali. Restano lettere, cifre, "+" e "-".
_A = str.maketrans("/", "-")
_B = str.maketrans("-", "/")


def _cod(b):
    return base64.b64encode(b).decode("ascii").rstrip("=").translate(_A)


def _dec(s):
    s = s.translate(_B)
    s += "=" * (-len(s) % 4)
    return base64.b64decode(s, validate=True)


_RE_TOKEN = re.compile(r"TM1:([A-Za-z0-9+\-\s]+?):")
_RE_TOKEN_NUDO = re.compile(r"TM1:([A-Za-z0-9+\-]+)")


def trova_token(testo):
    """Trova il blocco cifrato anche se incollato in mezzo ad altro testo o
    spezzato su piu' righe da un client di posta."""
    m = _RE_TOKEN.search(testo) or _RE_TOKEN_NUDO.search(testo)
    if not m:
        return None
    return re.sub(r"\s+", "", m.group(1))


# ------------------------------------------------------------ abbinamento

def _controllo(seed):
    d = hashlib.sha256(b"TM1-controllo" + seed).digest()[:5]
    return base64.b32encode(d).decode("ascii")[:4]


def nuovo_abbinamento():
    """Restituisce (segreto, codice leggibile 'XXXX-XXXX-...')."""
    seed = secrets.token_bytes(20)
    corpo = base64.b32encode(seed).decode("ascii") + _controllo(seed)
    codice = "-".join(corpo[i:i + 4] for i in range(0, len(corpo), 4))
    return seed, codice


def leggi_codice(testo):
    t = testo.upper().replace("0", "O").replace("1", "I").replace("8", "B")
    t = re.sub(r"[^A-Z2-7]", "", t)
    if len(t) != 36:
        raise ErroreTM(f"Il codice deve avere 36 caratteri: ne ho contati {len(t)}.")
    seed = base64.b32decode(t[:32])
    if not hmac.compare_digest(_controllo(seed), t[32:]):
        raise ErroreTM("Codice sbagliato: controlla di averlo copiato o dettato bene.")
    return seed


# ------------------------------------------------------------- messaggio

def _impacchetta(testo):
    t = testo.encode("utf-8")
    corpo = (struct.pack(">Q", int(time.time() * 1000))
             + secrets.token_bytes(8)
             + struct.pack(">I", len(t)) + t)
    return corpo + b"\x00" * (-len(corpo) % _BLOCCO)


def _spacchetta(b):
    if len(b) < 20:
        raise ErroreTM("Contenuto non valido.")
    ts = struct.unpack(">Q", b[:8])[0]
    mid = b[8:16]
    n = struct.unpack(">I", b[16:20])[0]
    if 20 + n > len(b):
        raise ErroreTM("Contenuto non valido.")
    return ts / 1000.0, mid, b[20:20 + n].decode("utf-8")


# --------------------------------------------------------------- archivio

class Archivio:
    def __init__(self, cartella):
        self.percorso = os.path.join(cartella, NOME_FILE)
        self._chiave = None
        self._salt = None
        self.dati = None

    # --- PIN e file
    @staticmethod
    def _deriva(pin, salt):
        return Scrypt(salt=salt, length=32, n=_SCRYPT_N, r=8, p=1).derive(pin.encode("utf-8"))

    def esiste(self):
        return os.path.isfile(self.percorso)

    @property
    def aperto(self):
        return self._chiave is not None

    def crea(self, pin):
        self._salt = secrets.token_bytes(16)
        self._chiave = self._deriva(pin, self._salt)
        self.dati = {"contatti": {}, "visti": {}}
        self.salva()

    def apri(self, pin):
        with open(self.percorso, "rb") as f:
            raw = f.read()
        if len(raw) < 4 + 16 + 12 + 16 or raw[:4] != _MAGIC:
            raise ErroreTM("Il file dell'archivio non e' valido o e' rovinato.")
        salt, nonce, ct = raw[4:20], raw[20:32], raw[32:]
        chiave = self._deriva(pin, salt)
        try:
            pt = AESGCM(chiave).decrypt(nonce, ct, _MAGIC + salt)
        except InvalidTag:
            raise PinErrato("PIN errato.")
        self._salt, self._chiave = salt, chiave
        self.dati = json.loads(pt.decode("utf-8"))
        self.aggiorna()

    def verifica_pin(self, pin):
        return self.aperto and hmac.compare_digest(self._deriva(pin, self._salt), self._chiave)

    def cambia_pin(self, nuovo):
        self._salt = secrets.token_bytes(16)
        self._chiave = self._deriva(nuovo, self._salt)
        self.salva()

    def salva(self):
        nonce = secrets.token_bytes(12)
        pt = json.dumps(self.dati, separators=(",", ":")).encode("utf-8")
        ct = AESGCM(self._chiave).encrypt(nonce, pt, _MAGIC + self._salt)
        tmp = self.percorso + ".tmp"
        with open(tmp, "wb") as f:
            f.write(_MAGIC + self._salt + nonce + ct)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.percorso)

    def chiudi(self):
        self._chiave = None
        self._salt = None
        self.dati = None

    # --- cricchetto
    def aggiorna(self):
        """Fa avanzare le chiavi: quelle uscite dalla finestra vengono distrutte."""
        base = oggi() - (FINESTRA - 1)
        cambiato = False
        for c in self.dati["contatti"].values():
            if c["d"] < base:
                c["k"] = _avanza(bytes.fromhex(c["k"]), base - c["d"]).hex()
                c["d"] = base
                cambiato = True
        visti = self.dati["visti"]
        vecchi = [h for h, g in visti.items() if g < base]
        for h in vecchi:
            del visti[h]
        if vecchi:
            cambiato = True
        if cambiato:
            self.salva()

    # --- contatti
    def nomi(self):
        return sorted(self.dati["contatti"], key=str.lower)

    def aggiungi_contatto(self, nome, seed):
        nome = nome.strip()
        if not nome:
            raise ErroreTM("Scrivi un nome per il contatto.")
        if nome in self.dati["contatti"]:
            raise ErroreTM(f"Esiste gia' un contatto di nome '{nome}'.")
        base = max(oggi() - (FINESTRA - 1), EPOCA)
        k = _avanza(_hm(seed, b"TM1-origine"), base - EPOCA)
        self.dati["contatti"][nome] = {
            "k": k.hex(), "d": base,
            "creato": dt.datetime.now().strftime("%d/%m/%Y %H:%M"),
        }
        self.salva()

    def elimina_contatto(self, nome):
        self.dati["contatti"].pop(nome, None)
        self.salva()

    # --- cifra / decifra
    def cifra(self, nome, testo):
        if not testo.strip():
            raise ErroreTM("Non c'e' niente da cifrare.")
        if nome not in self.dati["contatti"]:
            raise ErroreTM("Scegli un contatto.")
        self.aggiorna()
        c = self.dati["contatti"][nome]
        g = oggi()
        if g < c["d"]:
            raise ErroreTM("La data del PC e' tornata indietro rispetto alle chiavi: "
                           "controlla data e ora.")
        k = _avanza(bytes.fromhex(c["k"]), g - c["d"])
        testa = bytes([_VER]) + struct.pack(">I", g)
        nonce = secrets.token_bytes(12)
        ct = AESGCM(_chiave_messaggi(k)).encrypt(nonce, _impacchetta(testo), testa)
        return PREFISSO + _cod(testa + nonce + ct) + FINE, g

    def decifra(self, testo):
        tok = trova_token(testo)
        if tok is None:
            raise ErroreTM("Non trovo un testo cifrato (deve iniziare con TM1:).")
        try:
            raw = _dec(tok)
        except Exception:
            raise ErroreTM("Il testo cifrato e' rovinato o incompleto: ricopialo per intero.")
        if len(raw) < 5 + 12 + 16 + _BLOCCO:
            raise ErroreTM("Il testo cifrato e' troppo corto: forse e' stato tagliato.")
        if raw[0] != _VER:
            raise ErroreTM("Versione del messaggio non supportata: aggiorna l'app.")
        g = struct.unpack(">I", raw[1:5])[0]
        self.aggiorna()
        self._controlla_giorno(g)
        testa, nonce, ct = raw[:5], raw[5:17], raw[17:]
        distrutte = 0
        for nome, c in self.dati["contatti"].items():
            if g < c["d"]:
                distrutte += 1
                continue
            k = _avanza(bytes.fromhex(c["k"]), g - c["d"])
            try:
                pt = AESGCM(_chiave_messaggi(k)).decrypt(nonce, ct, testa)
            except InvalidTag:
                continue
            ts, mid, t = _spacchetta(pt)
            h = mid.hex()
            gia = h in self.dati["visti"]
            if not gia:
                self.dati["visti"][h] = g
                self.salva()
            return {"contatto": nome, "testo": t, "scritto": ts,
                    "gia_letto": gia, "giorno": g}
        if distrutte and distrutte == len(self.dati["contatti"]):
            raise Scaduto(f"Messaggio del {data_giorno(g)}: la chiave di quel giorno "
                          "e' gia' stata distrutta. Non si puo' piu' aprire.")
        raise ErroreTM("Nessuno dei tuoi contatti riesce ad aprirlo: non e' per te, "
                       "oppure e' stato modificato lungo la strada.")


    # ------------------------------------------------------------ comuni
    @staticmethod
    def _controlla_giorno(g):
        o = oggi()
        if g < o - (FINESTRA - 1):
            raise Scaduto(
                f"Messaggio del {data_giorno(g)}: la chiave di quel giorno e' stata distrutta. "
                f"Non si puo' piu' aprire, da nessuno (finestra di {FINESTRA} giorni).")
        if g > o + FUTURO_OK:
            raise ErroreTM(f"Il messaggio ha una data nel futuro ({data_giorno(g)}): "
                           "controlla data e ora del PC.")

    def _chiave_oggi(self, nome):
        if nome not in self.dati["contatti"]:
            raise ErroreTM("Scegli un contatto.")
        self.aggiorna()
        c = self.dati["contatti"][nome]
        g = oggi()
        if g < c["d"]:
            raise ErroreTM("La data del PC e' tornata indietro rispetto alle chiavi: "
                           "controlla data e ora.")
        return _avanza(bytes.fromhex(c["k"]), g - c["d"]), g

    # ------------------------------------------------------------ file .tmut
    def _cifra_parte(self, k, g, tipo, gruppo, parte, totale, dimtot, nomefile, dati):
        nb = nomefile.encode("utf-8")[:240].decode("utf-8", "ignore").encode("utf-8")
        corpo = (_INT_F.pack(int(time.time() * 1000), secrets.token_bytes(8), tipo, gruppo,
                             parte, totale, dimtot, len(nb))
                 + nb + struct.pack(">I", len(dati)) + dati)
        corpo += b"\x00" * (-len(corpo) % _BLOCCO_FILE)
        testa = FILE_MAGIC + bytes([_VER]) + struct.pack(">I", g)
        nonce = secrets.token_bytes(12)
        return testa + nonce + AESGCM(_chiave_file(k)).encrypt(nonce, corpo, testa)

    def cifra_file(self, nome, percorso, dim_parte, cartella, progresso=None):
        """Cifra qualsiasi file, diviso in parti da dim_parte byte. Restituisce (percorsi, giorno)."""
        dim = os.path.getsize(percorso)
        with open(percorso, "rb") as f:
            return self._cifra_flusso(nome, f, dim, os.path.basename(percorso), TIPO_FILE,
                                      dim_parte, cartella, progresso)

    def cifra_pacchetto(self, nome, percorsi, dim_parte, cartella, progresso=None):
        """Piu' file insieme in un unico pacchetto cifrato (diviso in parti se serve)."""
        if not percorsi:
            raise ErroreTM("Scegli almeno un file.")
        if len(percorsi) > MAX_FILE_PACCHETTO:
            raise ErroreTM(f"Troppi file: massimo {MAX_FILE_PACCHETTO} per pacchetto.")
        lettore = _LettorePacchetto(percorsi)
        return self._cifra_flusso(nome, lettore, lettore.dim, f"{len(percorsi)} file", TIPO_PACCHETTO,
                                  dim_parte, cartella, progresso)

    def _cifra_flusso(self, nome, f, dim, nomefile, tipo, dim_parte, cartella, progresso):
        k, g = self._chiave_oggi(nome)
        if dim > DIM_MAX_TOTALE:
            raise ErroreTM(f"Troppo grande: massimo {DIM_MAX_TOTALE >> 30} GB.")
        dim_parte = max(1 << 20, min(int(dim_parte), DIM_MAX_PARTE))
        totale = max(1, -(-dim // dim_parte))
        if totale > 9999:
            raise ErroreTM("Troppe parti: scegli parti piu' grandi.")
        gruppo = secrets.token_bytes(8)
        sigla = gruppo.hex()[:8]
        cifre = max(2, len(str(totale)))
        usciti = []
        for i in range(1, totale + 1):
            dati = f.read(min(dim_parte, dim - (i - 1) * dim_parte))
            if len(dati) != min(dim_parte, dim - (i - 1) * dim_parte):
                raise ErroreTM("Un file e' cambiato mentre lo cifravo: riprova.")
            blob = self._cifra_parte(k, g, tipo, gruppo, i, totale, dim, nomefile, dati)
            nomeout = (f"TM_{sigla}{ESTENSIONE}" if totale == 1 else
                       f"TM_{sigla}_parte{i:0{cifre}d}di{totale:0{cifre}d}{ESTENSIONE}")
            out = os.path.join(cartella, nomeout)
            with open(out, "wb") as o:
                o.write(blob)
            usciti.append(out)
            del blob, dati
            if progresso:
                progresso(i / totale)
        return usciti, g

    def cifra_testo_file(self, nome, testo, cartella):
        """Il messaggio scritto, come file .tmut: chi lo apre lo vede subito a schermo."""
        if not testo.strip():
            raise ErroreTM("Non c'e' niente da cifrare.")
        k, g = self._chiave_oggi(nome)
        dati = testo.encode("utf-8")
        gruppo = secrets.token_bytes(8)
        out = os.path.join(cartella, f"TM_{gruppo.hex()[:8]}{ESTENSIONE}")
        with open(out, "wb") as o:
            o.write(self._cifra_parte(k, g, TIPO_TESTO, gruppo, 1, 1, len(dati), "messaggio.txt", dati))
        return out, g

    def _apri_parte(self, blob):
        if len(blob) < 9 + 12 + 16 + _BLOCCO_FILE or blob[:4] != FILE_MAGIC:
            raise ErroreTM("Non e' un file di Testo Mutante, oppure e' rovinato.")
        if blob[4] != _VER:
            raise ErroreTM("Versione del file non supportata: aggiorna l'app.")
        g = struct.unpack(">I", blob[5:9])[0]
        self._controlla_giorno(g)
        testa, nonce, ct = blob[:9], blob[9:21], blob[21:]
        distrutte = 0
        for nome, c in self.dati["contatti"].items():
            if g < c["d"]:
                distrutte += 1
                continue
            k = _avanza(bytes.fromhex(c["k"]), g - c["d"])
            try:
                pt = AESGCM(_chiave_file(k)).decrypt(nonce, ct, testa)
            except InvalidTag:
                continue
            ts, mid, tipo, gruppo, parte, totale, dimtot, nl = _INT_F.unpack_from(pt, 0)
            o = _INT_F.size
            nomefile = pt[o:o + nl].decode("utf-8", "replace")
            o += nl
            n = struct.unpack_from(">I", pt, o)[0]
            o += 4
            if o + n > len(pt) or not 1 <= parte <= totale:
                raise ErroreTM("Contenuto non valido.")
            return {"contatto": nome, "giorno": g, "scritto": ts / 1000.0, "mid": mid.hex(),
                    "tipo": tipo, "gruppo": gruppo.hex(), "parte": parte, "totale": totale,
                    "dim": dimtot, "nome": nome_sicuro(nomefile), "dati": memoryview(pt)[o:o + n]}
        if distrutte and distrutte == len(self.dati["contatti"]):
            raise Scaduto(f"File del {data_giorno(g)}: la chiave di quel giorno e' gia' stata "
                          "distrutta. Non si puo' piu' aprire.")
        raise ErroreTM("Nessuno dei tuoi contatti riesce ad aprirlo: non e' per te, "
                       "oppure e' stato modificato lungo la strada.")

    def analizza_file(self, percorsi, progresso=None):
        """Prima passata: apre e verifica ogni .tmut, li raggruppa per file d'origine.
        Restituisce (gruppi, errori). Ogni gruppo ha 'mancanti' = parti che non hai scelto."""
        self.aggiorna()
        gruppi, errori, cambiato = {}, [], False
        for i, p in enumerate(percorsi, 1):
            try:
                if os.path.getsize(p) > DIM_MAX_PARTE + 65536:
                    raise ErroreTM("File troppo grande per essere una parte di Testo Mutante.")
                with open(p, "rb") as f:
                    r = self._apri_parte(f.read())
            except ErroreTM as e:
                errori.append((os.path.basename(p), str(e)))
                continue
            except OSError as e:
                errori.append((os.path.basename(p), f"non riesco a leggerlo ({e.strerror})"))
                continue
            G = gruppi.setdefault(r["gruppo"], {
                "nome": r["nome"], "tipo": r["tipo"], "totale": r["totale"], "dim": r["dim"],
                "contatto": r["contatto"], "scritto": r["scritto"], "giorno": r["giorno"],
                "parti": {}, "gia_letto": True})
            G["parti"][r["parte"]] = p
            G["giorno"] = min(G["giorno"], r["giorno"])
            if r["tipo"] == TIPO_TESTO:
                G["testo"] = bytes(r["dati"]).decode("utf-8", "replace")
            if r["mid"] not in self.dati["visti"]:
                self.dati["visti"][r["mid"]] = r["giorno"]
                G["gia_letto"] = False
                cambiato = True
            del r
            if progresso:
                progresso(i / len(percorsi))
        if cambiato:
            self.salva()
        for G in gruppi.values():
            G["mancanti"] = [n for n in range(1, G["totale"] + 1) if n not in G["parti"]]
        return gruppi, errori

    def ricomponi(self, G, percorso_out, progresso=None):
        """Seconda passata: riapre le parti in ordine e ricostruisce il file originale."""
        if G["mancanti"]:
            raise ErroreTM("Mancano le parti: " + ", ".join(map(str, G["mancanti"])))
        tmp = percorso_out + ".parziale"
        scritti = 0
        try:
            with open(tmp, "wb") as out:
                for n in range(1, G["totale"] + 1):
                    with open(G["parti"][n], "rb") as f:
                        r = self._apri_parte(f.read())
                    if r["parte"] != n or r["totale"] != G["totale"] or r["dim"] != G["dim"]:
                        raise ErroreTM("Le parti non appartengono allo stesso file.")
                    out.write(r["dati"])
                    scritti += len(r["dati"])
                    del r
                    if progresso:
                        progresso(n / G["totale"])
            if scritti != G["dim"]:
                raise ErroreTM("La dimensione ricostruita non corrisponde: file incompleto.")
            os.replace(tmp, percorso_out)
        except BaseException:
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise

    def estrai_pacchetto(self, G, cartella, progresso=None):
        """Ricompone un pacchetto ed estrae i file in una sottocartella nuova
        («Da Mario 26-11-2026 13.17»), cosi' non tocca niente di quello che c'e' gia'.
        Restituisce (sottocartella, percorsi creati)."""
        quando = dt.datetime.fromtimestamp(G["scritto"]).strftime("%d-%m-%Y %H.%M")
        sotto = nome_libero(cartella, nome_sicuro(f"Da {G['contatto']} {quando}"), e_cartella=True)
        os.makedirs(sotto)
        tmp = os.path.join(sotto, f".tm_{secrets.token_hex(4)}.pacchetto")
        creati = []
        try:
            self.ricomponi(G, tmp, (lambda x: progresso(x * 0.6)) if progresso else None)
            with open(tmp, "rb") as f:
                if f.read(4) != _PK_MAGIC:
                    raise ErroreTM("Pacchetto non valido.")
                n = struct.unpack(">I", f.read(4))[0]
                for i in range(n):
                    ln = struct.unpack(">H", f.read(2))[0]
                    nomef = nome_sicuro(f.read(ln).decode("utf-8", "replace"))
                    dim = struct.unpack(">Q", f.read(8))[0]
                    dest = nome_libero(sotto, nomef)
                    with open(dest, "xb") as o:
                        resta = dim
                        while resta:
                            b = f.read(min(resta, 8 << 20))
                            if not b:
                                raise ErroreTM("Pacchetto troncato.")
                            o.write(b)
                            resta -= len(b)
                    creati.append(dest)
                    if progresso:
                        progresso(0.6 + 0.4 * (i + 1) / n)
        finally:
            try:
                os.remove(tmp)
            except OSError:
                pass
            if not creati:
                try:
                    os.rmdir(sotto)
                except OSError:
                    pass
        return sotto, creati


    # ------------------------------------------------- esporta / importa contatti
    def esporta_contatti(self, password):
        """File .tmkey con le chiavi dei contatti, cifrato con una password sua (PBKDF2,
        stesso formato della pagina web). Restituisce (byte, numero contatti)."""
        if len(password) < 10:
            raise ErroreTM("La password dell'esportazione deve avere almeno 10 caratteri.")
        self.aggiorna()
        if not self.dati["contatti"]:
            raise ErroreTM("Non ci sono contatti da esportare.")
        salt = secrets.token_bytes(16)
        testa = _EXP_MAGIC + bytes([_VER]) + salt + struct.pack(">I", _PBKDF2_ITER)
        nonce = secrets.token_bytes(12)
        pt = json.dumps({"v": 1, "esportato": dt.datetime.now().strftime("%d/%m/%Y %H:%M"),
                         "contatti": self.dati["contatti"]}, separators=(",", ":")).encode("utf-8")
        chiave = _pbkdf2(password, salt, _PBKDF2_ITER)
        return testa + nonce + AESGCM(chiave).encrypt(nonce, pt, testa), len(self.dati["contatti"])

    def importa_contatti(self, blob, password):
        """Aggiunge i contatti di un .tmkey. Restituisce (aggiunti, gia_presenti, data_esportazione)."""
        if len(blob) < 25 + 12 + 16 or blob[:4] != _EXP_MAGIC:
            raise ErroreTM("Non e' un file di esportazione di Testo Mutante (.tmkey).")
        if blob[4] != _VER:
            raise ErroreTM("Versione del file non supportata: aggiorna l'app.")
        salt, it = blob[5:21], struct.unpack(">I", blob[21:25])[0]
        if not 100_000 <= it <= 10_000_000:
            raise ErroreTM("File di esportazione non valido.")
        testa, nonce, ct = blob[:25], blob[25:37], blob[37:]
        try:
            pt = AESGCM(_pbkdf2(password, salt, it)).decrypt(nonce, ct, testa)
        except InvalidTag:
            raise ErroreTM("Password errata, oppure file rovinato.")
        dati = json.loads(pt.decode("utf-8"))
        contatti = dati.get("contatti", {})
        for c in contatti.values():
            if not (isinstance(c.get("d"), int) and re.fullmatch(r"[0-9a-f]{64}", str(c.get("k", "")))):
                raise ErroreTM("File di esportazione non valido.")
        aggiunti, gia = [], []
        for nome, c in contatti.items():
            if any(_stessa_chiave(c, c2) for c2 in self.dati["contatti"].values()):
                gia.append(nome)
                continue
            nuovo, i = nome, 2
            while nuovo in self.dati["contatti"]:
                nuovo, i = f"{nome} ({i})", i + 1
            self.dati["contatti"][nuovo] = {"k": c["k"], "d": c["d"], "creato": c.get("creato", "")}
            aggiunti.append(nuovo)
        self.salva()
        self.aggiorna()
        return aggiunti, gia, dati.get("esportato", "")


def _pbkdf2(password, salt, it):
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt,
                      iterations=it).derive(password.encode("utf-8"))


def _stessa_chiave(a, b):
    d = max(a["d"], b["d"])
    return hmac.compare_digest(_avanza(bytes.fromhex(a["k"]), d - a["d"]),
                               _avanza(bytes.fromhex(b["k"]), d - b["d"]))


_RE_PARTE = re.compile(r"^(TM_[0-9a-f]{8})_parte\d+di\d+\.tmut$", re.I)


def con_parti_sorelle(percorsi):
    """Se apri una sola parte di un file diviso, trova le altre nella stessa cartella."""
    out = list(dict.fromkeys(os.path.abspath(p) for p in percorsi))
    for p in list(out):
        m = _RE_PARTE.match(os.path.basename(p))
        if not m:
            continue
        cartella, pref = os.path.dirname(p), m.group(1).lower() + "_parte"
        try:
            vicini = sorted(os.listdir(cartella))
        except OSError:
            continue
        for f in vicini:
            if f.lower().startswith(pref) and f.lower().endswith(ESTENSIONE):
                q = os.path.join(cartella, f)
                if q not in out:
                    out.append(q)
    return out


class _LettorePacchetto:
    """Legge come un unico flusso: intestazione TMPK + (nome, dimensione, contenuto) di ogni file,
    senza caricare i file in memoria."""
    def __init__(self, percorsi):
        self.pezzi = [_PK_MAGIC + struct.pack(">I", len(percorsi))]
        usati = set()
        for p in percorsi:
            nome = os.path.basename(p)
            base, est = os.path.splitext(nome)
            i = 2
            while nome.lower() in usati:
                nome, i = f"{base} ({i}){est}", i + 1
            usati.add(nome.lower())
            nb = nome.encode("utf-8")[:240].decode("utf-8", "ignore").encode("utf-8")
            dim = os.path.getsize(p)
            self.pezzi.append(struct.pack(">H", len(nb)) + nb + struct.pack(">Q", dim))
            self.pezzi.append((p, dim))
        self.dim = sum(len(x) if isinstance(x, bytes) else x[1] for x in self.pezzi)
        self._i, self._f, self._resta = 0, None, 0

    def read(self, n):
        out = bytearray()
        while len(out) < n and self._i < len(self.pezzi):
            pezzo = self.pezzi[self._i]
            if isinstance(pezzo, bytes):
                out += pezzo
                self._i += 1
                continue
            if self._f is None:
                self._f = open(pezzo[0], "rb")
                self._resta = pezzo[1]
            b = self._f.read(min(n - len(out), self._resta))
            if not b and self._resta:
                raise ErroreTM(f"Il file «{os.path.basename(pezzo[0])}» e' cambiato mentre lo cifravo.")
            out += b
            self._resta -= len(b)
            if self._resta == 0:
                self._f.close()
                self._f, self._i = None, self._i + 1
        # l'intestazione di un file puo' sforare n: il resto lo rimetto davanti
        if len(out) > n:
            self.pezzi.insert(self._i, bytes(out[n:]))
            del out[n:]
        return bytes(out)


def nome_libero(cartella, nome, e_cartella=False):
    """Percorso nella cartella che non sovrascrive niente: «foto.jpg», «foto (2).jpg», ..."""
    base, est = (nome, "") if e_cartella else os.path.splitext(nome)
    p, i = os.path.join(cartella, nome), 2
    while os.path.exists(p):
        p, i = os.path.join(cartella, f"{base} ({i}){est}"), i + 1
    return p


def nome_sicuro(nome):
    """Il nome viaggia cifrato, ma lo ripuliamo comunque: niente percorsi, niente caratteri vietati."""
    nome = re.split(r"[\\/]", nome)[-1]
    nome = re.sub(r'[<>:"|?*\x00-\x1f]', "_", nome).strip(" .")
    return nome or "file"


def dim_leggibile(n):
    for u in ("byte", "KB", "MB", "GB"):
        if n < 1024 or u == "GB":
            return f"{n:.0f} {u}" if u == "byte" else f"{n:.1f} {u}"
        n /= 1024


def scade_il(g):
    """Ultimo giorno in cui un messaggio del giorno g si potra' aprire."""
    return data_giorno(g + FINESTRA - 1)
