"""Seat 2: the researcher. Brief every call before it starts.

For each booked call, pull the account's whole story from shared memory and write
the one-pager someone used to build by hand at 11pm: what moved, what you have
already sent, and the one thing worth opening on. The brief is generated fresh
each run off the same memory the prospector writes to, so it is never stale.
"""

from __future__ import annotations

from typing import List

from core import llm
from core.adapters import CalendarSource
from core.models import StandupItem


def _offline_brief(account: str, history: dict, topic: str) -> dict:
    sigs = history.get("signals", [])
    touches = history.get("touches", [])
    what_moved = sigs[-1]["summary"] if sigs else (topic or "no signal on file yet")
    sent = f"{len(touches)} prior touch(es)" if touches else "no prior contact"
    return {
        "headline": f"{account}: {what_moved}",
        "what_moved": what_moved,
        "history": sent,
        "open_on": what_moved,
    }


def run(memory, calendar: CalendarSource, icp: dict, *, offline: bool = False) -> List[StandupItem]:
    items: List[StandupItem] = []
    for call in calendar.upcoming_calls():
        history = memory.history(call.account)
        brief = llm.complete_json(
            "prompts/brief.md",
            {"account": call.account, "topic": call.topic,
             "icp": icp, "history": history},
            fallback=lambda: _offline_brief(call.account, history, call.topic),
            offline=offline)
        items.append(StandupItem(
            "researcher", call.account,
            f"{call.when} call :: brief ready, open on {brief['open_on']}"))
    if not items:
        items.append(StandupItem("researcher", "", "no calls booked today", -1))
    return items
