"""Shared memory. One SQLite file every seat reads and writes.

This is the thing that makes five agents a team. The prospector records a touch;
a week later the sequencer finds it has had no reply and sends the next step; on
Friday the reporter counts it. One record per account, one source of truth, zero
setup. Keep the method names stable so the store can move to Postgres later
without touching a single seat.
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from typing import List, Optional

from core.models import Signal, Draft

_SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (name TEXT PRIMARY KEY, first_seen TEXT);
CREATE TABLE IF NOT EXISTS signals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    account TEXT, bucket TEXT, summary TEXT, contact TEXT, source TEXT, ts TEXT
);
CREATE TABLE IF NOT EXISTS touches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    account TEXT, subject TEXT, body TEXT, play TEXT, trigger TEXT,
    bucket TEXT, seat TEXT, send_id TEXT, ts TEXT
);
CREATE TABLE IF NOT EXISTS outcomes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    account TEXT, touch_id INTEGER, result TEXT, bucket TEXT,
    prompt_variant TEXT, ts TEXT
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _age_days(ts: str) -> float:
    t = datetime.fromisoformat(ts)
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return round((datetime.now(timezone.utc) - t).total_seconds() / 86400, 2)


class Memory:
    def __init__(self, path: str = "gtm_team.db"):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(_SCHEMA)
        self.conn.commit()

    # --- writes -----------------------------------------------------------

    def _ensure_account(self, account: str) -> None:
        self.conn.execute(
            "INSERT OR IGNORE INTO accounts(name, first_seen) VALUES (?, ?)",
            (account, _now()),
        )

    def record_signal(self, s: Signal) -> None:
        self._ensure_account(s.account)
        self.conn.execute(
            "INSERT INTO signals(account, bucket, summary, contact, source, ts) "
            "VALUES (?,?,?,?,?,?)",
            (s.account, s.bucket, s.summary, s.contact, s.source, s.ts or _now()),
        )
        self.conn.commit()

    def record_touch(self, draft: Draft, send_id: str, seat: str = "prospector") -> int:
        self._ensure_account(draft.account)
        cur = self.conn.execute(
            "INSERT INTO touches(account, subject, body, play, trigger, bucket, seat, send_id, ts) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (draft.account, draft.subject, draft.body, draft.play, draft.trigger,
             draft.bucket, seat, send_id, _now()),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def record_outcome(self, account: str, touch_id: int, result: str,
                       bucket: str = "unknown", prompt_variant: str = "default") -> None:
        self.conn.execute(
            "INSERT INTO outcomes(account, touch_id, result, bucket, prompt_variant, ts) "
            "VALUES (?,?,?,?,?,?)",
            (account, touch_id, result, bucket, prompt_variant, _now()),
        )
        self.conn.commit()

    # --- reads ------------------------------------------------------------

    def history(self, account: str) -> dict:
        def rows(table: str):
            cur = self.conn.execute(
                f"SELECT * FROM {table} WHERE account = ? ORDER BY id", (account,))
            return [dict(r) for r in cur.fetchall()]
        return {"account": account, "signals": rows("signals"),
                "touches": rows("touches"), "outcomes": rows("outcomes")}

    def last_touch_age_days(self, account: str) -> Optional[float]:
        cur = self.conn.execute(
            "SELECT ts FROM touches WHERE account = ? ORDER BY id DESC LIMIT 1", (account,))
        row = cur.fetchone()
        return _age_days(row["ts"]) if row else None

    def touched_no_reply(self, min_age_days: float = 3, max_age_days: float = 14) -> List[dict]:
        """Accounts whose most recent touch is old enough to follow up and that
        have no reply or meeting on the books. The sequencer's worklist."""
        cur = self.conn.execute("""
            SELECT t.* FROM touches t
            JOIN (SELECT account, MAX(id) AS mid FROM touches GROUP BY account) last
              ON t.id = last.mid
            LEFT JOIN outcomes o
              ON o.account = t.account AND o.result IN ('replied','meeting')
            WHERE o.id IS NULL
        """)
        out = []
        for r in cur.fetchall():
            age = _age_days(r["ts"])
            if min_age_days <= age <= max_age_days:
                d = dict(r)
                d["age_days"] = age
                out.append(d)
        return out

    def stats(self, days: float = 7) -> dict:
        """Counts for the reporter: touches, replies, meetings, and per-bucket
        win rate, over the last N days."""
        def recent(table):
            cur = self.conn.execute(f"SELECT * FROM {table}")
            return [dict(r) for r in cur.fetchall() if _age_days(r["ts"]) <= days]
        touches = recent("touches")
        outcomes = recent("outcomes")
        wins = sum(1 for o in outcomes if o["result"] == "meeting")
        replies = sum(1 for o in outcomes if o["result"] == "replied")
        by_bucket = {}
        for o in outcomes:
            b = o.get("bucket") or "unknown"
            d = by_bucket.setdefault(b, {"tries": 0, "wins": 0.0})
            d["tries"] += 1
            d["wins"] += {"meeting": 1.0, "replied": 0.5}.get(o["result"], 0.0)
        return {"days": days, "touches": len(touches), "replies": replies,
                "meetings": wins, "by_bucket": by_bucket}

    def counts(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM touches").fetchone()[0]

    # --- demo seeding -----------------------------------------------------

    def seed_from(self, path: str) -> bool:
        """Load fixture touches/outcomes so a fresh demo shows every seat with
        something to do. No-op in real use, because the db will not be empty."""
        if self.counts() > 0 or not os.path.exists(path):
            return False
        with open(path, "r", encoding="utf-8") as fh:
            fixture = json.load(fh)
        for t in fixture.get("touches", []):
            self._ensure_account(t["account"])
            age = t.get("age_days", 1)
            ts = datetime.fromtimestamp(
                datetime.now(timezone.utc).timestamp() - age * 86400, timezone.utc).isoformat()
            cur = self.conn.execute(
                "INSERT INTO touches(account, subject, body, play, trigger, bucket, seat, send_id, ts) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (t["account"], t.get("subject", ""), t.get("body", ""),
                 t.get("play", "first_touch"), t.get("trigger", ""),
                 t.get("bucket", "unknown"), t.get("seat", "prospector"),
                 t.get("send_id", "seed"), ts))
            tid = int(cur.lastrowid)
            if t.get("result"):
                self.conn.execute(
                    "INSERT INTO outcomes(account, touch_id, result, bucket, prompt_variant, ts) "
                    "VALUES (?,?,?,?,?,?)",
                    (t["account"], tid, t["result"], t.get("bucket", "unknown"), "default", ts))
        self.conn.commit()
        return True

    def close(self) -> None:
        self.conn.close()
