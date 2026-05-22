# Mining Adapter (HPC-Cryptominer-Open-Source)

This project integrates the mining backend via an adapter layer.

Upstream dependency:
https://github.com/hashburst/HPC-Cryptominer-Open-Source/tree/main

## Why an Adapter?

- To isolate upstream breaking changes
- To keep rig provisioning stable
- To allow multiple mining backends in the future

## Adapter Responsibilities

- Map `hpc-miner` config to upstream config
- Start/stop/status lifecycle
- Standardize logs for systemd/journald
- Provide safe fallbacks when upstream is missing

## Logging

All adapter logs must go to stdout/stderr so systemd captures them.

