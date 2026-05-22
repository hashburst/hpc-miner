#!/usr/bin/env bash
# firstboot.sh — eseguito una sola volta al primo avvio del rig
# BUG CORRETTO: la API key viene letta direttamente da provision.json
# (non derivata via sha1sum dall'email — quella era una derivazione locale
# non coerente con il sistema di validazione HashBurst)

set -euo pipefail

MARKER="/var/lib/hpc-miner/firstboot.done"
[ -f "$MARKER" ] && exit 0

mkdir -p /etc/hpc-miner /var/lib/hpc-miner

# Monta USB con label HPCMINER se presente
if blkid | grep -q 'LABEL="HPCMINER"'; then
  mount /dev/disk/by-label/HPCMINER /mnt || true
fi

PROVISION="/mnt/provision/provision.json"

if [ -f "$PROVISION" ]; then
  # FIX: legge apikey direttamente da provision.json
  # Il campo può chiamarsi "apikey" o "api_key" — gestiamo entrambi
  APIKEY=$(jq -r '.apikey // .api_key // empty' "$PROVISION")

  if [ -n "$APIKEY" ]; then
    printf '{"api_key":"%s"}\n' "$APIKEY" > /etc/hpc-miner/apikey.json
    chmod 600 /etc/hpc-miner/apikey.json
    echo "[firstboot] API key salvata in /etc/hpc-miner/apikey.json"
  else
    echo "[firstboot] WARNING: nessuna api_key trovata in provision.json" >&2
  fi

  # Offline mode flag
  OFFLINE=$(jq -r '.offline_mode // false' "$PROVISION")
  if [ "$OFFLINE" = "true" ]; then
    echo "[firstboot] Modalità offline abilitata"
    touch /etc/hpc-miner/offline.flag
  fi

  # Wallet override
  if jq -e '.wallets_override' "$PROVISION" > /dev/null 2>&1; then
    jq '.wallets_override' "$PROVISION" > /etc/hpc-miner/wallets.json
    chmod 600 /etc/hpc-miner/wallets.json
    echo "[firstboot] Wallet configurati"
  fi
else
  echo "[firstboot] provision.json non trovato — skip USB provisioning" >&2
fi

# Hostname univoco basato su MAC address (stabile tra reboot)
MAC=$(ip link show | awk '/ether/{print $2; exit}' | tr -d ':' | head -c 8)
if [ -n "$MAC" ]; then
  NEW_HOSTNAME="hpcminer-${MAC}"
  hostnamectl set-hostname "$NEW_HOSTNAME" || true
  echo "[firstboot] Hostname: $NEW_HOSTNAME"
fi

touch "$MARKER"
echo "[firstboot] Completato"
