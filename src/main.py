#!/usr/bin/env python3
"""
HPC Miner — Entry point principale.

Flusso:
  1. Legge config.yaml e apikey.json
  2. Verifica API key (con supporto offline)
  3. Rileva GPU/CPU
  4. Avvia l'adapter mining
"""

import json
import logging
import sys
from pathlib import Path

import yaml

from hardware.gpu_detector import GPUDetector
from security.apikey import verify_apikey
from adapter.hpc_cryptominer_adapter import HPCCryptominerAdapter

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

LOG = logging.getLogger("hpc-miner")

CONFIG_PATH  = Path("/etc/hpc-miner/config.yaml")
APIKEY_PATH  = Path("/etc/hpc-miner/apikey.json")
WALLETS_PATH = Path("/etc/hpc-miner/wallets.json")


def main() -> int:
    LOG.info("HPC Miner avvio...")

    # 1. Config
    if not CONFIG_PATH.exists():
        LOG.error("config.yaml non trovato: %s", CONFIG_PATH)
        return 1

    with open(CONFIG_PATH) as f:
        config = yaml.safe_load(f)

    # 2. Wallet override (da provisioning USB)
    if WALLETS_PATH.exists():
        with open(WALLETS_PATH) as f:
            wallets_override = json.load(f)
        config.setdefault("wallets", {}).update(wallets_override)
        LOG.info("Wallet override applicato da %s", WALLETS_PATH)

    # 3. API key
    if APIKEY_PATH.exists():
        with open(APIKEY_PATH) as f:
            api_key = json.load(f).get("api_key")
        if api_key:
            LOG.info("Verifica API key...")
            if not verify_apikey(api_key):
                LOG.error("API key non valida. Uscita.")
                return 2
            LOG.info("API key verificata")
        else:
            LOG.warning("apikey.json esiste ma api_key è vuota — skip verifica")
    else:
        LOG.warning("apikey.json non trovato in %s — skip verifica", APIKEY_PATH)

    # 4. Hardware detection
    LOG.info("Rilevamento GPU...")
    gpus = GPUDetector().detect_all()
    LOG.info("GPU rilevate: %d", len(gpus))
    for gpu in gpus:
        LOG.info("  [%s] %s — driver: %s", gpu.get("pci_addr"), gpu.get("model"), gpu.get("driver"))

    # 5. Avvio miner
    miner = HPCCryptominerAdapter(config, gpus)
    try:
        miner.start()
    except RuntimeError as e:
        LOG.error("Errore avvio miner: %s", e)
        return 3
    except KeyboardInterrupt:
        LOG.info("Interruzione ricevuta")
        miner.stop()

    return 0


if __name__ == "__main__":
    sys.exit(main())
