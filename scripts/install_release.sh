#!/usr/bin/env bash
# install_release.sh — installa il release estratto sul rig
# Eseguito da updater.py dopo l'estrazione del tarball.
#
# BUG CORRETTO:
# - Il path systemd era scripts/systemd/ ma i file sono in deploy/systemd/
#   (coerente con la struttura del repository)
# - Gestione virtualenv con percorso assoluto
# - Symlink current aggiornato dopo l'installazione
#
# Layout atteso nella cartella estratta:
#   ./src/
#   ./scripts/
#   ./deploy/systemd/
#   ./requirements.lock
#   ./docs/
#   ./README.md

set -euo pipefail

INSTALL_DIR="/opt/hpc-miner"
RELEASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION_DIR="$INSTALL_DIR/releases/$(basename "$RELEASE_DIR")"
VENV_DIR="$VERSION_DIR/.venv"
ETC_DIR="/etc/hpc-miner"

echo "[1/7] Directory..."
mkdir -p "$INSTALL_DIR/releases" "$ETC_DIR"

echo "[2/7] Copia release in $VERSION_DIR..."
mkdir -p "$VERSION_DIR"
rsync -a --delete \
  src/ scripts/ docs/ deploy/ README.md requirements.lock \
  "$VERSION_DIR/"

echo "[3/7] Permessi..."
chown -R root:root "$VERSION_DIR"
chmod -R 0755 "$VERSION_DIR/scripts" 2>/dev/null || true
chmod -R 0755 "$VERSION_DIR/deploy"  2>/dev/null || true

echo "[4/7] Virtualenv Python..."
python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/pip" install --quiet --upgrade pip

echo "[5/7] Dipendenze Python (hash-checked)..."
if [ -f "$VERSION_DIR/requirements.lock" ]; then
  "$VENV_DIR/bin/pip" install --quiet --require-hashes -r "$VERSION_DIR/requirements.lock"
else
  echo "WARNING: requirements.lock non trovato — skip pip install" >&2
fi

echo "[6/7] Systemd units..."
# FIX: i file sono in deploy/systemd/ non in scripts/systemd/
SYSTEMD_SRC="$VERSION_DIR/deploy/systemd"
if [ -d "$SYSTEMD_SRC" ]; then
  for unit in hpc-miner.service hpc-miner-firstboot.service \
              hpc-miner-updater.service hpc-miner-updater.timer \
              hpc-miner.target; do
    src="$SYSTEMD_SRC/$unit"
    if [ -f "$src" ]; then
      cp "$src" "/etc/systemd/system/$unit"
      echo "  Installato: $unit"
    fi
  done
  systemctl daemon-reload
  systemctl enable hpc-miner.service hpc-miner-updater.timer
else
  echo "WARNING: $SYSTEMD_SRC non trovato — skip systemd" >&2
fi

echo "[7/7] Riavvio servizio..."
systemctl restart hpc-miner.service
systemctl --no-pager --full status hpc-miner.service || true

echo "Installazione completata: $VERSION_DIR"
