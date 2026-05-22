# HPC Miner — Rig Provisioner

**HPC Miner** è un sistema di provisioning e orchestrazione mining production-grade per deployment su larga scala.

Integra:
- Ubuntu Server Autoinstall (cloud-init / Subiquity)
- Provisioning USB online/offline
- Validazione API key via HashBurst (Synapta)
- Adapter layer stabile per backend mining (HPC-Cryptominer-Open-Source)
- Rilevamento hardware deterministic (GPU via sysfs)
- Architettura update-ready per migliaia di rig

---

## Architettura

```
+----------------------------+
| USB (HPCMINER)             |
|  - provision.json          |
|  - release/ (tarball)      |
|  - wheels/ (pip offline)   |
+-------------+--------------+
              |
              v
+--------------------------------------+
| Ubuntu Autoinstall (cloud-init)      |
|  - Crea utente worker                |
|  - Installa dipendenze               |
|  - Abilita hpc-miner-firstboot       |
+----------------+---------------------+
                 |
                 v
+--------------------------------------+
| First Boot (firstboot.sh)            |
|  - Hostname univoco (MAC-based)      |
|  - Legge API key da provision.json   |
|  - Verifica API key (HashBurst)      |
|  - Configura wallet                  |
+----------------+---------------------+
                 |
                 v
+--------------------------------------+
| Mining Runtime (main.py)             |
|  - Adapter → HPC-Cryptominer-OSS     |
|  - Online / Offline mode             |
|  - Gestito da systemd                |
+--------------------------------------+
```

## Struttura Repository

```
hpc-miner/
├── README.md
├── LICENSE
├── .gitignore
├── requirements.in          ← dipendenze dirette
├── requirements.lock        ← pinned + hashed (generato)
│
├── src/
│   ├── main.py
│   ├── adapter/
│   │   ├── __init__.py
│   │   └── hpc_cryptominer_adapter.py
│   ├── hardware/
│   │   ├── __init__.py
│   │   └── gpu_detector.py
│   ├── security/
│   │   ├── __init__.py
│   │   └── apikey.py
│   ├── updater/
│   │   ├── __init__.py
│   │   ├── updater.py
│   │   ├── sources.py
│   │   ├── manifest.py
│   │   └── integrity.py
│   └── utils/
│       ├── __init__.py
│       ├── http.py
│       └── shell.py
│
├── scripts/
│   ├── build_release.sh
│   ├── install_release.sh
│   ├── update.sh
│   ├── rollback.sh
│   ├── lock_requirements.sh
│   ├── verify_artifacts.sh
│   └── collect_logs.sh
│
├── deploy/
│   ├── autoinstall/
│   │   ├── user-data        ← cloud-init config
│   │   └── meta-data
│   └── systemd/
│       ├── hpc-miner.service
│       ├── hpc-miner-firstboot.service
│       ├── hpc-miner-updater.service
│       ├── hpc-miner-updater.timer
│       └── hpc-miner.target
│
├── provision/
│   ├── provision.json.example
│   ├── config.example.yaml
│   └── manifest.sha256.example
│
├── docs/
│   ├── UPDATER.md
│   ├── OFFLINE_MODE.md
│   ├── RELEASE_PROCESS.md
│   └── ADAPTER.md
│
└── .github/
    ├── release.yml
    └── workflows/
        └── ci.yml
```

## Layout Runtime sul Rig

```
/opt/hpc-miner/
├── releases/
│   ├── 1.0.0/
│   ├── 1.1.0/
│   └── 1.2.0/
└── current -> /opt/hpc-miner/releases/1.2.0   ← symlink atomico

/etc/hpc-miner/
├── config.yaml          ← configurazione mining
├── apikey.json          ← {"api_key": "..."}  chmod 600
├── wallets.json         ← override wallet (opzionale)
└── offline.flag         ← presente = modalità offline
```

## Modello API Key (HashBurst)

L'identità utente è derivata da:
- API key associata all'email dell'utente registrato
- Chiavi memorizzate nel database Synapta e sulla Blockchain HashBurst
- Validazione via: `https://api.synapta.net/verifyApiKey.php?api_key=...`

Risposta valida:
```json
{"status":"success","data":{"found":true,"message":"... is a valid api key."}}
```

Risposta non valida:
```json
{"status":"success","data":{"found":false,"message":"... is not a valid api key."}}
```

## Provision USB

La chiave USB deve avere label `HPCMINER` e la struttura:
```
/
├── provision/
│   └── provision.json    ← vedi provision/provision.json.example
└── release/
    ├── manifest.json
    ├── hpc-miner_<version>.tar.gz
    └── hpc-miner_<version>.tar.gz.sha256
```

## Operazioni Release

```bash
# 1. Genera requirements.lock (con hash)
scripts/lock_requirements.sh

# 2. Build tarball + manifest
scripts/build_release.sh 1.2.0

# 3. Verifica artifact
scripts/verify_artifacts.sh

# 4. GitHub Release (automatico via .github/release.yml)
```

## Update e Rollback

```bash
# Update automatico (online → fallback offline)
scripts/update.sh

# Solo online
scripts/update.sh online

# Solo USB offline
scripts/update.sh offline

# Rollback a versione precedente
scripts/rollback.sh 1.1.0
```

## Mining Backend Adapter

Il backend mining è astratto via adapter layer verso:

https://github.com/hashburst/HPC-Cryptominer-Open-Source

Se il repository upstream cambia, si modifica solo `src/adapter/hpc_cryptominer_adapter.py`.

## Modalità di Deployment

| Modalità | Metodo | API Key | Mining |
|---|---|---|---|
| Online | Git clone / tarball | Verifica remota | Immediato |
| Offline | USB HPCMINER | Deferred / skip | Configurable |

## Note di Sicurezza

- Solo SSH key — nessuna password su rig di produzione
- Nessuna credenziale hardcoded nel codice
- Verifica SHA256 obbligatoria per ogni artifact
- `apikey.json` e `wallets.json` con chmod 600
- Rilevamento hardware sysfs-first (deterministico)

## License

MIT
