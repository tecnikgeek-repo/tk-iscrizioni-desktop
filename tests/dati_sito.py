"""Collaudo dello Store: crea i dati di chi usava la versione scaricata dal sito (TKISCR_DATA = la sua cartella «Dati»)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tkiscrizioni import vault  # noqa: E402
from tkiscrizioni.store import Store  # noqa: E402
from tkiscrizioni.util import Settings, data_dir  # noqa: E402

if "--controlla" in sys.argv:  # dopo la disinstallazione dallo Store: tutto come prima
    caselle = [a["email"] for a in Store().accounts()]
    assert caselle == ["sito@esempio.it"], caselle
    assert vault.get_secret("sito@esempio.it") == "pàssword del sito"
    print("i dati della versione del sito sono intatti")
else:
    Store().add_account("sito@esempio.it", "altro", "imap.esempio.it", 993, "password")
    vault.set_secret("sito@esempio.it", "pàssword del sito")
    with open(Settings().path, "w", encoding="utf-8") as fh:  # la versione del sito non conosceva la lingua
        fh.write('{"welcome_ok": true}')
    print(os.listdir(data_dir()))
