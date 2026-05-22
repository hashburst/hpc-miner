#!/usr/bin/env bash
# verify_artifacts.sh — verifica SHA256 di tutti gli artifact in dist/
# Usato dopo build_release.sh per controllo di integrità prima del deploy.

set -euo pipefail

DIST_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../dist" && pwd)"

if [ ! -d "$DIST_DIR" ]; then
  echo "Errore: dist/ non trovato. Esegui prima scripts/build_release.sh <version>"
  exit 1
fi

echo "Verifica artifact in $DIST_DIR..."
ERRORS=0

for SHA_FILE in "$DIST_DIR"/*.sha256; do
  [ -f "$SHA_FILE" ] || continue
  TARBALL="${SHA_FILE%.sha256}"
  if [ ! -f "$TARBALL" ]; then
    echo "  MANCANTE: $TARBALL"
    ERRORS=$((ERRORS + 1))
    continue
  fi
  if sha256sum --check --status "$SHA_FILE"; then
    echo "  OK: $(basename "$TARBALL")"
  else
    echo "  FAIL: $(basename "$TARBALL") — SHA256 non corrisponde!"
    ERRORS=$((ERRORS + 1))
  fi
done

if [ "$ERRORS" -gt 0 ]; then
  echo ""
  echo "Errori: $ERRORS. Verifica fallita."
  exit 1
fi

echo "Tutti gli artifact verificati con successo."
