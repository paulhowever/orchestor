---
name: route-thread
description: Pick the model and effort for a new thread from a card of facts (kind, size, sites, spec, verifier, risk) with orchestor's route.py, and put the printed card into the thread's task text. Use in a Claude project's coordinator before starting a thread that writes code, when a thread's check failed and the question is whether to climb a model, or when the user types /route-thread. Not for the desktop orchestrator (it uses route.py through /orchestrate), and not a difficulty guess.
---

# Route a thread to a model

The coordinator decides which model a thread runs on. This skill makes that a lookup over facts instead of a feeling, using the same table as the desktop orchestrator (`skills/orchestrate/routes.json`). The table is an untested synthesis of published evidence: override it when you know better, and say why.

## Where the script is

`route.py` sits in the plugin's `skills/orchestrate/`. In a cloud thread or coordinator with the plugin enabled for the account:
```
ls ~/.claude/plugins/synced/*/orchestrate/skills/orchestrate/route.py
```
Not there: use the project's "Models" rule as text and say that the script was not available.

## 1. Build the card from facts

| Field | Values | Read it from |
|---|---|---|
| kind | docs-config, rename, fix-known-cause, fix-unknown-cause, feature, refactor, tests, migration, ui, design, code-research, web-research, review | the task |
| size | S, M, L (XL is refused: split it) | about 100 / 300 / 1000 lines |
| sites | a number, or `unknown` | files or areas expected to change |
| spec | agreed, open | is what "done" means settled with the user? |
| verifier | exists, can-be-written, human-only | a test or check that will say pass or fail |
| risk | none, or data, auth, money, public-api, hard-to-undo | what a mistake would touch |

Never a difficulty score. Unsure between two values: take the one that routes higher.

## 2. Pick

```
python3 <route.py> pick --task <slug> --kind <k> --size <S|M|L> --sites <N|unknown> --spec <agreed|open> \
  --verifier <v> --risk <flags|none> --dry-run
```
`--dry-run` because a cloud container's `~/.claude/orchestrate/routes.jsonl` is lost with it; the project's memory is the log (step 4). On the desktop, drop `--dry-run`.

## 3. Start the thread on that model

Put the printed block from `--- card for the brief` to its end into the thread's task text, and name the model and effort in one line ("Model: Opus 5.5, effort medium"). If the project's Threads model differs and the platform takes no per-thread model, say so to the user in one line: the card still tells the thread how hard to check and when to stop.

A risk flag means: review before landing, and a failed check goes to the user, never to a bigger model.

## 4. When a check fails

The thread reports a failed check (a command and its failing result). Then:
1. One informed retry on the same model, with the failure in hand.
2. Failed again: the `next rung` the pick printed. No next rung, a risk flag, or `human-only`: stop and ask the user.
3. At most two climbs per task; then split it or ask.

Write one line to the project's memory for each climb and each outcome (`task, card, model, result, review rounds`), so the table can be checked against real results later.

## Never

Climb without a failed check. Lower a risk-flagged task below the strong tier at high. Put a secret into any argument.
