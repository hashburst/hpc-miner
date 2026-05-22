#!/usr/bin/env bash
# rollback.sh — ripristina una versione precedente del miner
# BUG CORRETTO: path /opt/hpc-miner/releases/ (era /opt/hpc-miner/releases/
# ma updater.py usava /var/lib/hpc-miner/versions/ — ora tutto coerente
# su /opt/hpc-miner/releases/)

set -euo pipefail

VERSION="${1:-}"
if [ -z "$VERSION" ]; then
  echo "Uso: rollback.sh <version>"
  echo ""
  echo "Versioni disponibili:"
  ls /opt/hpc-miner/releases/ 2>/dev/null || echo "  (nessuna)"
  exit 1
fi

ROOT="/opt/hpc-miner"
TARGET="$ROOT/releases/$VERSION"

if [ ! -d "$TARGET" ]; then
  echo "Errore: release non trovata: $TARGET"
  echo ""
  echo "Versioni disponibili:"
  ls "$ROOT/releases/" 2>/dev/null || echo "  (nessuna)"
  exit 2
fi

echo "Ripristino versione $VERSION..."

# Aggiorna symlink atomicamente
TMP="$ROOT/.current.tmp"
ln -sfn "$TARGET" "$TMP"
mv -T "$TMP" "$ROOT/current"

systemctl restart hpc-miner.service || true
echo "Rollback a $VERSION completato"
echo "Symlink: $(readlink -f $ROOT/current)"
