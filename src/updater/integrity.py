import hashlib
from pathlib import Path

def sha256_file(path: Path) -> str:
    """
    Compute SHA256 hash of a file.
    """
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def verify_sha256(path: Path, expected_hex: str) -> bool:
    """
    Verify a file matches an expected SHA256 hex digest.
    """
    return sha256_file(path).lower() == expected_hex.lower()

