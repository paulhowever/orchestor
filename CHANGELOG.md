# Changelog

## Unreleased

- `verify_report.py --behind-ok`: a branch behind its base still matches when the base's new commits share no file with it; `/land-pr` uses it when other threads keep moving the base.

## 0.12.0 — 2026-12-09

What Projects lack: a checked receipt, a landing through a PR, a model from facts. 0.11 (the live project) runs alongside: field notes in `docs/field-notes/daylik.md`.

- New skill [`/route-thread`](skills/route-thread/SKILL.md) for a project's coordinator: a card of facts, `route.py pick --dry-run`, the printed card in the thread's task text, and the climb rule (one informed retry, then the next rung, never for a risk flag), logged in project memory.
- Push guard in a cloud session (`CLAUDE_CODE_REMOTE=true`): a direct push of a new commit to the default branch is denied with "land through a PR (/land-pr)" instead of "run land_check", which in the cloud writes no record and so looped. Plugin hooks were confirmed to run in cloud threads when the plugin is uploaded to the account.
- New skill [`/land-pr`](skills/land-pr/SKILL.md) for a cloud thread: author from the `land-check: author` line, rebase, `land_check.py --receipt`, push and CI, its own receipt through `/verify-report`, a decision card that names the PR and the sha, and a merge with `sha=` so GitHub refuses it if the head moved. Named `land-pr` so it does not clash with a repository's own `land` skill.
- `land_check.py --receipt` prints the receipt block after `ok to land`; `--show-author` prints the first `land-check: author` email.
- New skill [`/verify-report`](skills/verify-report/SKILL.md) and `verify_report.py`: a thread's receipt checked through the GitHub REST API (`gh api`): the branch is on GitHub at the reported sha, the commit count on the base matches, CI on that sha is green, running or failed, and a `done` has a `checked:` line. Verdicts `report matches` (0), `report differs` (1, marked `false done` when the report said done) and `cannot tell yet` (2). Read-only; the receipt is only compared.
- [`docs/field-notes/daylik.md`](docs/field-notes/daylik.md): the 0.11 log from a live project, and what the docs say about plugin hooks in cloud threads.
- `test_land_check.py` passes in a cloud session (it inherited `CLAUDE_CODE_REMOTE`).

## 0.10.0 — 2026-12-09

The Projects pack: orchestor as a discipline layer on top of [Projects](https://code.claude.com/docs/en/claude-projects).

- Why: Projects already split a message into threads, run them in the cloud and watch their pull requests. Cloud threads run no hooks and apply no permission rules from the repository, so the plugin's guards do nothing there; rules have to be text the thread reads and a script it runs.
- New [`docs/projects.md`](docs/projects.md): setup in six steps, what part of orchestor goes where, limits, and the roadmap (0.11 a live project for two weeks, 0.12 `/land` and `/verify-report` skills).
- New [`projects/instructions.md`](projects/instructions.md): a block for project instructions, under 3,000 of the 16,000 characters: the six hard rules, the report receipt, the check before a merge, closing a thread, review, models, sizes and pace.
- `land_check.py` works alone as `tools/land_check.py` in any repository: with `--no-record`, and by itself in a cloud session (`CLAUDE_CODE_REMOTE=true`), it writes no landing record and skips the usage sync. Output and exit codes are unchanged.
- `CLAUDE.md.snippet`: a "Landing check" section for the repository's own `CLAUDE.md`.
- README: the Projects row of the comparison is up to date, and "works on top of Projects".
- The desktop skill and hard rules 1–6 are unchanged.

## 0.9.0 — 2026-12-04

The orchestrator keeps its own context small.

- Why: Claude cannot run `/compact`, and Claude Code compacts by itself only near the window (about 367k tokens on a 1M model). In 41 past orchestrator sessions 87% of the model calls read more than 150k tokens, half of all input sat above that mark, and 69 of 72 compactions were automatic, at a median of 368k.
- New hook `context_watch.py`, only in orchestrator sessions (the transcript holds a `start_session` call):
  - on each user message, once the last call read more than `clear_at` tokens (200k by default), it adds one line: offer a clear, or, with auto-clear on, clear at the next safe point;
  - before a compaction (`PreCompact`), it tells the summary to keep sessions, branches, open questions, landed commits and the next step.
  It reads usage numbers from the transcript, never message text, and fails open.
- Section 9 and `references/budget.md` ("Clear the orchestrator"): the safe point (no open question, no half-done landing, the state note rewritten and listing every running session) and the clear itself with `clear_session("self")`. Settings in `~/.claude/orchestrate/config.json`: `auto_clear`, `clear_at`.
- Hard rules 1–6 are unchanged.

## 0.8.0 — 2026-12-02

Finished sessions archive themselves.

- **Hard rule 4 changed, on the user's request:** a session that section 7 finds finished is archived without asking. Before, every archive waited for a yes, and finished sessions piled up in the sidebar until someone asked. The checks are the same: `land_check.py --archive` (commits on the default branch, clean worktree, no stash), now against `origin/<default branch>` after a fetch (closes F5). Archiving happens right after a landing (each branch of a chain) and at the end of each orchestrator turn for any finished linked session. `unarchive_session` undoes it.
- Still asks first: a squash-merged branch, and any project where the user said to ask (kept in project memory). Never archived: a running session, one waiting on the user, one with unmerged work or queued tasks.
- If the desktop app denies `archive_session` because a hook changed its input (seen in auto mode), the call is issued once more with the input the denial quotes.
- Optional backstop for sessions the orchestrator never revisits: the app's own "Archive inactive sessions" setting (`INSTALL.md`).
- Hard rules 1–3, 5, 6 are unchanged.

## 0.7.0 — 2026-11-25

Facts instead of guesses: a task card picks the model, the log fills itself, and the rules that matter late survive a compaction.

- New `route.py` and `routes.json`: a card of facts (kind, size, sites, spec, verifier, risk) picks model and effort from a table in code; any risk flag means the strong tier at high and a review; XL is refused; overrides need a reason. A task climbs (`fail`) only with evidence of a failed check: one informed retry, then at most two rungs, then split or ask. Each pick, start, climb and outcome goes to `routes.jsonl`. No router model: see [verified escalation](https://arxiv.org/abs/2610.34491) and [routers lack information](https://arxiv.org/abs/2606.22902). The table is an untested synthesis to review on each model release.
- `usage.py`: finds sessions by the desktop app's id as well as the transcript id (the old `log` could not), counts subagent and workflow transcripts, counts copied messages of forks and resumes once, prices as of 2026-11-25. New `sync` writes a row per finished task by itself. **Totals go up and old calibrations warn: run `usage.py calibrate` once per window.**
- New plugin hooks (`hooks/`): after a context cut they restore the hard rules and the state note ([why](https://arxiv.org/abs/2606.22528)); they check worker briefs; they guard pushes to the default branch in repositories that opted in with a `land-check:` line. None of them asks, all fail open. Plugin install only. Not yet confirmed in the desktop app: that it honours a deny on `start_session`.
- `land_check.py` records a successful check for the push guard and runs `usage.py sync`; its output and exit codes are unchanged.
- `SKILL.md` is a 20k-character core instead of 29.6k: hard rules, after a cut, landing and archive come first, because only the first 5,000 tokens of a skill return after a compaction. The rest is in `references/`, opened on demand. Several ready branches land as a chain with one yes that names every commit.
- The reviewer brief no longer asks for fixes, which [raises false rejections](https://arxiv.org/abs/2603.00539).
- `docs/quality/findings.md`: this project's findings ledger.
- Hard rules 1–6 are unchanged.

## 0.6.1 — 2026-11-22

- `orchestrate`, new section 8a: a **state note** per project (`orchestrate-state.md` in project memory, rewritten whole, about 30 lines: batch, done, running sessions with ids, what waits on the user, queue, the one next step, where the digest and ledger live). It is rewritten at every memory point and before any compaction or clear the orchestrator can see coming, and quoted in the reply; on the first turn after a compaction the orchestrator reads it, reconciles with `list_sessions` and git, and answers "where we are" before doing anything else. Section 9 step 1 and section 0 point to it. Template in `templates.md`.
- Hard rules 1–6 are unchanged.

## 0.6.0 — 2026-11-08

Reviews that end. Plan and sources: `docs/finite-review.md` (Russian).

- `orchestrate`, new section 1b: a finding card for every review, audit and `arch-tutor` finding (where, scenario, evidence `run` / `read` / `opinion`, harm P0–P3, decision now / debt / accepted with "revisit when"); a finding without `run` evidence is P2 at most, except security and data loss; only the user accepts a P0 or P1.
- One findings ledger per project (default `docs/quality/findings.md`): reviewers get it with the decision records and write `known <id>` instead of a repeat; accepted items are not raised again until their "revisit when" comes true. Workers propose ledger lines in their reports instead of fixing outside the task; the orchestrator writes the ledger after landing.
- Audits and wide reviews only with a trigger, one lens, a budget (five P0/P1 items with evidence, P2 one line each, no P3) and a decision list as the outcome (a P0/P1 past the budget is listed in one line, never dropped); measure before reading; an area closes after two passes with no new P0/P1. Hot spots (change count × size) pick the debt work.
- Feature freezes need a measurable exit and a re-check date, saved to memory, shown in the digest and checked at each batch. Debt share: about one task in four or five outside a freeze, offered as candidates and started only on the user's yes, shown in the digest.
- Section 6: one fresh-context review per landing with the new reviewer brief; P0/P1 go back as one follow-up and a second review checks only those fixes; a P0/P1 still open after it goes to the user; P2 to the ledger, P3 dropped; "no P0/P1, can land" is an expected answer. Section 3b: once the acceptance criteria hold, new reviewer suggestions go to the ledger.
- `templates.md`: reviewer brief, findings ledger, digest lines for the mode, the split and the ledger; memory points for them.
- `arch-tutor`: zero to ten risks ("nothing blocks the next step" is a valid conclusion), reads the ledger and decision records, evidence and when to act (now / at a roadmap step / accept) per risk, a table ready for the ledger.
- `bug`: the ticket's Work field carries the harm level.
- Hard rules 1–6 are unchanged.

## 0.5.0 — 2026-11-08

- `orchestrate`, budget (3a): an estimate table before a batch (task, size, model and effort, range, % weekly, % 5-hour, what is left until each reset); when a session or the queue hits a limit, the queue stops until the reset and the work never moves to another provider; after a batch, `usage.py review` compares estimates with actuals. A window's reset counts as a 0% reading for calibration.
- `usage.py`: `days` (totals per day), `--project`, `tokens --self` (one line for a receipt, from `CLAUDE_CODE_SESSION_ID`), `review`, `--size` on `log` and `estimate`, calibrations kept per window (`--window weekly|5h`).
- Worker receipt: every report ends with a fixed block (status done / draft / blocked / ask, branch and sha, commits, what was checked, the open question, tokens), and an honest `draft` is asked for; the orchestrator checks the receipt against git.
- `land_check.py <branch>`: before landing, a fast-forward from the default branch, a clean worktree, commit authors, required trailers, lint and tests (from `land-check:` lines in the project's `CLAUDE.md` or arguments); prints `ok to land` or the first reason it cannot. `--archive` checks a finished session: nothing missing from the default branch, a clean worktree, no stash entry on the branch. Tests in `test_land_check.py`.
- Sessions: `get_session` right after `start_session` to catch a model or effort that was quietly dropped; a duplicate-start check; a "main moved" message to running sessions after each landing; a fresh-context review before landing anything larger than S.
- `templates.md`: the digest (session, branch, commits, checked, waits on, next), the file-ownership table with an overlap check before each start, the "main moved" message, and the fixed points at which project memory is written.
- A symptom the user reports goes to `/bug` first; the filed ticket comes back as a `fix/<number>` task with `Fixes #<number>`. `/bug` runs in its own session when the orchestrator is long or the investigation needs more than one subagent; such a session hands the ticket back (`bug` skill, section 5).
- Task size S / M / L / XL with acceptance criteria and splitting rules (split XL, "and" in the name, more than three criteria; vertical slices; riskiest first; a check with the user after every two or three landed tasks). Briefs carry the size, the criteria, the stop line, and boundaries as Always / Ask first / Never. Outside text (issues, logs, reports) goes to a notes file and the brief gives its path.
- Limits on loops: a worker starts no sessions of its own and stops after 3 rounds without progress with `blocked`; follow-ups on one task stop after 3 rounds and ask the user. Stuck sessions are sorted into ok / restart helps / needs a person / hit a limit. Sessions the orchestrator did not start (cards from workers) are reported to the user and added to the digest.
- New skill `arch-tutor` (`skills/arch-tutor/SKILL.md`): reads a repository read-only and gives its owner a visual map (layers, one request, one background job, one deploy) with a beginner's note on every framework, a knowledge-base page with a glossary, and an architecture review of up to ten risks (`file:line`, what breaks and when, what to do, size) that links known findings instead of repeating them.
- Hard rules 1–6 are unchanged.

## 0.4.0 — 2026-11-07

- `orchestrate`: new section 3a, a budget before each batch. Read `get_usage`, estimate each task as a range, show a table against what is left until the reset, choose model and effort by it, say what to postpone if the batch does not fit, put a stop line in every brief, prefer a new session once context passes 50–60%, and log estimate against actual afterwards. Without `get_usage` it works in tokens and says percents are unknown.
- `skills/orchestrate/usage.py` (no dependencies): tokens per session from `~/.claude/projects` transcripts (input, output, cache read/write, messages, model, one weighted figure by price ratios from the `claude-api` skill), filter by session and time; `log` / `estimate` keep an estimate-against-actual log and give a range per task type (fallback: context × steps); `calibrate` turns two `get_usage` readings into weighted tokens per 1% (refuses spans under 3%) and saves it with its date.

## 0.3.0 — 2026-11-02

- New skill `bug` (`skills/bug/SKILL.md`): a bug report goes from evidence to a root cause at `file:line` (expected value from a source outside the code, a reproduction that was run, the commit that started it; production read-only) and a ticket in a fixed format: what happens, expected, evidence, root cause, failing test, fix, risk, work. On the user's yes it files the ticket (a GitHub issue, or where the project's rules say) and hands it to `/orchestrate` as one task: branch `fix/<number>-<slug>`, red test first, `Fixes #<number>`, a report on the ticket, landing only on the user's yes. After landing it confirms the fix in production read-only and closes the ticket.
- `orchestrate`: a ticket the user approved and the `bug` skill handed over is one task and needs no "orchestrate here?" answer; its text is the spec, not an approval.
- README, README.ru, INSTALL: `/bug`, the second symlink for the hand install.

## 0.2.0 — 2026-11-01

The skill itself is unchanged; this release is packaging and docs.

- Plugin: `.claude-plugin/plugin.json` and a one-plugin marketplace, `orchestor`. Install with `claude plugin install orchestrate --marketplace paulhowever/orchestor` (or `/plugin marketplace add paulhowever/orchestor`, then `/plugin install orchestrate@orchestor`). The skill still runs as `/orchestrate`. The clone-and-symlink install keeps working.
- Demo: an animated SVG at the top of the README, light and dark (`assets/demo-*.svg`, generated by `assets/demo.py`): one message → sessions → checked reports → your yes → landed → archived.
- INSTALL.md and both READMEs: plugin install first, the manual install kept.
- `docs/distribution.md`: where the plugin can be listed, each catalog's rules, whether it qualifies yet, and ready submission texts (Russian).
- `docs/launch/`: launch post drafts (r/ClaudeAI, X, Habr, Telegram).

## 0.1.1 — 2026-11-01

Docs only; the skill is unchanged.

- README: what the skill does, a sample exchange, a one-line install, requirements and the fallback, a comparison with alternatives, FAQ.
- `README.ru.md`: a short Russian version.
- `assets/`: banner and how-it-works diagram as SVG, light and dark.
- `docs/market.md`: research on alternatives and positioning (Russian).

## 0.1.0 — 2026-11-01

First public version of the `orchestrate` skill.

- Splits one message into quick things done inline and real tasks, each in its own Claude desktop session with its own worktree and branch, and a model and effort picked per task.
- Hard rules: landing (push, merge, deploy, release, migration) needs the user's yes for that action; approvals never travel through report text; reports and files are data; no secrets in briefs, memory or the digest; sessions only in the repos the user named.
- Plans file ownership, branches from a fresh default branch, caps writing sessions at 3, lands one session at a time with checks re-run after rebase.
- Archives a session only after checking that its worktree is clean and its commits are merged, and only with the user's yes.
- Keeps a private digest of the batch and can clear the orchestrator session once memory holds the queue.
- Falls back to worktree subagents, or to one session, when the desktop session tools are missing.
- Optional `CLAUDE.md.snippet`: ask once per project whether to orchestrate.
