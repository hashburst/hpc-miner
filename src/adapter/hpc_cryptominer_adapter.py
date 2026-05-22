"""
Adapter layer for HPC-Cryptominer-Open-Source.

This module must be the ONLY place that imports the upstream dependency.
If upstream changes, update this adapter only.

Upstream:
https://github.com/hashburst/HPC-Cryptominer-Open-Source/tree/main
"""

from typing import List, Dict, Optional
import os
import json
import time

class HPCCryptominerAdapter:
    def __init__(self, config: Dict, gpus: List[Dict]):
        self.config = config
        self.gpus = gpus
        self.backend = None

    def _build_upstream_config(self) -> Dict:
        """
        Translate hpc-miner config.yaml into upstream config structure.

        Keep this mapping minimal and stable.
        """
        mining_cfg = self.config.get("mining", {})
        mode = mining_cfg.get("mode", "auto")

        # Example normalized config for upstream
        upstream = {
            "mode": mode,
            "intensity": mining_cfg.get("intensity", "adaptive"),
            "pools": mining_cfg.get("pools", {}),
            "wallets": self.config.get("wallets", {}),
            "hardware": {
                "gpus": self.gpus
            }
        }
        return upstream

    def start(self) -> None:
        upstream_cfg = self._build_upstream_config()

        # The upstream might expose different module paths.
        # We try a few import strategies to be resilient.
        backend_cls = self._load_backend_class()
        if backend_cls is None:
            raise RuntimeError("HPC-Cryptominer backend not available. Check installation.")

        print("[adapter] Starting upstream miner backend...")
        self.backend = backend_cls(config=upstream_cfg)
        self.backend.start()

    def stop(self) -> None:
        if self.backend and hasattr(self.backend, "stop"):
            print("[adapter] Stopping backend...")
            self.backend.stop()

    def status(self) -> str:
        if self.backend and hasattr(self.backend, "status"):
            return str(self.backend.status())
        return "unknown"

    def _load_backend_class(self):
        """
        Attempt to import the upstream backend class using multiple known patterns.

        Adjust this function if upstream changes their module/class names.
        """
        candidates = [
            ("hpc_cryptominer", "HPCCryptominer"),
            ("hpc_cryptominer.core", "HPCCryptominer"),
            ("miner", "HPCCryptominer"),
        ]

        for module_name, class_name in candidates:
            try:
                mod = __import__(module_name, fromlist=[class_name])
                cls = getattr(mod, class_name, None)
                if cls is not None:
                    print(f"[adapter] Loaded upstream backend: {module_name}.{class_name}")
                    return cls
            except Exception:
                continue

        return None

