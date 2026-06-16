#!/usr/bin/env python3
"""The morning standup. Runs the whole team, prints one digest.

    prospector -> researcher -> sequencer -> recoverer -> reporter

Defaults to a dry run on stub data with a heuristic judge, so `python run.py` is
safe the moment you clone it, before you install anything or set a key.

    python run.py              # dry run, stub data, heuristic reasoning
    python run.py --offline    # force heuristic (no API calls)
    python run.py --live       # actually send (real adapters only)
    python run.py --slack      # also post the standup to Slack

Schedule it with one cron line, or drop it into your agent runtime as a skill.
"""

from __future__ import annotations

import argparse
import os
from typing import List

from core.memory import Memory
from core.models import StandupItem
from adapters.stub import StubSignals, StubDelivery, StubCalendar
from team import prospector, researcher, sequencer, recoverer, reporter

DEFAULT_ICP = {
    "description": "B2B SaaS and services running outbound, 10-200 staff",
    "good_fit": ["revops", "growth", "sdr", "outbound", "demand gen", "saas", "logistics"],
    "strongest_combo": "a funding round plus a new revenue-owning role in the same week",
}
DEFAULT_SEQUENCES = {
    "first_touch": {"goal": "earn a reply by proving you noticed the trigger",
                    "must": ["open on the trigger", "one low-friction ask"],
                    "never": ["Hi {{firstName}}", "fake urgency", "em dashes"]},
    "follow_up": {"goal": "add one new angle, no guilt", "must": [], "never": ["just circling back"]},
    "nurture": {"goal": "stay useful without an ask", "must": [], "never": ["pitch"]},
}
DEFAULT_WEIGHTS = {"funding": 1.0, "company": 0.7, "job": 0.6, "social": 0.3}
DEFAULT_TEAM = {
    "seats": ["prospector", "researcher", "sequencer", "recoverer", "reporter"],
    "sequencer": {"min_age_days": 3, "max_age_days": 14},
    "reporter": {"window_days": 7},
}

SEAT_TITLES = {
    "prospector": "PROSPECTOR  ::  who to reach this week",
    "researcher": "RESEARCHER  ::  briefs for today's calls",
    "sequencer": "SEQUENCER   ::  keeping the cadence alive",
    "recoverer": "RECOVERER   ::  no-shows being won back",
    "reporter": "REPORTER    ::  last week, and what to tune",
}


def load_config(config_dir: str):
    icp, seqs, weights, team = DEFAULT_ICP, DEFAULT_SEQUENCES, DEFAULT_WEIGHTS, DEFAULT_TEAM
    try:
        import yaml
    except ImportError:
        return icp, seqs, weights, team

    def _load(name, default):
        p = os.path.join(config_dir, name)
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as fh:
                return yaml.safe_load(fh) or default
        return default

    icp = _load("icp.yaml", DEFAULT_ICP)
    seqs = _load("sequences.yaml", DEFAULT_SEQUENCES)
    sig = _load("signals.yaml", {"buckets": DEFAULT_WEIGHTS})
    weights = sig.get("buckets", DEFAULT_WEIGHTS) if isinstance(sig, dict) else DEFAULT_WEIGHTS
    team = _load("team.yaml", DEFAULT_TEAM)
    return icp, seqs, weights, team


def post_to_slack(text: str) -> None:
    url = os.getenv("SLACK_WEBHOOK_URL", "")
    if not url:
        print("  (no SLACK_WEBHOOK_URL set, skipping Slack post)")
        return
    try:
        import requests
        requests.post(url, json={"text": text}, timeout=15)
    except Exception as exc:
        print(f"  (slack post failed: {exc})")


def _print_seat(seat: str, items: List[StandupItem]) -> List[str]:
    print(f"\n{SEAT_TITLES.get(seat, seat.upper())}")
    lines = []
    for it in items:
        if it.score > 0:
            row = f"  {it.score:3d}  {it.account}  ::  {it.line}"
        elif it.account:
            row = f"   ·   {it.account}  ::  {it.line}"
        else:
            row = f"       {it.line}"
        print(row)
        lines.append(f"{seat}: {it.account + ' :: ' if it.account else ''}{it.line}")
    return lines


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run the GTM team's morning standup.")
    ap.add_argument("--offline", action="store_true", help="force heuristic reasoning, no API")
    ap.add_argument("--live", action="store_true", help="actually send (default is dry run)")
    ap.add_argument("--db", default="gtm_team.db")
    ap.add_argument("--config-dir", default="config")
    ap.add_argument("--slack", action="store_true", help="post the standup to Slack")
    args = ap.parse_args(argv)

    icp, sequences, weights, team = load_config(args.config_dir)
    mem = Memory(args.db)
    if mem.seed_from("data/sample_history.json"):
        print("(seeded demo history so every seat has work to show)")

    source, delivery, calendar = StubSignals(), StubDelivery(), StubCalendar()
    dry = not args.live
    seq_cfg = team.get("sequencer", DEFAULT_TEAM["sequencer"])
    rep_cfg = team.get("reporter", DEFAULT_TEAM["reporter"])

    mode = "live" if args.live else "dry run"
    print("=" * 60)
    print(f"TEAM STANDUP :: gtm-team   ({mode})")
    print("the morning your one-person GTM team reports in")
    print("=" * 60)

    slack_lines: List[str] = []
    for seat in team.get("seats", DEFAULT_TEAM["seats"]):
        if seat == "prospector":
            items = prospector.run(mem, source, delivery, icp, sequences, weights,
                                   offline=args.offline, dry_run=dry)
        elif seat == "researcher":
            items = researcher.run(mem, calendar, icp, offline=args.offline)
        elif seat == "sequencer":
            items = sequencer.run(mem, delivery, sequences, offline=args.offline, dry_run=dry,
                                  min_age_days=seq_cfg.get("min_age_days", 3),
                                  max_age_days=seq_cfg.get("max_age_days", 14))
        elif seat == "recoverer":
            items = recoverer.run(mem, calendar, delivery, sequences,
                                  offline=args.offline, dry_run=dry)
        elif seat == "reporter":
            items, _ = reporter.run(mem, weights, days=rep_cfg.get("window_days", 7),
                                    offline=args.offline)
        else:
            continue
        slack_lines += _print_seat(seat, items)

    print("\n" + "=" * 60)
    if args.slack and slack_lines:
        post_to_slack("GTM team standup:\n" + "\n".join(slack_lines))
    mem.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
