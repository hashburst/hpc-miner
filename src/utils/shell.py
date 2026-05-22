import subprocess
from typing import List, Tuple, Optional

def run(cmd: List[str], timeout: Optional[int] = None) -> Tuple[int, str, str]:
    """
    Run a command and capture stdout/stderr.

    Returns: (returncode, stdout, stderr)
    """
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout, p.stderr

