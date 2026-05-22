#!/usr/bin/env bash
set -euo pipefail

# Build a signed, pinned release bundle for HashBurst HPC Miner.
# Output:
#   dist/
#     hpc-miner_<version>.tar.gz
#     hpc-miner_<version>.tar.gz.sha256
#     manifest.json

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIST_DIR="${ROOT_DIR}/dist"
VERSION="${1:-}"

if [[ -z "${VERSION}" ]]; then
  echo "Usage: $0 <version>  (example: $0 1.2.3)"
  exit 1
fi

mkdir -p "${DIST_DIR}"

BUNDLE_NAME="hpc-miner_${VERSION}"
TARBALL="${DIST_DIR}/${BUNDLE_NAME}.tar.gz"
SHA_FILE="${TARBALL}.sha256"
MANIFEST="${DIST_DIR}/manifest.json"

echo "[1/5] Cleaning dist workspace..."
rm -f "${TARBALL}" "${SHA_FILE}" "${MANIFEST}"

echo "[2/5] Creating tarball..."
# Include only what the rig needs at runtime
tar -C "${ROOT_DIR}" \
  --exclude ".git" \
  --exclude "dist" \
  --exclude ".github" \
  --exclude "docs/dev" \
  -czf "${TARBALL}" \
  src scripts requirements.lock README.md docs

echo "[3/5] Computing SHA256..."
sha256sum "$(basename "${TARBALL}")" > "${SHA_FILE}" 2>/dev/null || (
  cd "${DIST_DIR}" && sha256sum "$(basename "${TARBALL}")" > "$(basename "${SHA_FILE}")"
)

# Ensure sha file is generated correctly (portable)
cd "${DIST_DIR}"
sha256sum "$(basename "${TARBALL}")" > "$(basename "${SHA_FILE}")"

echo "[4/5] Writing manifest.json..."
cat > "${MANIFEST}" <<EOF
{
  "name": "hpc-miner",
  "version": "${VERSION}",
  "artifacts": [
    {
      "file": "$(basename "${TARBALL}")",
      "sha256_file": "$(basename "${SHA_FILE}")"
    }
  ]
}
EOF

echo "[5/5] Done."
echo "Artifacts:"
echo "  - ${TARBALL}"
echo "  - ${SHA_FILE}"
echo "  - ${MANIFEST}"

