"""The shapes that move between seats.

Small on purpose. A signal comes in, the prospector turns it into a verdict and a
draft, the calendar gives you calls and no-shows, the researcher turns a call
into a brief, and every seat can drop a line into the standup. Keep these lean.
If a field only one seat needs, that seat can hold it; the shared shapes stay
small so every seat can read them.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Optional

VALID_BUCKETS = ("job", "social", "company", "funding")
VALID_PLAYS = ("first_touch", "follow_up", "nurture", "skip")


@dataclass
class Signal:
    """Something moved at an account. The reason to reach out."""
    account: str
    bucket: str
    summary: str
    contact: Optional[str] = None
    source: str = "unknown"
    ts: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Verdict:
    """The prospector's call on one account."""
    score: int
    why_now: str
    play: str
    rationale: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Draft:
    """A message a seat produced, before or after sending."""
    account: str
    subject: str
    body: str
    play: str
    trigger: str
    bucket: str = "unknown"

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Call:
    """An upcoming booked call. The researcher briefs each one."""
    account: str
    when: str          # "10:00", an ISO time, whatever your calendar gives
    contact: Optional[str] = None
    topic: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class NoShow:
    """A booked call that did not happen. The recoverer wins it back."""
    account: str
    missed_at: str
    contact: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Brief:
    """The researcher's one-page prep for a call."""
    account: str
    when: str
    headline: str
    what_moved: str
    open_on: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class StandupItem:
    """One line in the morning team standup."""
    seat: str
    account: str
    line: str
    score: int = 0

    def to_dict(self) -> dict:
        return asdict(self)
