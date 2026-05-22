#!/usr/bin/env bash
set -euo pipefail

OUT="${1:-/var/log/hpc-miner/support-bundle}"
mkdir -p "$OUT"

echo "[*] Collecting systemd logs..."
journalctl -u hpc-miner.service --no-pager > "$OUT/hpc-miner.service.log" || true
journalctl -u hpc-miner-updater.service --no-pager > "$OUT/hpc-miner-updater.service.log" || true

echo "[*] Collecting system info..."
uname -a > "$OUT/uname.txt" || true
lsb_release -a > "$OUT/lsb_release.txt" 2>/dev/null || true
ip a > "$OUT/ip_a.txt" || true
df -h > "$OUT/df_h.txt" || true

echo "[*] Done: $OUT"

