#!/usr/bin/env bash
set -euo pipefail

# Generate requirements.lock with hashes for strong pinning.
# Input: requirements.in (or requirements.txt)
# Output: requirements.lock

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IN_FILE="${ROOT_DIR}/requirements.in"
OUT_FILE="${ROOT_DIR}/requirements.lock"

if [[ ! -f "${IN_FILE}" ]]; then
  echo "Missing requirements.in at ${IN_FILE}"
  exit 1
fi

python3 -m venv /tmp/hpcminer-lock-venv
/tmp/hpcminer-lock-venv/bin/pip install --upgrade pip pip-tools

# Compile with hashes
/tmp/hpcminer-lock-venv/bin/pip-compile \
  --generate-hashes \
  --allow-unsafe \
  -o "${OUT_FILE}" \
  "${IN_FILE}"

rm -rf /tmp/hpcminer-lock-venv
echo "Wrote ${OUT_FILE}"

