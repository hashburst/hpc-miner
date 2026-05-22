#!/usr/bin/env bash
# update.sh — avvia l'updater online o offline
# BUG CORRETTO: il Python e l'updater vengono cercati in current/
# che ora punta correttamente a /opt/hpc-miner/releases/<version>

set -euo pipefail

ROOT="/opt/hpc-miner"
PY="$ROOT/current/.venv/bin/python"
MODE="${1:-auto}"

if [ ! -x "$PY" ]; then
  echo "Python venv non trovato: $PY" >&2
  echo "Il sistema potrebbe non essere ancora installato. Esegui prima install_release.sh." >&2
  exit 1
fi

run_updater() {
  local func="$1"
  "$PY" -c "
import logging, sys
logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
sys.path.insert(0, '$ROOT/current/src')
from updater.updater import ${func}
from updater.sources import UpdateSources
version = ${func}(UpdateSources())
print('Aggiornato alla versione:', version)
"
}

case "$MODE" in
  online)
    run_updater "update_online"
    ;;
  offline)
    run_updater "update_offline"
    ;;
  auto)
    set +e
    run_updater "update_online"
    RC=$?
    set -e
    if [ "$RC" -ne 0 ]; then
      echo "Update online fallito, tentativo offline..."
      run_updater "update_offline"
    fi
    ;;
  *)
    echo "Modalità non valida: $MODE (valori: online | offline | auto)"
    exit 1
    ;;
esac
