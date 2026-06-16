"""Seat 5: the reporter. Write the weekly retro, and let it tune the team.

Every Friday someone used to assemble the numbers. The reporter builds them from
shared memory, then does the thing a human report never does: it grades the
plays. It re-weights the four signal buckets by what actually converted this
week, so next week's prospector ranks accounts by your market instead of your
January guess. The report stops being a record and becomes the tuning.
"""

from __future__ import annotations

from typing import List, Tuple

from core.models import StandupItem

_FLOOR = 0.1


def _reweight(by_bucket: dict, current: dict) -> dict:
    buckets = ("job", "social", "company", "funding")
    raw = {}
    for b in buckets:
        d = by_bucket.get(b)
        if d and d["tries"]:
            raw[b] = max(_FLOOR, d["wins"] / d["tries"])
        else:
            raw[b] = current.get(b, 0.5)
    top = max(raw.values()) or 1.0
    return {b: round(v / top, 3) for b, v in raw.items()}


def run(memory, weights: dict, *, days: float = 7,
        offline: bool = False) -> Tuple[List[StandupItem], dict]:
    stats = memory.stats(days)
    current = weights.get("buckets", weights) if isinstance(weights, dict) else weights
    current = current or {"funding": 1.0, "company": 0.7, "job": 0.6, "social": 0.3}
    new_weights = _reweight(stats["by_bucket"], current)

    items = [StandupItem(
        "reporter", "",
        f"last {int(days)} days: {stats['touches']} touched, "
        f"{stats['replies']} replied, {stats['meetings']} meeting(s)")]

    moved = sorted(new_weights.items(), key=lambda kv: kv[1], reverse=True)
    hottest = moved[0][0]
    coldest = moved[-1][0]
    items.append(StandupItem(
        "reporter", "",
        f"tuning: {hottest} is your hottest bucket, {coldest} downweighted "
        f"-> {new_weights}"))
    return items, new_weights
