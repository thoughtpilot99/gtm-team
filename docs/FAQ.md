# FAQ

**How is this different from `gtm-brain`?**
`gtm-brain` is one outbound loop (sense, judge, act, learn). `gtm-team` is the
whole GTM function: five seats covering prospecting, call research, follow-up,
no-show recovery, and weekly reporting, all sharing one memory. The prospector
seat *is* the gtm-brain loop, now one teammate of five. Brain first, team around
it.

**Is this the stack Sortlist runs?**
No. It is a clean, open-source skeleton you can read in one sitting and bend to
your own market. The full managed version is MAX (https://yourmax.ai).

**Do I need an API key to try it?**
No. `python run.py --offline` runs the entire team on stub data with heuristic
reasoning and zero dependencies. Add `ANTHROPIC_API_KEY` for the real seats.

**Why does the demo seed history?**
So a fresh clone shows every seat with something to do (the sequencer needs
accounts that went quiet; the reporter needs outcomes). The seed only loads when
the database is empty, so it never fires in real use.

**Can it send on its own?**
Only with `--live`. Everything defaults to dry-run. Read the standup for a week
first.

**Where do I start if I do not want all five seats?**
Comment seats out of `config/team.yaml`. Most people start with prospector +
researcher, then add the sequencer once the first touches are landing.

**What does it cost to run?**
A small team on this shape runs for roughly a few hundred dollars a month in
tokens. The reasoning seats are a handful of short Claude calls per account per
day.

**Why four signal buckets?**
So the prospector can score wildly different sources on one scale. Add sub-types
inside a bucket; do not add a fifth without a real reason.

**The reporter re-weighted a bucket to almost nothing. Is that a bug?**
No. That is the team learning that the bucket has not booked meetings lately. The
floor keeps it above zero so it can recover if it starts converting again.
