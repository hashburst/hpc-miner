# Offline Mode

Offline mode is intended for rigs without Internet access.

## Behavior

- API key verification cannot be performed online.
- The rig can run in **deferred mode**:
  - It collects the API key locally
  - It stores validation attempts in a local log
  - It starts mining only if policy allows it (configurable)

## Provisioning via USB

The USB drive labeled `HPCMINER` may contain:

- `provision/provision.json`
- `release/manifest.json` and `hpc-miner-<version>.tar.gz`
- `gpu_database.json`
- `miners/` binaries
- `wheels/` Python wheels for offline pip installs

## Recommended Policy

- Allow mining in offline mode only for trusted environments
- Enable strict integrity checks for USB artifacts

