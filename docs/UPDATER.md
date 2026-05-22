# Updater System (Online/Offline)

This repository includes a production updater designed for large-scale rig fleets.

## Core Principles

- **Immutable releases**: each release is packaged into a `.tar.gz` bundle.
- **Pinned sources**: update sources are fixed by config.
- **Integrity checks**: every downloaded or USB-provided artifact is verified using SHA256.
- **Atomic deployment**: releases are installed into versioned directories and switched via symlink.
- **Rollback**: previous release can be re-activated instantly.

## Release Layout on Rig

/opt/hpc-miner/
releases/
1.2.0/
1.2.1/
current -> /opt/hpc-miner/releases/1.2.1


## Online Update

- Rig downloads:
  - `manifest.json`
  - `manifest.sha256`
  - `hpc-miner-<version>.tar.gz`
- Validates SHA256 against `manifest.sha256`
- Installs into `/opt/hpc-miner/releases/<version>`
- Switches symlink `current`

## Offline Update (USB)

If a USB drive labeled `HPCMINER` is inserted, updater can read:

/mnt/release/manifest.json
/mnt/release/manifest.sha256
/mnt/release/hpc-miner-<version>.tar.gz

## systemd Automation

A timer can run updates periodically (recommended on large fleets):
- Randomized delays to avoid update storms
- Graceful restart after successful install
- No update if rig is offline and USB is not present

systemctl enable --now hpc-miner-updater.timer

## Rollback

sudo /opt/hpc-miner/scripts/rollback.sh <previous_version>


