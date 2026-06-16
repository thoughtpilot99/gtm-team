"""Example real SignalSource.

Template for a real intent source. The only contract is to return Signal objects
whose bucket is one of job, social, company, funding. Map your vendor's fields to
those, copy this, and point run.py at it. The team never learns the vendor name.
"""

from __future__ import annotations

import os
from typing import List

from core.adapters import SignalSource
from core.models import Signal


class HttpSignalSource(SignalSource):
    """Pull from an HTTP endpoint returning records like:
        { "company": "...", "type": "job|social|company|funding",
          "detail": "...", "email": "..." }
    """

    def __init__(self, base_url: str = "", api_key_env: str = "SIGNALS_API_KEY",
                 since: str = "24h"):
        self.base_url = base_url or os.getenv("SIGNALS_BASE_URL", "")
        self.api_key = os.getenv(api_key_env, "")
        self.since = since

    def fetch(self) -> List[Signal]:
        if not self.base_url or not self.api_key:
            raise RuntimeError("HttpSignalSource needs SIGNALS_BASE_URL and an API key")
        import requests
        resp = requests.get(
            self.base_url, params={"since": self.since},
            headers={"Authorization": f"Bearer {self.api_key}"}, timeout=30)
        resp.raise_for_status()
        return [Signal(account=r["company"], bucket=r["type"], summary=r["detail"],
                       contact=r.get("email"), source="http") for r in resp.json()]
