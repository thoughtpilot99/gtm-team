"""Seat 4: the recoverer. Win back the no-shows.

A no-show is a qualified lead who hit a calendar conflict. They leak out of the
pipeline for one reason: manual recovery never happens. The recoverer enrols
every miss into a four-touch, two-channel recovery sequence with no blame in any
step, so nobody has to remember to chase. Brings back about a third that would
otherwise vanish.
"""

from __future__ import annotations

from typing import List

from core.adapters import Delivery, CalendarSource
from core.models import Draft, StandupItem


def _recovery_first_step(account: str) -> Draft:
    body = ("Looks like our time slipped off the calendar, no problem at all. "
            "Here is a link to grab a new slot in two clicks whenever it suits. "
            "If the timing is off for now, just say the word and I will step back.")
    return Draft(account=account, subject="Looks like our call slipped",
                 body=body, play="follow_up", trigger="a missed call",
                 bucket="unknown")


def run(memory, calendar: CalendarSource, delivery: Delivery, sequences: dict, *,
        offline: bool = False, dry_run: bool = True) -> List[StandupItem]:
    items: List[StandupItem] = []
    for ns in calendar.recent_no_shows():
        draft = _recovery_first_step(ns.account)
        send_id = delivery.send(draft, dry_run=dry_run, sequence="no_show_recovery")
        memory.record_touch(draft, send_id, seat="recoverer")
        items.append(StandupItem(
            "recoverer", ns.account,
            f"missed {ns.missed_at} -> 4-touch recovery started"))
    if not items:
        items.append(StandupItem("recoverer", "", "no no-shows to recover", -1))
    return items
