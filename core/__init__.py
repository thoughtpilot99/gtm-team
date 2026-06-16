"""core: the shared spine every seat leans on.

The team in team/ is five agents that each do one GTM job. They do not each
carry their own database, their own model client, or their own idea of what an
account is. They share these:

    models   the handful of shapes that move between seats
    memory   one SQLite record per account, read and written by everyone
    adapters the contract with the outside world (signals in, messages out, calendar)
    llm      one helper for calling Claude and getting back clean JSON

Shared memory is what makes five separate agents behave like one team instead of
five disconnected scripts. The prospector writes a touch; the sequencer reads it
a week later; the reporter counts it on Friday. Same record, one source of truth.
"""

__version__ = "1.0.0"
