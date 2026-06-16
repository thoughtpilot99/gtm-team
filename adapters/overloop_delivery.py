"""Example real Delivery via Overloop AI.

Overloop AI runs the actual sending and the multi-step follow-up across email and
LinkedIn. A seat decides who and writes the first touch; this adapter enrols it
into the right Overloop sequence so the cadence runs on its own. Illustrative
template: map it to your workspace. Always honor dry_run.
"""

from __future__ import annotations

import os
from typing import Optional

from core.adapters import Delivery
from core.models import Draft


class OverloopDelivery(Delivery):
    def __init__(self, api_key_env: str = "OVERLOOP_API_KEY"):
        self.api_key = os.getenv(api_key_env, "")
        self.base_url = os.getenv("OVERLOOP_BASE_URL", "https://api.overloop.com/v1")
        # map your play / sequence names to Overloop sequence ids
        self.sequence_ids = {
            "first_touch": os.getenv("OVERLOOP_SEQ_FIRST_TOUCH", ""),
            "follow_up": os.getenv("OVERLOOP_SEQ_FOLLOW_UP", ""),
            "no_show_recovery": os.getenv("OVERLOOP_SEQ_NO_SHOW", ""),
        }

    def send(self, draft: Draft, dry_run: bool = True, sequence: Optional[str] = None) -> str:
        if dry_run:
            print(f"    [DRY-RUN -> Overloop:{sequence}] {draft.account}: {draft.subject}")
            return "dry-run"
        if not self.api_key:
            raise RuntimeError("OverloopDelivery needs OVERLOOP_API_KEY")
        seq_id = self.sequence_ids.get(sequence or "first_touch", "")
        import requests
        resp = requests.post(
            f"{self.base_url}/sequences/{seq_id}/enroll",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={"to": draft.account,
                  "first_touch": {"subject": draft.subject, "body": draft.body},
                  "meta": {"play": draft.play, "trigger": draft.trigger}},
            timeout=30)
        resp.raise_for_status()
        return resp.json().get("id", "enrolled")
