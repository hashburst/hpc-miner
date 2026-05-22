import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any

@dataclass
class ReleaseManifest:
    version: str
    artifacts: Dict[str, Dict[str, Any]]

    @staticmethod
    def load(path: Path) -> "ReleaseManifest":
        data = json.loads(path.read_text())
        return ReleaseManifest(
            version=data["version"],
            artifacts=data["artifacts"]
        )

