"""Seat 3: the sequencer. Keep the follow-up alive without anyone remembering.

The hardest part of outbound is not the first message, it is the fifth. People
forget. The sequencer reads shared memory for accounts that were touched a few
days ago and never replied, and sends the next step on schedule. It is the seat
that makes the cadence depend on a clock instead of a human's memory.
"""

from __future__ import annotations

from typing import List

from core.adapters import Delivery
from core.models import Draft, StandupItem


def _follow_up_draft(account: str, trigger: str, age: int) -> Draft:
    body = (f"Circling once more on {trigger}, then I will leave it. "
            f"One thing I did not say the first time: most teams in your spot care "
            f"more about time-to-first-meeting than list size. Happy to show how, "
            f"or to close the loop if the timing is off.")
    return Draft(account=account, subject=f"One more on {trigger[:40].rstrip()}",
                 body=body, play="follow_up", trigger=trigger, bucket="unknown")


def run(memory, delivery: Delivery, sequences: dict, *, offline: bool = False,
        dry_run: bool = True, min_age_days: float = 3, max_age_days: float = 14) -> List[StandupItem]:
    due = memory.touched_no_reply(min_age_days=min_age_days, max_age_days=max_age_days)
    items: List[StandupItem] = []
    for t in due:
        trigger = t.get("trigger") or "our last note"
        draft = _follow_up_draft(t["account"], trigger, int(t["age_days"]))
        send_id = delivery.send(draft, dry_run=dry_run, sequence="follow_up")
        memory.record_touch(draft, send_id, seat="sequencer")
        items.append(StandupItem(
            "sequencer", t["account"],
            f"day {int(t['age_days'])}, no reply -> follow-up sent"))
    if not items:
        items.append(StandupItem("sequencer", "", "nobody due for follow-up", -1))
    return items
