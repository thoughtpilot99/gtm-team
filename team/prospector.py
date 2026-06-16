"""Seat 1: the prospector. Decide who is worth a message, and draft it.

This is the gtm-brain loop, now a single seat: sense the new signals, judge each
account against ICP and memory, and for the ones that clear the bar, draft an
opener that quotes the trigger and hand it to delivery. Saying no is part of the
job; weak, off-ICP signals get skipped.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from core import llm
from core.adapters import SignalSource, Delivery
from core.models import Signal, Verdict, Draft, StandupItem, VALID_BUCKETS

_STOP = {"the", "and", "for", "with", "that", "this", "our", "your", "from",
         "have", "they", "their", "good", "fit", "company", "companies"}


def _icp_keywords(icp: dict) -> set:
    text = ""
    if isinstance(icp, dict):
        text = " ".join(str(v) for v in icp.values() if isinstance(v, str))
        for k in ("good_fit", "keywords", "segments"):
            if isinstance(icp.get(k), list):
                text += " " + " ".join(str(v) for v in icp[k])
    else:
        text = str(icp)
    return {w.strip(".,/()").lower() for w in text.split()
            if len(w) > 3 and w.strip(".,/()").lower() not in _STOP}


def _heuristic_judge(signals: List[Signal], days: Optional[float],
                     icp: dict, weights: dict) -> dict:
    bw = weights.get("buckets", weights) if isinstance(weights, dict) else {}
    bw = bw or {"funding": 1.0, "company": 0.7, "job": 0.6, "social": 0.3}
    strongest = max(signals, key=lambda s: bw.get(s.bucket, 0.3))
    score = int(40 + bw.get(strongest.bucket, 0.3) * 40)
    if len(signals) > 1:
        score += 15
    kws = _icp_keywords(icp)
    hay = (strongest.account + " " + strongest.summary).lower()
    if kws and not any(k in hay for k in kws):
        score -= 25
    score = max(0, min(100, score))
    if score < 35:
        play = "skip"
    elif days is not None and days < 7:
        play = "nurture"
    elif days is not None:
        play = "follow_up"
    else:
        play = "first_touch"
    return {"score": score, "why_now": strongest.summary, "play": play,
            "rationale": f"heuristic bucket={strongest.bucket} clustered={len(signals) > 1}"}


def _offline_draft(account: str, trigger: str) -> dict:
    return {
        "subject": f"Noticed: {trigger[:50].rstrip()}",
        "body": (f"Saw that {account} {trigger}. That is usually the moment this "
                 f"becomes worth a quick look. Worth fifteen minutes, or want a "
                 f"one-pager first?"),
    }


def run(memory, source: SignalSource, delivery: Delivery, icp: dict,
        sequences: dict, weights: dict, *, offline: bool = False,
        dry_run: bool = True) -> List[StandupItem]:
    # Sense.
    now = datetime.now(timezone.utc).isoformat()
    signals = source.fetch()
    for s in signals:
        if s.bucket not in VALID_BUCKETS:
            raise ValueError(f"unknown bucket {s.bucket!r} for {s.account!r}")
        s.ts = s.ts or now
        memory.record_signal(s)

    groups: dict = {}
    for s in signals:
        groups.setdefault(s.account, []).append(s)

    bw = weights.get("buckets", weights) if isinstance(weights, dict) else weights
    items: List[StandupItem] = []
    skipped = 0

    for account, sigs in groups.items():
        days = memory.last_touch_age_days(account)
        v_dict = llm.complete_json(
            "prompts/judge.md",
            {"icp": icp,
             "new_signals": [{"bucket": s.bucket, "summary": s.summary} for s in sigs],
             "history": memory.history(account),
             "days_since_last_touch": days},
            fallback=lambda: _heuristic_judge(sigs, days, icp, weights),
            offline=offline)
        v = Verdict(int(v_dict["score"]), str(v_dict["why_now"]),
                    str(v_dict["play"]), str(v_dict.get("rationale", "")))

        if v.play == "skip":
            skipped += 1
            continue

        strongest = max(sigs, key=lambda s: (bw or {}).get(s.bucket, 0.3))
        d_dict = llm.complete_json(
            "prompts/draft.md",
            {"trigger": strongest.summary, "bucket": strongest.bucket,
             "why_now": v.why_now, "play": v.play,
             "guardrails": (sequences or {}).get(v.play, {})},
            fallback=lambda: _offline_draft(account, strongest.summary),
            offline=offline, temperature=0.4)
        draft = Draft(account, d_dict["subject"], d_dict["body"], v.play,
                      strongest.summary, strongest.bucket)
        send_id = delivery.send(draft, dry_run=dry_run, sequence=v.play)
        memory.record_touch(draft, send_id, seat="prospector")
        items.append(StandupItem("prospector", account,
                                 f"{v.play} drafted :: {v.why_now}", v.score))

    items.sort(key=lambda i: i.score, reverse=True)
    if skipped:
        items.append(StandupItem("prospector", "",
                                 f"skipped {skipped} weak / off-ICP account(s)", -1))
    return items
