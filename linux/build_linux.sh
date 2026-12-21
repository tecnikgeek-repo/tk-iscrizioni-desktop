#!/bin/bash
# Crea dist/tk-iscrizioni-<versione>-<arch>.deb (Ubuntu 22.04+, Debian 12+). Da eseguire su Linux (Ubuntu di casa o runner di GitHub).
# Uso: bash linux/build_linux.sh
# Usa al massimo METÀ dei processori (JOBS per cambiarlo): con tutti, sul PC di casa la memoria si riempie.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export JOBS="${JOBS:-$(( $(nproc) / 2 > 0 ? $(nproc) / 2 : 1 ))}"  # esportato: dopo taskset nproc vede già la metà
if [ -z "${TK_BUILD_LIMITATA:-}" ] && command -v taskset >/dev/null; then
    export TK_BUILD_LIMITATA=1
    exec nice -n 10 taskset -c "0-$(( JOBS - 1 ))" bash "$0" "$@"
fi
ARCH="$(uname -m)"
PY="${PYTHON:-python3}"
VERSION="$($PY -c "import re;print(re.search(r'VERSION = \"(.+)\"', open('tkiscrizioni/__init__.py').read()).group(1))")"
echo "== tk-iscrizioni $VERSION per Linux ($ARCH), $JOBS processori"

$PY -m venv .venv-linux
# shellcheck disable=SC1091
source .venv-linux/bin/activate
python -m pip install --quiet --upgrade pip
python -m pip install --quiet "pyside6-essentials==6.11.*" certifi secretstorage pyinstaller

mkdir -p dist build
if [ "${SKIP_CORE_TEST:-0}" != "1" ]; then
    echo "== test del motore e dell'interfaccia (finto server IMAP, portachiavi con voci di prova)"
    QT_QPA_PLATFORM=offscreen python tests/test_core.py > "dist/test-core-linux-$ARCH.txt" 2>&1 || {
        tail -n 60 "dist/test-core-linux-$ARCH.txt"; echo "TEST DEL MOTORE FALLITI"; exit 1; }
    tail -n 2 "dist/test-core-linux-$ARCH.txt"
    QT_QPA_PLATFORM=offscreen python tests/test_ui_scan.py > "dist/test-ui-linux-$ARCH.txt" 2>&1 || {
        tail -n 60 "dist/test-ui-linux-$ARCH.txt"; echo "TEST DELL'INTERFACCIA FALLITI"; exit 1; }
    tail -n 2 "dist/test-ui-linux-$ARCH.txt"
fi

bash linux/librerie_x11.sh

echo "== licenze"
rm -rf build/licenze
python tools_licenze.py "$ROOT/build/licenze" linux
for f in COPYING-AGPL-3.0.txt COMPONENTI.txt LGPL-3.0.txt; do
    [ -f "build/licenze/$f" ] || { echo "MANCA licenze/$f"; exit 1; }
done

echo "== programma"
rm -rf build/tk-iscrizioni-linux dist/tk-iscrizioni
pyinstaller --noconfirm --clean --workpath build/tk-iscrizioni-linux linux/tk-iscrizioni-linux.spec

echo "== pacchetto .deb"
mkdir -p build/deb
cat > build/deb/tk-iscrizioni.desktop <<'FINE'
[Desktop Entry]
Type=Application
Name=tk-iscrizioni
GenericName=Iscrizioni email
Comment=A cosa sei iscritto con la tua email (TecnikGeek)
Exec=tk-iscrizioni %U
TryExec=/usr/bin/tk-iscrizioni
Icon=tk-iscrizioni
Terminal=false
Categories=Network;Email;
Keywords=email;posta;newsletter;iscrizioni;disiscrizione;account;
StartupWMClass=tk-iscrizioni
FINE
OUT="$(bash linux/crea_deb.sh dist/tk-iscrizioni tk-iscrizioni "$VERSION" build/deb/tk-iscrizioni.desktop assets/tk-iscrizioni-512.png | tail -n 1)"
[ -f "$OUT" ] || { echo "CREAZIONE DEB FALLITA"; exit 1; }

# le prove partono dal programma installato col .deb (serve sudo senza password: runner di GitHub o Ubuntu di casa)
echo "== installazione del .deb"
sudo -n apt-get install -y -q --allow-downgrades -o DPkg::Lock::Timeout=120 "$OUT" > build/installa-deb.log 2>&1 || {
    tail -n 20 build/installa-deb.log; echo "INSTALLAZIONE DEL DEB FALLITA"; exit 1; }
PROG=/usr/bin/tk-iscrizioni

echo "== selftest (dal programma installato: finestra con dati di esempio + esportazione)"
SHOT="$ROOT/dist/selftest-linux-$ARCH.png"
CSV="$ROOT/dist/selftest-linux-$ARCH.csv"
rm -f "$SHOT" "$CSV"
QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-offscreen}" timeout 90 "$PROG" --selftest "$SHOT" || true
[ -f "$SHOT" ] || { echo "SELFTEST FALLITO: il programma non si avvia"; exit 1; }
[ -s "$CSV" ] || { echo "SELFTEST FALLITO: l'esportazione non funziona"; exit 1; }
echo "   selftest OK ($(wc -l < "$CSV") righe esportate)"

echo "== portachiavi dal pacchetto (voci di prova)"
VAULT_TXT="$ROOT/dist/vault-linux-$ARCH.txt"
rm -f "$VAULT_TXT"
timeout 60 "$PROG" --vault-test "$VAULT_TXT" || true
cat "$VAULT_TXT" 2>/dev/null || true; echo
if [ "${CI:-}" = "true" ] && ! grep -q "^OK" "$VAULT_TXT" 2>/dev/null; then
    echo "PROVA DEL PORTACHIAVI FALLITA (sul runner il portachiavi di prova c'è: deve funzionare)"; exit 1
fi

bash linux/prova_x11.sh "$OUT" --selftest FOTO

if [ "${SKIP_UPDATE_TEST:-0}" != "1" ]; then
    echo "== test aggiornamento automatico (.deb firmato, installato dal programma)"
    WORK="$(mktemp -d)"
    chmod 755 "$WORK"
    NUOVO="$(DEB_USCITA="$WORK" bash linux/crea_deb.sh dist/tk-iscrizioni tk-iscrizioni 99.0.0 build/deb/tk-iscrizioni.desktop assets/tk-iscrizioni-512.png | tail -n 1)"
    SHA="$(sha256sum "$NUOVO" | cut -d' ' -f1)"
    SIZE="$(stat -c %s "$NUOVO")"
    MANIFEST="$WORK/tk-iscrizioni.json"
    printf '{"version":"99.0.0","notes":["test"],"linux-deb-%s":{"url":"file://%s","sha256":"%s","size":%s}}' \
        "$ARCH" "$NUOVO" "$SHA" "$SIZE" > "$MANIFEST"
    # aggiornamenti firmati: chiave usa e getta solo per questo test (la vera resta sul PC di Pietro)
    read -r SEME PUB <<< "$(python mac/firma_aggiornamenti.py prova)"
    TK_FIRMA_SEME_PROVA="$SEME" python mac/firma_aggiornamenti.py firma --slug tk-iscrizioni "$MANIFEST"
    export TKISCR_DATA="$WORK/dati"
    mkdir -p "$TKISCR_DATA"
    # prima la prova contraria: manifest firmato con un'altra chiave = rifiutato
    read -r _ ALTRA <<< "$(python mac/firma_aggiornamenti.py prova)"
    TK_AGGIORNAMENTI_PROVA="$ALTRA" "$PROG" --update-test "file://$MANIFEST" --no-relaunch || true
    grep -q "rifiutato" "$TKISCR_DATA/update-test.log" || {
        cat "$TKISCR_DATA/update-test.log"; echo "TEST FIRMA FALLITO: accettato con la chiave sbagliata"; exit 1; }
    TK_AGGIORNAMENTI_PROVA="$PUB" TK_DEB_PROVA_SUDO=1 "$PROG" --update-test "file://$MANIFEST" --no-relaunch
    INSTALLATA=""
    for _ in $(seq 1 180); do
        INSTALLATA="$(dpkg-query -W -f='${Version}' tk-iscrizioni 2>/dev/null || true)"
        [ "$INSTALLATA" = "99.0.0" ] && grep -q "^fine" "$TKISCR_DATA/aggiornamento.log" 2>/dev/null && break
        sleep 1
    done
    cat "$TKISCR_DATA/update-test.log" "$TKISCR_DATA/aggiornamento.log" 2>/dev/null || true
    unset TKISCR_DATA
    [ "$INSTALLATA" = "99.0.0" ] || { echo "TEST AGGIORNAMENTO FALLITO (installata: $INSTALLATA)"; exit 1; }
    sudo -n apt-get install -y -q --allow-downgrades -o DPkg::Lock::Timeout=120 "$OUT" > /dev/null 2>&1
    rm -rf "$WORK"
    echo "   aggiornamento OK (.deb 99.0.0 installato dal programma, firma sbagliata rifiutata)"
fi
# fuori da GitHub (Ubuntu di casa) il pacchetto della prova non resta installato: TK_TIENI_DEB=1 per tenerlo
if [ -z "${GITHUB_ACTIONS:-}" ] && [ "${TK_TIENI_DEB:-0}" != "1" ]; then sudo -n apt-get remove -y -q tk-iscrizioni >/dev/null 2>&1 || true; fi
echo "== Pronto $OUT"
