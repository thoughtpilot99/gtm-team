# Going live

The team ships pointed at stub data, dry-run on, heuristic reasoning. Going live
is a few swaps, in order, with a dry pass between each.

## 1. Turn on the reasoning seats

Set `ANTHROPIC_API_KEY` in `.env`. Now the prospector's judge, the researcher's
brief, and the reporter's summary call Claude instead of the offline fallback.

```bash
python run.py        # real reasoning, still dry-run, still stub data
```

Read the standup. The `why_now` lines should quote the trigger; the briefs should
open on something true. If they read generic, tune the prompts (see
PROMPT-TUNING.md). You are spending cents per run here.

## 2. Wire a real signal source

Copy `adapters/signals_source.py`, map your intent source's fields to the four
buckets, and point `run.py` at it:

```python
from adapters.signals_source import HttpSignalSource
source = HttpSignalSource()        # SIGNALS_BASE_URL + SIGNALS_API_KEY
```

## 3. Wire your calendar

Replace `StubCalendar` with one that reads your real calls and no-shows (Google
Calendar, your CRM, your scheduler webhook). It only needs to answer two
questions: `upcoming_calls()` and `recent_no_shows()`. Now the researcher briefs
real calls and the recoverer chases real misses.

## 4. Wire delivery, then flip --live

Fill in `adapters/overloop_delivery.py` (or write your own `Delivery`). Map your
play names to your Overloop AI sequence ids in `.env`. Keep dry-run on for a week
and read the drafts daily. When you trust them:

```bash
python run.py --live --slack
```

`--live` is the only thing that sets `dry_run=False`. Treat it as a decision.

## Schedule the standup

One cron line runs the whole team every morning:

```bash
0 8 * * *  cd ~/gtm-team && .venv/bin/python run.py --slack >> ~/gtm-team/run.log 2>&1
```

By the time you sit down, the standup is in Slack. If you already run a fleet on
an agent runtime (Hermes etc.), drop `run.py` in as a skill so it shares
scheduling, logging, and secrets with your other agents.

## The reporter closes the loop

Once outcomes flow back into memory (wire your reply/meeting data in, by hand at
first if you have to), the reporter re-weights the buckets every week. Paste its
`new_weights` into `config/signals.yaml`. Month one matches your guess; month
three matches your market.
