"""Lingua del programma. I testi nel codice sono in italiano: T("Analizza") dà la traduzione di lingue.py.

    T("Analizza")                     testo semplice
    T("{0} di {1} email", 3, 10)      con argomenti il testo è un modello per str.format

Una traduzione che manca resta in italiano (tests/prova_lingue.py le elenca). La lingua si legge all'avvio:
la scelta sta in impostazioni.json («lingua»: «auto» oppure il codice), TKISCR_LINGUA la sostituisce (collaudi)."""
import os
import re

# italiano sempre in fondo all'elenco
LINGUE = (("en", "English"), ("fr", "Français"), ("es", "Español"), ("ru", "Русский"), ("zh", "中文"),
          ("it", "Italiano"))
CODICI = tuple(c for c, _ in LINGUE)
PAYPAL = {"en": "en_US", "fr": "fr_FR", "es": "es_ES", "ru": "ru_RU", "zh": "zh_CN", "it": "it_IT"}
_PEZZI = re.compile(r"^(\s*(?::\w+: ?)?\s*)(.*?)((?: \((?:Ctrl|⌘)\+[^)]*\)|\t.*)?\s*)$", re.S)


def _impostazioni():
    from tkiscrizioni.util import Settings
    return Settings()


def di_sistema():
    """Prima lingua di Windows (o del Mac, o di Linux) fra quelle disponibili; altrimenti inglese."""
    from PySide6.QtCore import QLocale
    for nome in QLocale.system().uiLanguages():
        codice = nome.replace("_", "-").split("-")[0].lower()
        if codice in CODICI:
            return codice
    return "en"


def scelta():
    """«auto» oppure il codice scelto. Chi usava già tk-iscrizioni prima delle traduzioni resta in italiano."""
    s = _impostazioni()
    v = s.value("lingua", "")
    if v != "auto" and v not in CODICI:
        from tkiscrizioni.util import data_dir
        gia_usato = bool(s.data) or os.path.isfile(os.path.join(data_dir(), "archivio.db"))
        v = "it" if gia_usato else "auto"
        s.setValue("lingua", v)
    return v


def scegli(codice):
    _impostazioni().setValue("lingua", codice)


def effettiva(codice):
    return di_sistema() if codice == "auto" else codice


def _iniziale():
    prova = os.environ.get("TKISCR_LINGUA", "")  # collaudi
    if prova in CODICI:
        return prova
    try:
        return effettiva(scelta())
    except Exception:  # impostazioni illeggibili: meglio la lingua del sistema che non partire
        return "it"


LINGUA = _iniziale()


def _catalogo(codice):
    if codice == "it":
        return {}
    from tkiscrizioni.lingue import ORDINE, TESTI
    i = ORDINE.index(codice)
    return {it: voci[i] for it, voci in TESTI.items()}


_TESTI = _catalogo(LINGUA)


def cerca(testo, catalogo):
    """Traduzione di `testo`, None se manca."""
    if testo in catalogo:
        return catalogo[testo]
    prima, nucleo, dopo = _PEZZI.match(testo).groups()
    if nucleo in catalogo:
        return prima + catalogo[nucleo] + dopo
    if nucleo.endswith("…") and nucleo[:-1] in catalogo:
        return prima + catalogo[nucleo[:-1]] + "…" + dopo
    return None


def T(testo, *valori):
    if LINGUA != "it":
        testo = cerca(testo, _TESTI) or testo
    return testo.format(*valori) if valori else testo


def in_lingua(testo, codice):
    """Un testo in una lingua diversa da quella in uso."""
    return cerca(testo, _catalogo(codice)) or testo


_DATA = {"en": "%d %b %Y", "zh": "%Y-%m-%d", "ru": "%d.%m.%Y"}
_MESI_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def data(giorno=None, ora=False):
    """Data breve (e ora) come si scrive nella lingua del programma; giorno = time.struct_time."""
    import time
    giorno = giorno or time.localtime()
    formato = _DATA.get(LINGUA, "%d/%m/%Y")
    if "%b" in formato:  # il nome del mese non deve dipendere dalla lingua di Windows
        formato = formato.replace("%b", _MESI_EN[giorno.tm_mon - 1])
    return time.strftime(formato + (" %H:%M" if ora else ""), giorno)


def decimale(testo):
    """Virgola o punto nei numeri già scritti col punto."""
    return testo if LINGUA in ("en", "zh") else testo.replace(".", ",")


def migliaia(n):
    """Numero intero con il separatore delle migliaia della lingua (1.234 · 1,234 · 1 234)."""
    testo = f"{int(n):,}"
    sep = {"en": ",", "zh": ",", "fr": "\u202f", "ru": "\u00a0"}.get(LINGUA, ".")
    return testo.replace(",", sep)
