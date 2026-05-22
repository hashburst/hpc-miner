#!/usr/bin/env python3
"""
HashBurst HPC Miner Updater

BUG CORRETTI:
1. Aggiunge update_online() e update_offline() richiamati da update.sh
2. Unifica il path: tutto sotto /opt/hpc-miner/releases/ (coerente con
   rollback.sh e la struttura symlink current → releases/<version>)
3. Rimuove la classe ReleaseManifest duplicata — usa manifest.py
4. Path install script corretto: deploy/systemd/ → scripts/

Comportamento:
- Scarica manifest + tarball (online) OPPURE legge da USB (offline)
- Verifica SHA256
- Estrae in cartella versionata
- Esegue scripts/install_release.sh
- Ruota il symlink current
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import tarfile
from pathlib import Path
from typing import Optional

import requests

from .manifest import ReleaseManifest
from .sources import UpdateSources, mount_usb
from .integrity import sha256_file, verify_sha256

LOG = logging.getLogger(__name__)

# FIX: unico root coerente tra updater, rollback, e update.sh
OPT_ROOT     = Path("/opt/hpc-miner")
RELEASES_DIR = OPT_ROOT / "releases"
CURRENT_LINK = OPT_ROOT / "current"
INSTALL_SCRIPT_REL = Path("scripts/install_release.sh")

_TIMEOUT = (10, 120)  # (connect, read) — tarball può essere grande


# ── helpers ──────────────────────────────────────────────────────────────────

def _run(cmd: list[str], check: bool = True, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, text=True, capture_output=True, check=check, **kw)


def _download_file(url: str, dest: Path) -> None:
    LOG.info("Download: %s → %s", url, dest)
    with requests.get(url, stream=True, timeout=_TIMEOUT) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                f.write(chunk)


def _extract(tarball: Path, dest_dir: Path) -> None:
    dest_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tarball, "r:gz") as tf:
        tf.extractall(dest_dir)


def _install(dest_dir: Path) -> None:
    script = dest_dir / INSTALL_SCRIPT_REL
    if not script.exists():
        raise RuntimeError(f"Install script non trovato: {script}")
    _run(["chmod", "+x", str(script)])
    p = subprocess.run([str(script)], cwd=str(dest_dir), text=True)
    if p.returncode != 0:
        raise RuntimeError(f"Install script fallito (exit {p.returncode})")


def _switch_current(version_dir: Path) -> None:
    """Aggiorna il symlink current → <version_dir> atomicamente."""
    tmp = CURRENT_LINK.parent / ".current.tmp"
    tmp.unlink(missing_ok=True)
    tmp.symlink_to(version_dir)
    tmp.rename(CURRENT_LINK)
    LOG.info("current → %s", version_dir)


def _apply(manifest: ReleaseManifest, artifacts_dir: Path) -> None:
    """Verifica, estrae e installa gli artifact dal manifest."""
    RELEASES_DIR.mkdir(parents=True, exist_ok=True)

    for name, info in manifest.artifacts.items():
        tarball  = artifacts_dir / info["file"]
        sha_file = artifacts_dir / info["sha256_file"]

        if not tarball.exists() or not sha_file.exists():
            raise RuntimeError(f"Artifact mancante: {tarball} o {sha_file}")

        expected = sha_file.read_text(encoding="utf-8").split()[0].strip()
        if not verify_sha256(tarball, expected):
            actual = sha256_file(tarball)
            raise RuntimeError(f"SHA256 mismatch {tarball.name}: expected {expected}, got {actual}")

        LOG.info("SHA256 OK: %s", tarball.name)

    # Installa il primo artifact (main bundle)
    main_info = next(iter(manifest.artifacts.values()))
    tarball   = artifacts_dir / main_info["file"]
    dest_dir  = RELEASES_DIR / manifest.version

    if dest_dir.exists():
        shutil.rmtree(dest_dir)

    _extract(tarball, dest_dir)
    _install(dest_dir)
    _switch_current(dest_dir)
    LOG.info("Versione %s installata", manifest.version)


# ── API pubblica chiamata da update.sh ────────────────────────────────────────

def update_online(sources: UpdateSources) -> str:
    """
    Scarica manifest e tarball da sources.base_url, installa la release.
    Restituisce la versione installata.
    """
    import tempfile
    with tempfile.TemporaryDirectory(prefix="hpcminer-update-") as tmp_str:
        tmp = Path(tmp_str)

        manifest_url = f"{sources.base_url}/manifest.json"
        manifest_path = tmp / "manifest.json"
        _download_file(manifest_url, manifest_path)

        manifest = ReleaseManifest.load(manifest_path)
        LOG.info("Manifest scaricato: versione %s", manifest.version)

        for name, info in manifest.artifacts.items():
            _download_file(f"{sources.base_url}/{info['file']}",      tmp / info["file"])
            _download_file(f"{sources.base_url}/{info['sha256_file']}", tmp / info["sha256_file"])

        _apply(manifest, tmp)
        return manifest.version


def update_offline(sources: UpdateSources) -> str:
    """
    Legge manifest e tarball dal dispositivo USB (label HPCMINER).
    Restituisce la versione installata.
    """
    mount_point = sources.usb_mount
    if not mount_usb(sources.usb_label, mount_point):
        raise RuntimeError(f"USB '{sources.usb_label}' non trovata o non montabile")

    artifacts_dir = mount_point / "release"
    manifest_path = artifacts_dir / "manifest.json"

    if not manifest_path.exists():
        raise RuntimeError(f"manifest.json non trovato in {artifacts_dir}")

    manifest = ReleaseManifest.load(manifest_path)
    LOG.info("Manifest USB: versione %s", manifest.version)

    _apply(manifest, artifacts_dir)
    return manifest.version


# ── CLI standalone ────────────────────────────────────────────────────────────

def main(manifest_path: str, artifacts_dir: str) -> None:
    """Entry point per uso diretto (test/debug)."""
    manifest = ReleaseManifest.load(Path(manifest_path))
    _apply(manifest, Path(artifacts_dir))


if __name__ == "__main__":
    import argparse
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest",      required=True)
    ap.add_argument("--artifacts-dir", required=True)
    args = ap.parse_args()
    main(args.manifest, args.artifacts_dir)
