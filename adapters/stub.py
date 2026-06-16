"""Stub adapters: hard-coded fake data so the whole team runs on day one.

Reads the sample files in data/. Delivery just prints and honors dry_run. Swap
each one for a real adapter when you go live.
"""

from __future__ import annotations

import json
import os
from typing import List, Optional

from core.adapters import SignalSource, Delivery, CalendarSource
from core.models import Signal, Draft, Call, NoShow


def _load(path: str, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    return default


class StubSignals(SignalSource):
    def __init__(self, path: str = "data/sample_signals.json"):
        self.path = path

    def fetch(self) -> List[Signal]:
        return [Signal(**row) for row in _load(self.path, [])]


class StubCalendar(CalendarSource):
    def __init__(self, calls_path: str = "data/sample_calls.json",
                 noshows_path: str = "data/sample_noshows.json"):
        self.calls_path = calls_path
        self.noshows_path = noshows_path

    def upcoming_calls(self) -> List[Call]:
        return [Call(**row) for row in _load(self.calls_path, [])]

    def recent_no_shows(self) -> List[NoShow]:
        return [NoShow(**row) for row in _load(self.noshows_path, [])]


class StubDelivery(Delivery):
    def send(self, draft: Draft, dry_run: bool = True, sequence: Optional[str] = None) -> str:
        tag = "DRY-RUN" if dry_run else "SENT"
        where = f" -> {sequence}" if sequence else ""
        print(f"    [{tag}{where}] {draft.account}: {draft.subject}")
        return "dry-run" if dry_run else f"stub-{abs(hash(draft.body)) % 10_000_000}"
