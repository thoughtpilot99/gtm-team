"""The team. Five seats, one per GTM job a person used to fill.

    prospector  decide who is worth a message, and draft the first touch
    researcher  brief every call before it starts
    sequencer   keep the follow-up cadence alive without anyone remembering
    recoverer   win back the no-shows
    reporter    write the weekly retro and let it tune the team

Each seat is a module with a run() that reads and writes shared core.memory and
returns a list of StandupItem lines for the morning digest. run.py runs them in
order. The prospector is the gtm-brain loop (sense, judge, act), now one teammate
among five rather than the whole show.
"""
