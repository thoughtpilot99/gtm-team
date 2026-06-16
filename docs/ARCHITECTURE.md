# Architecture

Five seats, one shared brain-stem. Read this once and the code reads itself.

```mermaid
flowchart TB
    SIG[signals adapter] --> P
    CAL[calendar adapter] --> RS
    CAL --> RC
    subgraph team [the team: one seat per GTM job]
      P[prospector]
      RS[researcher]
      SQ[sequencer]
      RC[recoverer]
      RP[reporter]
    end
    P <--> MEM[(core/memory\nshared SQLite)]
    RS <--> MEM
    SQ <--> MEM
    RC <--> MEM
    RP <--> MEM
    P --> DEL[delivery adapter]
    SQ --> DEL
    RC --> DEL
    team --> SU[[morning standup]]
```

## The shape

- **`team/`** is five agents. Each is a module with a `run()` that does one GTM
  job and returns a list of `StandupItem` lines.
- **`core/`** is what they share: `memory` (one SQLite record per account),
  `models` (the shapes that pass between seats), `adapters` (the contract), and
  `llm` (one helper for Claude calls with an offline fallback).
- **`adapters/`** are the concrete plugs: stubs for everything, plus an Overloop
  AI delivery and an HTTP signal source you fill in.
- **`run.py`** runs the seats in the order set by `config/team.yaml` and prints
  the standup.

## Shared memory is the point

What turns five scripts into a team is that they read and write the **same**
account record. The prospector writes a touch on Monday; the sequencer finds it
unanswered on Thursday and sends the next step; the reporter counts it on Friday
and re-weights the buckets. One source of truth, not five.

## The seats

| Seat | File | Job | Reads | Writes |
|------|------|-----|-------|--------|
| prospector | `team/prospector.py` | sense signals, judge, draft the first touch | signals, memory | touches |
| researcher | `team/researcher.py` | brief every booked call | calendar, memory | (nothing; reads) |
| sequencer | `team/sequencer.py` | follow up the accounts gone quiet | memory | touches |
| recoverer | `team/recoverer.py` | win back no-shows | calendar | touches |
| reporter | `team/reporter.py` | weekly retro + re-weight buckets | memory | (suggests weights) |

## The contract

`core/adapters.py` is three small interfaces and nothing else: `SignalSource`
(what moved), `Delivery` (send / enrol in a sequence), `CalendarSource` (calls +
no-shows). No seat imports a vendor SDK. Swap a vendor, write one adapter, change
one line in `run.py`.

## Lineage

The **prospector** seat is the [`gtm-brain`](https://github.com/nifinet/gtm-brain)
loop (sense, remember, judge, act, learn) from the previous drop, now one
teammate of five. `gtm-brain` is the engine; `gtm-team` is the org you build
around it.

## Safe by default

Every delivery is dry-run unless you pass `--live`. The seats sense, judge,
draft, brief, and remember freely, but nothing leaves the building until you mean
it.
