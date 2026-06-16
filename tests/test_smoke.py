"""Smoke test: the whole team runs offline, end to end, and every seat acts.

    pytest -q
    python tests/test_smoke.py    # works with nothing installed
"""

from __future__ import annotations

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.memory import Memory
from adapters.stub import StubSignals, StubDelivery, StubCalendar
from team import prospector, researcher, sequencer, recoverer, reporter
from run import DEFAULT_ICP, DEFAULT_SEQUENCES, DEFAULT_WEIGHTS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _fresh():
    db = os.path.join(tempfile.mkdtemp(), "t.db")
    mem = Memory(db)
    mem.seed_from(os.path.join(ROOT, "data", "sample_history.json"))
    src = StubSignals(os.path.join(ROOT, "data", "sample_signals.json"))
    cal = StubCalendar(os.path.join(ROOT, "data", "sample_calls.json"),
                       os.path.join(ROOT, "data", "sample_noshows.json"))
    return mem, src, cal


def test_prospector_drafts_and_skips():
    mem, src, _ = _fresh()
    items = prospector.run(mem, src, StubDelivery(), DEFAULT_ICP, DEFAULT_SEQUENCES,
                           DEFAULT_WEIGHTS, offline=True, dry_run=True)
    drafted = [i for i in items if i.score > 0]
    skipped = [i for i in items if "skipped" in i.line]
    assert drafted, "should draft for hot accounts"
    assert skipped, "should skip at least one weak account (saying no is the job)"


def test_researcher_briefs_each_call():
    mem, src, cal = _fresh()
    prospector.run(mem, src, StubDelivery(), DEFAULT_ICP, DEFAULT_SEQUENCES,
                   DEFAULT_WEIGHTS, offline=True, dry_run=True)
    items = researcher.run(mem, cal, DEFAULT_ICP, offline=True)
    assert any("brief ready" in i.line for i in items), "each booked call gets a brief"


def test_sequencer_follows_up_silent_accounts():
    mem, _, _ = _fresh()
    items = sequencer.run(mem, StubDelivery(), DEFAULT_SEQUENCES, offline=True, dry_run=True)
    assert any("follow-up sent" in i.line for i in items), "seeded silent accounts get a follow-up"


def test_recoverer_starts_recovery():
    mem, _, cal = _fresh()
    items = recoverer.run(mem, cal, StubDelivery(), DEFAULT_SEQUENCES, offline=True, dry_run=True)
    assert any("recovery started" in i.line for i in items), "no-shows get recovered"


def test_reporter_counts_and_retunes():
    mem, src, _ = _fresh()
    prospector.run(mem, src, StubDelivery(), DEFAULT_ICP, DEFAULT_SEQUENCES,
                   DEFAULT_WEIGHTS, offline=True, dry_run=True)
    items, new_weights = reporter.run(mem, DEFAULT_WEIGHTS, days=7, offline=True)
    assert items and "last 7 days" in items[0].line
    assert new_weights["funding"] >= new_weights["social"], "funding outconverted social in the seed"


if __name__ == "__main__":
    test_prospector_drafts_and_skips()
    test_researcher_briefs_each_call()
    test_sequencer_follows_up_silent_accounts()
    test_recoverer_starts_recovery()
    test_reporter_counts_and_retunes()
    print("ok: all team smoke tests passed")
