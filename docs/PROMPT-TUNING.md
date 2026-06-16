# Tuning the prompts

The build prompts in the README run once. These four run on every standup, so
this is where you spend your tuning time. They live in `prompts/` as plain files
so you can edit the team's judgment and voice without touching Python.

## prompts/judge.md (the prospector decides)

Tune it when:
- **It says yes too often.** Tighten the scoring bands, make the skip rule louder,
  add real not-fit examples from your market.
- **why_now reads generic.** Add a one-line example of a good `why_now` per bucket.
- **It ignores history.** Add: "two prior touches, no reply, drop 20 and nurture."

## prompts/draft.md (the prospector and sequencer write)

Tune it when:
- **Drafts sound templated.** Strengthen "open on the trigger", add a before/after.
- **The voice is off.** Paste three of your own best openers as the house style.

## prompts/brief.md (the researcher preps)

Tune it when:
- **Briefs are vague.** Force "open_on" to be one specific, recent, true thing.
- **It invents facts.** Repeat the "ground every line in the history" rule and add
  "if a field is unknown, write unknown".

## prompts/report.md (the reporter summarizes)

Tune it when:
- **The summary buries the meeting count.** Lead with meetings, always.
- **The tuning is timid.** Tell it to move weights hard toward what booked.

## Keep the JSON contracts

Each prompt ends with a strict JSON shape. `core/llm.py` parses it, and the seats
read specific keys. If you change a key, change the seat that reads it.

## Model and temperature

Default `claude-sonnet-4-6`. Judge and brief run at temperature 0 (you want
consistency); the drafter runs warmer (a little life in the copy). Both are
arguments to `core.llm.complete_json`, so override per call.

## A/B the drafter

Outcomes carry a `prompt_variant`. Copy `draft.md`, tag touches with the variant,
log outcomes, and compare reply rates once each has a real sample. Keep, kill,
repeat.
