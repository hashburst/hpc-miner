# Recommended Release Process (Fleet Updates)

This document describes a recommended release workflow to update thousands of rigs safely.

## 1. Versioning

Use Semantic Versioning:
- MAJOR.MINOR.PATCH

Example:
- 1.2.0

## 2. Build Release Bundle

Create a tarball containing the repo content required on rigs:

- src/
- scripts/
- requirements.txt
- deploy/systemd/

Example output:
- hpc-miner-1.2.0.tar.gz

## 3. Generate Manifest

Manifest includes:
- version
- sha256 of tarball
- optional additional artifacts (gpu_database, miners, etc.)

Ship:
- manifest.json
- manifest.sha256

## 4. Staging Ring Deployment

Do NOT update all rigs at once.

Recommended rings:
- Ring 0: 10 rigs (canaries)
- Ring 1: 1%
- Ring 2: 10%
- Ring 3: 100%

## 5. Randomized Scheduling

Use the updater timer with jitter:
- avoids download storms
- reduces API pressure

## 6. Observability

Collect logs:
- updater logs
- miner logs
- hardware detection logs

## 7. Rollback Strategy

Always keep at least 1 previous version installed.
Rollback should be 1 command:
- switch symlink back
- restart service

