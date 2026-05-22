"""
http.py — Utility HTTP con retry e timeout standard.
Usato da moduli che devono fare richieste verso HashBurst.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

LOG = logging.getLogger(__name__)

_DEFAULT_TIMEOUT = (5, 30)
_DEFAULT_RETRIES = 3


def build_session(
    retries: int = _DEFAULT_RETRIES,
    backoff: float = 1.0,
    timeout: tuple = _DEFAULT_TIMEOUT,
) -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=retries,
        backoff_factor=backoff,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST"],
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.mount("http://",  HTTPAdapter(max_retries=retry))
    return session


def get_json(
    url: str,
    params: Optional[Dict[str, Any]] = None,
    timeout: tuple = _DEFAULT_TIMEOUT,
) -> Any:
    """GET con retry automatico, restituisce il JSON parsato."""
    session = build_session()
    r = session.get(url, params=params, timeout=timeout)
    r.raise_for_status()
    return r.json()
