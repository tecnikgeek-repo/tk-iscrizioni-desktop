"""Collaudo della versione Store dentro il suo pacchetto: run.py --prova-store <prima|dopo> <cartella>.

Scrive <cartella>/<fase>.json. Lo usa .github/workflows/store-prova.yml, che prima di installare il pacchetto
prepara i dati di chi usava la versione scaricata dal sito (cartella «Dati», password cifrata, licenza) e
risponde dall'esterno al ritorno del login Microsoft (oauth-url.txt), come farebbe il browser."""
import json
import os
import sys
import traceback

CASELLA_SITO = "sito@esempio.it"
CASELLA_STORE = "store@esempio.it"


def run(fase, cartella):
    from tkiscrizioni import VERSION, lingua, mailscan, ms_store, msoauth, vault
    from tkiscrizioni.store import Store
    from tkiscrizioni.util import data_dir, data_dir_vera
    esito = {"fase": fase, "versione": VERSION}

    def prova(nome, f):
        try:
            esito[nome] = f()
        except Exception:
            esito[nome] = "ERRORE " + traceback.format_exc()[-700:]

    prova("da_store", ms_store.da_store)
    prova("id_app", ms_store.id_app)
    prova("eseguibile", ms_store.eseguibile)

    def icona_store():
        """Dentro il pacchetto: identità presente e l'icona sul desktop si crea (poi si cancella)."""
        from tkiscrizioni import tk_icona_store
        if not tk_icona_store.id_app():
            return False
        percorso = tk_icona_store.crea("tk-iscrizioni-prova", "prova")
        ok = os.path.isfile(percorso)
        if ok:
            os.remove(percorso)
        return ok
    prova("icona_store", icona_store)
    prova("cartella_dati", data_dir)
    prova("cartella_dati_vera", data_dir_vera)
    prova("lingua", lambda: f"{lingua.LINGUA} (scelta: {lingua.scelta()})")
    prova("certificati", lambda: len(mailscan._ctx().get_ca_certs()) > 50)
    db = Store()
    caselle = lambda: [a["email"] for a in db.accounts()]
    # dati di chi usava già la versione del sito: li scrive il workflow prima di installare
    prova("casella_della_versione_sito", lambda: CASELLA_SITO in caselle())
    prova("password_della_versione_sito", lambda: vault.get_secret(CASELLA_SITO) == "pàssword del sito")
    prova("chi_aveva_il_sito_resta_in_italiano", lambda: lingua.scelta() == "it")
    licenza = os.path.join(os.environ.get("APPDATA", ""), "tk-iscrizioni")
    if fase == "prima":
        def scrivi():
            db.add_account(CASELLA_STORE, "altro", "imap.esempio.it", 993, "password")
            vault.set_secret(CASELLA_STORE, "pàssword dello Store")
            for d in (data_dir(), licenza):
                os.makedirs(d, exist_ok=True)
                with open(os.path.join(d, "prova-store.txt"), "w", encoding="utf-8") as fh:
                    fh.write("àèìòù")
            return CASELLA_STORE in caselle()
        prova("scrive_dati", scrivi)
    else:
        prova("dati_conservati", lambda: CASELLA_STORE in caselle()
              and vault.get_secret(CASELLA_STORE) == "pàssword dello Store"
              and open(os.path.join(data_dir(), "prova-store.txt"), encoding="utf-8").read() == "àèìòù")

    def imap_tls():
        """Connessione cifrata a un server di posta vero (porta 993), senza accedere."""
        import imaplib
        im = imaplib.IMAP4_SSL("imap.gmail.com", 993, ssl_context=mailscan._ctx(), timeout=30)
        try:
            return "IMAP4REV1" in im.capabilities or "IMAP4rev1" in im.capabilities
        finally:
            im.shutdown()
    prova("imap_tls", imap_tls)

    def oauth():
        """Login Microsoft: il programma ascolta su localhost e la risposta arriva da FUORI dal pacchetto
        (il workflow fa la parte del browser). Il cambio del codice con i token è simulato."""
        url = os.path.join(cartella, f"oauth-url-{fase}.txt")
        msoauth.webbrowser.open = lambda u: open(url, "w", encoding="utf-8").write(u)
        msoauth._post = lambda indirizzo, dati, timeout=30: {"access_token": "prova:" + dati["code"],
                                                             "refresh_token": "r", "expires_in": 3600}
        tok = msoauth.login("prova-client", "common", "prova@outlook.it", timeout=120)
        return tok["access_token"] == "prova:codice-di-prova"
    prova("oauth_localhost", oauth)

    def finestra():
        from PySide6.QtWidgets import QApplication
        from tkiscrizioni.app import MainWindow
        from tkiscrizioni.util import Settings
        w = MainWindow(Settings(), db)
        w.show()
        QApplication.processEvents()
        w.grab().save(os.path.join(cartella, fase + ".png"))
        w.close()
        return True
    prova("finestra", finestra)
    with open(os.path.join(cartella, fase + ".json"), "w", encoding="utf-8") as fh:
        json.dump(esito, fh, ensure_ascii=False, indent=1)
    sys.exit(0)
