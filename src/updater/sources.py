from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import os

@dataclass
class UpdateSources:
    """
    Update sources are pinned.
    - Online: base_url (HTTP)
    - Offline: USB mount (LABEL=HPCMINER)
    """
    base_url: str = "https://archive.hashburst.io/releases/hpc-miner"
    usb_label: str = "HPCMINER"
    usb_mount: Path = Path("/mnt")

def find_usb_device_by_label(label: str) -> Optional[Path]:
    """
    Return /dev/disk/by-label/<label> if present.
    """
    p = Path("/dev/disk/by-label") / label
    return p if p.exists() else None

def mount_usb(label: str, mount_point: Path) -> bool:
    """
    Attempt to mount USB device by label to mount_point.
    Returns True if mounted or already mounted.
    """
    mount_point.mkdir(parents=True, exist_ok=True)
    dev = find_usb_device_by_label(label)
    if dev is None:
        return False

    # If already mounted, return True
    with open("/proc/mounts", "r") as f:
        if any(str(mount_point) in line and label in line for line in f):
            return True

    rc = os.system(f"mount {dev} {mount_point} >/dev/null 2>&1")
    return rc == 0

