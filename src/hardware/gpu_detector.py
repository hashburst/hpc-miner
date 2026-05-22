#!/usr/bin/env python3
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

LOG = logging.getLogger(__name__)

VENDOR_MAP = {
    "10de": "nvidia",
    "1002": "amd",
    "8086": "intel",
}

PCI_DEVICES = Path("/sys/bus/pci/devices")

def _read_hex(path: Path) -> Optional[str]:
    try:
        v = path.read_text().strip().lower()
        # sysfs uses 0x10de
        if v.startswith("0x"):
            v = v[2:]
        if re.fullmatch(r"[0-9a-f]{4}", v):
            return v
        return None
    except Exception:
        return None

def _safe_run(cmd: List[str], timeout: int = 5) -> Tuple[int, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "").strip()
    except Exception:
        return 1, ""

def _pci_driver_name(devpath: Path) -> Optional[str]:
    try:
        link = devpath / "driver"
        if link.exists():
            return link.resolve().name
    except Exception:
        pass
    return None

def _lspci_name(pci_addr: str) -> Optional[str]:
    # Best-effort human name
    rc, out = _safe_run(["lspci", "-s", pci_addr, "-mm"])
    if rc != 0 or not out:
        return None
    # Example: 65:00.0 "VGA compatible controller" "NVIDIA Corporation" "GP106 [GeForce GTX 1060 6GB]" -rA1 ...
    # Parse quoted fields
    fields = re.findall(r"\"([^\"]+)\"", out)
    if len(fields) >= 4:
        return fields[3]
    return None

def _is_gpu_class(devpath: Path) -> bool:
    # class is 0x030000 VGA, 0x030200 3D controller, etc.
    cls = _read_hex(devpath / "class")
    if not cls:
        return False
    # cls is 6 hex chars (e.g. 030000). sysfs gives 0x030000; we strip 0x.
    if re.fullmatch(r"[0-9a-f]{6}", cls):
        return cls.startswith("03")
    return False

@dataclass
class GPUInfo:
    pci_addr: str
    vendor_id: str
    device_id: str
    device_key: str
    vendor: str
    model: str
    driver: str
    subsystem_vendor_id: Optional[str] = None
    subsystem_device_id: Optional[str] = None
    # Optional extras
    iommu_group: Optional[str] = None

class GPUDetector:
    """
    Production-grade GPU detector:
    - sysfs-first IDs (authoritative)
    - lspci only for human-readable model
    - stable keys and robust dedup by pci_addr
    """

    def detect_all(self) -> List[Dict]:
        gpus: List[GPUInfo] = []

        if not PCI_DEVICES.exists():
            return []

        for dev in PCI_DEVICES.iterdir():
            pci_addr = dev.name  # e.g. 0000:65:00.0
            if not re.fullmatch(r"[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-9a-f]", pci_addr):
                continue
            if not _is_gpu_class(dev):
                continue

            vid = _read_hex(dev / "vendor")
            did = _read_hex(dev / "device")
            if not vid or not did:
                continue

            vendor = VENDOR_MAP.get(vid, "unknown")
            model = _lspci_name(pci_addr) or "Unknown GPU"

            driver = _pci_driver_name(dev) or "unknown"

            svid = _read_hex(dev / "subsystem_vendor")
            sdid = _read_hex(dev / "subsystem_device")

            iommu_group = None
            try:
                ig = dev / "iommu_group"
                if ig.exists():
                    iommu_group = ig.resolve().name
            except Exception:
                pass

            gpus.append(
                GPUInfo(
                    pci_addr=pci_addr,
                    vendor_id=vid,
                    device_id=did,
                    device_key=f"{vid}:{did}",
                    vendor=vendor,
                    model=model,
                    driver=driver,
                    subsystem_vendor_id=svid,
                    subsystem_device_id=sdid,
                    iommu_group=iommu_group,
                )
            )

        # Dedup by pci_addr (sysfs already unique); still guard:
        uniq: Dict[str, GPUInfo] = {}
        for g in gpus:
            uniq[g.pci_addr] = g

        # Stable ordering (by pci addr)
        ordered = [asdict(uniq[k]) for k in sorted(uniq.keys())]
        return ordered

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(json.dumps(GPUDetector().detect_all(), indent=2))

