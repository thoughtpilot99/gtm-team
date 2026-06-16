"""The contract with the outside world.

Three small interfaces, and the seats know nothing beyond them. Signals coming
in, messages going out, and a calendar of calls and no-shows. Swap a vendor and
you write one new adapter and change one line in run.py. No seat imports a vendor
SDK; they import these.

Concrete implementations live in adapters/ (a stub for every one, plus an
Overloop AI delivery and an HTTP signal source you can fill in).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from core.models import Signal, Draft, Call, NoShow


class SignalSource(ABC):
    """Anything that can tell you what moved: a vendor, a scraper, a CRM, a webhook."""

    @abstractmethod
    def fetch(self) -> List[Signal]:
        raise NotImplementedError


class Delivery(ABC):
    """Anything that can send a draft or enroll it in a sequence.

    dry_run is the safety rail. When True, never actually send. `sequence`, when
    set, means enroll the draft into that named multi-step sequence (used by the
    sequencer and the recoverer) instead of a one-off send.
    """

    @abstractmethod
    def send(self, draft: Draft, dry_run: bool = True, sequence: Optional[str] = None) -> str:
        raise NotImplementedError


class CalendarSource(ABC):
    """Your calendar or CRM: today's booked calls, and the recent no-shows."""

    @abstractmethod
    def upcoming_calls(self) -> List[Call]:
        raise NotImplementedError

    @abstractmethod
    def recent_no_shows(self) -> List[NoShow]:
        raise NotImplementedError
