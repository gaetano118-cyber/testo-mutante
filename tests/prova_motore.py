"""Prove automatiche del motore di Testo Mutante.   Uso:  python tests/prova_motore.py"""

import hashlib
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import tm_motore as M  # noqa: E402


def impronta(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class ProveMotore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.tmp.name
        for n in ("a", "b", "out"):
            os.makedirs(os.path.join(d, n))
        self.A = M.Archivio(os.path.join(d, "a"))
        self.A.crea("pinA123")
        self.B = M.Archivio(os.path.join(d, "b"))
        self.B.crea("pinB123")
        seed, codice = M.nuovo_abbinamento()
        self.A.aggiungi_contatto("Mario", seed)
        self.B.aggiungi_contatto("Gaetano", M.leggi_codice(codice.lower().replace("-", " ")))
        self.out = os.path.join(d, "out")

    def tearDown(self):
        self.tmp.cleanup()

    def test_messaggio_andata_e_ritorno(self):
        m, _ = self.A.cifra("Mario", "Ciao è à 😀 _corsivo_ *grassetto*")
        spezzato = "ecco: " + "\n".join(m[i:i + 30] for i in range(0, len(m), 30)) + " saluti"
        r = self.B.decifra(spezzato)
        self.assertEqual(r["testo"], "Ciao è à 😀 _corsivo_ *grassetto*")
        self.assertFalse(r["gia_letto"])
        self.assertTrue(self.B.decifra(m)["gia_letto"])

    def test_manomissione(self):
        m, _ = self.A.cifra("Mario", "ciao")
        rotto = m[:20] + ("A" if m[20] != "A" else "B") + m[21:]
        with self.assertRaises(M.ErroreTM):
            self.B.decifra(rotto)

    def test_codice_sbagliato(self):
        _, codice = M.nuovo_abbinamento()
        with self.assertRaises(M.ErroreTM):
            M.leggi_codice(codice[:-1] + ("A" if codice[-1] != "A" else "B"))

    def test_pin_errato(self):
        self.B.chiudi()
        with self.assertRaises(M.PinErrato):
            M.Archivio(os.path.dirname(self.B.percorso)).apri("sbagliato")

    def test_scadenza_dopo_7_giorni(self):
        m, _ = self.A.cifra("Mario", "scade")
        vero = M.oggi()
        with mock.patch.object(M, "oggi", return_value=vero + 6):
            self.assertEqual(self.B.decifra(m)["testo"], "scade")
        with mock.patch.object(M, "oggi", return_value=vero + 7):
            with self.assertRaises(M.Scaduto):
                self.B.decifra(m)
        # il cricchetto e' avanzato: anche tornando al giorno vero non si apre piu'
        with self.assertRaises(M.ErroreTM):
            self.B.decifra(m)

    def test_file_diviso(self):
        orig = os.path.join(self.out, "foto è.jpg")
        with open(orig, "wb") as f:
            f.write(os.urandom(25 << 20))
        parti, _ = self.A.cifra_file("Mario", orig, 10 << 20, self.out)
        self.assertEqual(len(parti), 3)
        gruppi, errori = self.B.analizza_file(M.con_parti_sorelle([parti[1]]))
        self.assertEqual(errori, [])
        G = list(gruppi.values())[0]
        self.assertEqual((G["nome"], G["mancanti"]), ("foto è.jpg", []))
        dest = os.path.join(self.out, "ricostruito.jpg")
        self.B.ricomponi(G, dest)
        self.assertEqual(impronta(orig), impronta(dest))

    def test_parte_mancante(self):
        orig = os.path.join(self.out, "x.bin")
        with open(orig, "wb") as f:
            f.write(os.urandom(15 << 20))
        parti, _ = self.A.cifra_file("Mario", orig, 10 << 20, self.out)
        G = list(self.B.analizza_file(parti[:1])[0].values())[0]
        self.assertEqual(G["mancanti"], [2])
        with self.assertRaises(M.ErroreTM):
            self.B.ricomponi(G, os.path.join(self.out, "y.bin"))

    def test_pacchetto(self):
        fs = []
        for i, (n, dim) in enumerate([("foto.jpg", 7 << 20), ("foto.jpg", 3 << 20), ("vuoto.txt", 0), ("doc.pdf", 12 << 20)]):
            d = os.path.join(self.out, f"cartella{i}")
            os.makedirs(d)
            fs.append(os.path.join(d, n))
            with open(fs[-1], "wb") as f:
                f.write(os.urandom(dim))
        parti, _ = self.A.cifra_pacchetto("Mario", fs, 10 << 20, self.out)
        G = list(self.B.analizza_file(parti)[0].values())[0]
        self.assertEqual((G["tipo"], G["mancanti"]), (M.TIPO_PACCHETTO, []))
        sotto, creati = self.B.estrai_pacchetto(G, self.out)
        self.assertEqual([os.path.basename(c) for c in creati], ["foto.jpg", "foto (2).jpg", "vuoto.txt", "doc.pdf"])
        self.assertEqual([impronta(a) for a in fs], [impronta(c) for c in creati])
        self.assertNotEqual(self.B.estrai_pacchetto(G, self.out)[0], sotto)   # seconda volta: cartella nuova

    def test_testo_in_file(self):
        p, _ = self.A.cifra_testo_file("Mario", "messaggio in un file", self.out)
        G = list(self.B.analizza_file([p])[0].values())[0]
        self.assertEqual((G["tipo"], G["testo"]), (M.TIPO_TESTO, "messaggio in un file"))

    def test_esporta_importa(self):
        blob, n = self.A.esporta_contatti("passwordlunga1")
        self.assertEqual(n, 1)
        C = M.Archivio(os.path.join(self.tmp.name, "out"))
        C.crea("pinC1234")
        with self.assertRaises(M.ErroreTM):
            C.importa_contatti(blob, "sbagliata!!")
        self.assertEqual(C.importa_contatti(blob, "passwordlunga1")[0], ["Mario"])
        self.assertEqual(C.importa_contatti(blob, "passwordlunga1")[1], ["Mario"])   # gia' presente
        m, _ = self.B.cifra("Gaetano", "letto dalla copia importata")
        self.assertEqual(C.decifra(m)["testo"], "letto dalla copia importata")

    def test_nome_sicuro(self):
        self.assertEqual(M.nome_sicuro("..\\..\\Windows/system32:evil?.exe"), "system32_evil_.exe")
        self.assertEqual(M.nome_sicuro(".."), "file")


if __name__ == "__main__":
    unittest.main(verbosity=2)
