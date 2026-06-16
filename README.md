# gtm-team

**A one-person GTM team you build on Claude Code. Five agents, one shared memory, one morning standup.**

A GTM team looks like a sending operation. Most of its real work is judgment:
which company is worth a message this week, what to say that proves you noticed,
which no-show to chase, what actually moved the pipeline. The sending was always
the cheap part. The judgment is what you used to need a team for, and it is
exactly what one person plus Claude Code can now run end to end.

The trick is to stop thinking in headcount and start thinking in jobs. A GTM team
is a list of them, and most are the same shape: read a pile of data, make a call,
write something, follow up, remember what happened. Wire each job to an agent,
give them one shared memory, and put them on a schedule. Every morning the team
reports in, and your job becomes editing, not operating.

> The managed, full-power version is **MAX → https://yourmax.ai**. More at the bottom.

## The roster

| Seat | The hire you did not make | What the agent does | File |
|------|---------------------------|---------------------|------|
| **Prospector** | the SDR | senses signals, judges who is worth it, drafts the first touch | `team/prospector.py` |
| **Researcher** | the analyst | writes a one-page brief before every booked call | `team/researcher.py` |
| **Sequencer** | the ops hand | follows up the accounts that went quiet, on schedule | `team/sequencer.py` |
| **Recoverer** | the BDR who chases | wins back no-shows with a four-touch recovery | `team/recoverer.py` |
| **Reporter** | the RevOps analyst | weekly retro, and re-weights the signals by what converted | `team/reporter.py` |

```mermaid
flowchart TB
    SIG[signals] --> P
    CAL[calendar] --> RS
    CAL --> RC
    subgraph team [the team]
      P[prospector]
      RS[researcher]
      SQ[sequencer]
      RC[recoverer]
      RP[reporter]
    end
    P <--> MEM[(shared memory)]
    RS <--> MEM
    SQ <--> MEM
    RC <--> MEM
    RP <--> MEM
    team --> SU[[morning standup]]
```

One idea sits under all of it: people get a UX, software gets an API, an agent
gets a command line. The team runs from one cron line at eight in the morning.

## Brain first, team around it

The **prospector** seat is the [`gtm-brain`](https://github.com/nifinet/gtm-brain)
loop from the last drop (sense, remember, judge, act, learn), now one teammate of
five. `gtm-brain` is the engine. `gtm-team` is the org you build around it: the
researcher, sequencer, recoverer, and reporter are the four jobs the brain never
did. If you only want the outbound engine, start with `gtm-brain`. If you want
the whole function, you are in the right repo.

## The tools you need

| Tool | What for | Required? |
|------|----------|-----------|
| **Python 3.11+** | runs everything | yes |
| **Claude Code** | build the repo by pasting the prompts below | to build it |
| **Anthropic API key** | the reasoning seats (`claude-sonnet-4-6`) | only for real reasoning; heuristics run without it |
| **SQLite** | shared memory (ships with Python) | yes (built in) |
| `pyyaml` | reads `config/*.yaml` | optional (built-in defaults otherwise) |
| **A signal source** | your intent data: vendor, scraper, webhook | to go live (stub included) |
| **A calendar source** | your calls and no-shows: Google Cal, CRM | to go live (stub included) |
| **A delivery channel** | Overloop AI, SMTP, LinkedIn tool | to go live (stub included) |
| **cron** or an agent runtime (Hermes) | runs the standup daily | to automate |
| **Slack incoming webhook** | posts the standup | optional |

## Quickstart (60 seconds, no key, no installs)

```bash
git clone https://github.com/nifinet/gtm-team
cd gtm-team
python run.py --offline
```

You will get a full morning standup: who to reach (ranked, with one skipped),
briefs for today's calls, follow-ups for the accounts that went quiet, no-shows
being recovered, and last week's numbers with a re-weight. That is the whole team
on stub data, with heuristic reasoning. Then:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # add ANTHROPIC_API_KEY
python run.py                 # real reasoning, still dry-run
```

---

# The build, piece by piece

Open Claude Code in an empty folder and paste each prompt. Every step lists the
tools it needs, the prompt, what good looks like, and the shortcut that will bite
you. The prompts produce the files in this repo, so you can read ahead any time.

## Step 0. Project and the safe default

**Tools.** Python, Claude Code.

```text
Create a Python project called gtm-team with:
  core/     (models, memory, adapters contract, an llm helper)
  team/     (one module per seat: prospector, researcher, sequencer, recoverer, reporter)
  adapters/ (stub + real examples)
  prompts/  (judge, draft, brief, report)
  config/   (icp, sequences, signals, team)
  data/     (sample signals, calls, no-shows, history)
  run.py    (the morning standup)
Make `python run.py --offline` the default safe command: it runs the whole team on
fake data with no API key and sends nothing.
```

**What good looks like.** A standup prints and nothing sends. **Where it breaks.**
Making live sending the default; one bad run mails your list before you read it.

## Step 1. The shared core

**Why.** Five agents only behave like a team if they share one memory, one set of
shapes, and one contract with the outside world. Build that first.

**Tools.** Python, `sqlite3` (built in).

```text
In core/models.py define small dataclasses: Signal(account, bucket, summary,
contact, source, ts) with bucket in job/social/company/funding; Verdict; Draft;
Call; NoShow; Brief; StandupItem.
In core/adapters.py define three abstract contracts and nothing else:
  SignalSource.fetch() -> list[Signal]
  Delivery.send(draft, dry_run=True, sequence=None) -> str
  CalendarSource.upcoming_calls() -> list[Call]; recent_no_shows() -> list[NoShow]
In core/memory.py build a single SQLite store every seat shares: accounts,
signals, touches, outcomes; methods record_signal/record_touch/record_outcome,
history(account), last_touch_age_days, touched_no_reply(min,max), stats(days),
and seed_from(path) for the demo.
In core/llm.py write complete_json(prompt_path, payload, fallback, offline, model,
temperature): call Claude, parse strict JSON, and fall back to a Python function
when there is no key or the call fails.
```

**What good looks like.** Every seat will import from `core` and never touch a
vendor SDK. **Where it breaks.** Giving each seat its own database. The shared
record is the whole point; without it you have five scripts, not a team.

## Step 2. The prospector (the gtm-brain loop, as one seat)

**Why.** Decide who is worth a message and draft it. This is sense, judge, act.

**Tools.** Anthropic key (or the heuristic fallback). Your signal source (stub first).

```text
Write team/prospector.py with run(memory, source, delivery, icp, sequences,
weights, offline, dry_run). Sense the new signals and write them to memory.
Cluster by account. For each account, judge it with prompts/judge.md (Claude,
temperature 0) against ICP and history, falling back to a weighted-bucket
heuristic that skips weak, off-ICP signals. For non-skips, draft from the
strongest trigger with prompts/draft.md, hand to delivery (dry-run by default),
and record the touch. Return ranked StandupItem lines.
```

**What good looks like.** A ranked list with at least one skip and a `why_now`
that quotes the trigger. **Where it breaks.** Judging a signal without the memory;
it cannot tell a chased account from a fresh one.

## Step 3. The researcher

**Why.** Nobody should prep a call at 11pm. Brief every call off shared memory.

**Tools.** Anthropic key (or fallback). Your calendar source (stub first).

```text
Write team/researcher.py with run(memory, calendar, icp, offline). For each
upcoming call, pull the account's history from memory and write a one-page brief
with prompts/brief.md (what moved, what we already sent, the one thing to open
on), falling back to a plain template built from the latest signal. Return a
StandupItem per call.
```

**What good looks like.** Every booked call has a brief that opens on something
true and recent. **Where it breaks.** Inventing facts. Ground every line in the
history or say it is thin.

## Step 4. The sequencer

**Why.** The fifth message is the one people skip. Make the cadence depend on a
clock, not a memory.

**Tools.** Your delivery channel (stub first).

```text
Write team/sequencer.py with run(memory, delivery, sequences, offline, dry_run,
min_age_days, max_age_days). Ask memory.touched_no_reply for accounts touched a
few days ago with no reply or meeting, draft a light follow-up that adds one new
angle, send it into the follow_up sequence, and record the touch. Return a
StandupItem per account.
```

**What good looks like.** Accounts that went quiet get exactly one more, on time.
**Where it breaks.** Re-touching accounts you just emailed; honor the min-age
window so fresh prospector touches are left alone.

## Step 5. The recoverer

**Why.** A no-show is a qualified lead with a calendar conflict, not a loss.

**Tools.** Your calendar source and delivery channel.

```text
Write team/recoverer.py with run(memory, calendar, delivery, sequences, offline,
dry_run). For each recent no-show, enrol it into the no_show_recovery sequence
(four touches over a week, two channels, no blame), record the touch, and return
a StandupItem. The cadence itself lives in config/sequences.yaml.
```

**What good looks like.** Every miss is being chased without anyone remembering.
**Where it breaks.** Blame in the copy. Keep all four touches no-fault.

## Step 6. The reporter

**Why.** A report that only records the week is dead weight. Make it tune the team.

**Tools.** Python (or the key for a written summary).

```text
Write team/reporter.py with run(memory, weights, days, offline). Read
memory.stats over the window, lead with the meeting count, then re-weight the four
buckets by win rate (meetings worth more than replies) with a floor so none hits
zero. Return StandupItem lines and the new weights. prompts/report.md writes the
prose version when a key is set.
```

**What good looks like.** Friday's report says what booked and moves next week's
weights toward it. **Where it breaks.** Logging sends but never outcomes; with no
results the weights never move.

## Step 7. The standup runner

**Tools.** Python. Optional Slack webhook.

```text
Write run.py. Load config (icp, sequences, signals, team), seed demo history if
the db is empty, pick the stub adapters, and run the seats in the order from
config/team.yaml. Print a grouped morning standup, one section per seat. Support
--offline, --live, --slack. Default to a dry run.
```

**What good looks like.** One command, one digest, every seat reporting. **Where
it breaks.** Hiding the reasons; print the `why_now` and the brief's `open_on` so
you can act in two minutes.

## Step 8. Go live, one swap at a time

See [`docs/GOING-LIVE.md`](docs/GOING-LIVE.md). Turn on the key, then swap the
signal source, then the calendar, then delivery, with a dry pass between each.
`--live` is the only thing that sends.

## Step 9. Schedule the standup

```bash
0 8 * * *  cd ~/gtm-team && .venv/bin/python run.py --slack >> ~/gtm-team/run.log 2>&1
```

By the time you sit down, the standup is in Slack. Or drop `run.py` into your
agent runtime (Hermes etc.) as a skill.

---

## The reasoning prompts

Four prompts in `prompts/` carry the team's judgment and voice. Tune them without
touching Python (see [`docs/PROMPT-TUNING.md`](docs/PROMPT-TUNING.md)):
`judge.md` (who and why now), `draft.md` (the opener), `brief.md` (the call prep),
`report.md` (the weekly call). Every one returns strict JSON the seats parse.

## Configuration

| File | What you edit |
|------|---------------|
| `config/icp.yaml` | who is a good fit, who is not, your strongest combo |
| `config/sequences.yaml` | the plays and guardrails, plus the no-show recovery cadence |
| `config/signals.yaml` | the four bucket weights (the reporter re-tunes these) |
| `config/team.yaml` | which seats run, in what order, and the sequencer/reporter windows |

## Running it

```bash
python run.py                 # dry run, real reasoning if a key is set
python run.py --offline       # heuristic reasoning, no API calls
python run.py --live          # actually send (real adapters only)
python run.py --slack         # post the standup to Slack
pytest -q                     # the smoke test (or: python tests/test_smoke.py)
```

Sample standup (offline, stub data):

```
PROSPECTOR  ::  who to reach this week
   95  Northwind Logistics  ::  first_touch drafted :: closed a 12M Series A
   ...
        skipped 1 weak / off-ICP account
RESEARCHER  ::  briefs for today's calls
   ·   Northwind Logistics  ::  10:00 call :: brief ready, open on the VP RevOps repost
SEQUENCER   ::  keeping the cadence alive
   ·   Helio Systems  ::  day 5, no reply -> follow-up sent
RECOVERER   ::  no-shows being won back
   ·   Cedar & Co  ::  missed 11:00 today -> 4-touch recovery started
REPORTER    ::  last week, and what to tune
        last 7 days: 14 touched, 1 replied, 1 meeting
        tuning: funding is your hottest bucket, social downweighted
```

## Project layout

```
gtm-team/
├── team/        prospector · researcher · sequencer · recoverer · reporter
├── core/        models · memory · adapters · llm   (shared by every seat)
├── adapters/    stub · overloop_delivery · signals_source
├── prompts/     judge · draft · brief · report
├── config/      icp · sequences · signals · team
├── data/        sample signals · calls · no-shows · history
├── docs/        ARCHITECTURE · GOING-LIVE · PROMPT-TUNING · FAQ
├── tests/       test_smoke.py
└── run.py       the morning standup
```

## Where the humans stay

This does not run the whole of go-to-market, and the parts it skips are the ones
that matter most. The team decides who to contact and writes the first line. It
does not close. It does not build the relationship that makes a buyer choose you a
year later, when the budget finally lands. The team is very good at getting you
into the room. It has nothing to say once you are in it. So the people you would
have spent on the grind go where they were always worth more: the call, the trust,
the close.

## The full version: MAX

This repo is the team you wire up yourself. **MAX (https://yourmax.ai) is the same
idea with the seams hidden, and the full power behind it.** Instead of five
modules you maintain, MAX is an agent you talk to, with the five jobs running as
talents that work together: **Scout** finds the accounts that moved, **Strategist**
decides who and why now, **Messenger** writes and runs the outreach across email
and LinkedIn, and **Coach** keeps the whole thing improving. It plugs into the
tools you already use (LinkedIn, HubSpot, Gmail, Crunchbase, Slack) and runs on
signal-led routines end to end, backed by ten years of buyer-vendor matching data
you cannot pull from a public API.

Build the team to understand the machine. Run **MAX** when you want the machine
run for you → **https://yourmax.ai**

---

*Built by [@nifinet](https://x.com/nifinet). MIT licensed. A reference skeleton,
not Sortlist's internal stack. The prospector seat is
[gtm-brain](https://github.com/nifinet/gtm-brain); this is the team around it.*
