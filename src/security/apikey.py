"""
apikey.py — Verifica API key contro il backend HashBurst (Synapta).

BUG CORRETTI:
- Aggiunto retry con backoff (3 tentativi)
- Logging esplicito degli errori invece di bare except
- Supporto offline: se il flag /etc/hpc-miner/offline.flag esiste,
  la verifica viene saltata con avviso invece di bloccare il rig
- Timeout separato per connect vs read
"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

LOG = logging.getLogger(__name__)

VERIFY_URL    = "https://api.synapta.net/verifyApiKey.php"
OFFLINE_FLAG  = Path("/etc/hpc-miner/offline.flag")

_MAX_RETRIES  = 3
_BACKOFF      = 1.5   # secondi
_TIMEOUT      = (5, 10)  # (connect, read)


def _build_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=_MAX_RETRIES,
        backoff_factor=_BACKOFF,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def verify_apikey(api_key: str) -> bool:
    """
    Verifica l'API key contro il backend HashBurst.

    Returns:
        True  → chiave valida
        False → chiave non valida O errore di rete

    In modalità offline (flag file presente) restituisce True con warning
    per non bloccare il rig in ambienti senza connessione.
    """
    if not api_key or not api_key.strip():
        LOG.error("API key vuota o mancante")
        return False

    # Modalità offline — skip della verifica
    if OFFLINE_FLAG.exists():
        LOG.warning("Modalità offline: verifica API key saltata")
        return True

    session = _build_session()
    last_exc: Optional[Exception] = None

    for attempt in range(1, _MAX_RETRIES + 1):
        try:
            r = session.get(
                VERIFY_URL,
                params={"api_key": api_key},
                timeout=_TIMEOUT,
            )
            r.raise_for_status()
            data = r.json()
            found = data.get("data", {}).get("found", False) is True
            if found:
                LOG.info("API key verificata con successo")
            else:
                LOG.warning("API key non valida: %s", data.get("data", {}).get("message", ""))
            return found

        except requests.exceptions.ConnectionError as e:
            LOG.warning("Tentativo %d/%d: errore connessione: %s", attempt, _MAX_RETRIES, e)
            last_exc = e
        except requests.exceptions.Timeout as e:
            LOG.warning("Tentativo %d/%d: timeout: %s", attempt, _MAX_RETRIES, e)
            last_exc = e
        except requests.exceptions.HTTPError as e:
            LOG.error("Errore HTTP: %s", e)
            return False
        except Exception as e:
            LOG.error("Errore imprevisto nella verifica API key: %s", e)
            return False

        if attempt < _MAX_RETRIES:
            time.sleep(_BACKOFF * attempt)

    LOG.error("Verifica API key fallita dopo %d tentativi: %s", _MAX_RETRIES, last_exc)
    return False
