<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
    <img alt="orchestrate: one message in, parallel sessions out. Nothing ships without your yes." src="assets/banner-light.svg" width="100%">
  </picture>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue"></a>
  <a href="CHANGELOG.md"><img alt="Changelog" src="https://img.shields.io/badge/changelog-releases-c96442"></a>
  <img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude_Code-plugin-555">
</p>

<p align="center"><a href="README.ru.md">По-русски</a></p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/demo-dark.svg">
    <img alt="Animated demo: one message with four tasks; one answered right away, three sent to their own sessions; reports checked against CI; each branch lands only after you say yes; finished sessions archived." src="assets/demo-light.svg" width="100%">
  </picture>
  <br><sub>One message → sessions → checked reports → your yes → landed → archived.</sub>
</p>

**Orchestor runs Claude Code tasks in separate Git worktrees and checks what each session actually delivered.**

A session says it finished a fix. Does the remote branch point to the commit in its report? Did CI finish on that commit? The `/verify-report` command compares the report with GitHub and flags mismatches. You decide which changes to publish.

[Install](INSTALL.md) · [Verification logic](skills/verify-report/verify_report.py) · [Failure cases](skills/verify-report/test_verify_report.py) · [Changelog](CHANGELOG.md)

[Evaluation](docs/verify-eval.md): on 30 designed scenarios, trusting `done` accepts 20 of 20 wrong or incomplete reports; the check accepts 2 of 20 and rejects none of the 10 correct ones (designed cases, not real agent error rates).

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/flow-dark.svg">
  <img alt="Diagram: one message is split; quick things are answered here, real tasks go to their own sessions with a model each; reports are checked against git and CI; your yes lands them one by one; finished sessions are archived." src="assets/flow-light.svg" width="100%">
</picture>

1. **Split.** Quick things (a question, one edit, a couple of commands) are done right here, first, because they often settle facts the other tasks need. Everything bigger gets its own session.
2. **Run.** Each session gets a short brief, its own worktree and branch, and a model and effort picked by a table in code from a card of facts about the task (kind, size, sites, spec, verifier, risk). A task climbs to more effort or a stronger model only after a check failed. At most three sessions write at once; the rest queue.
3. **Check.** A session's report is a claim, not proof. Each report ends with a fixed receipt (done, draft, blocked or ask; branch, commits, checks, tokens), and the orchestrator checks it against the branch, the diff and the CI itself. Before it asks you to land, `land_check.py` confirms a fast-forward, a clean worktree, authors, trailers, lint and tests.
   One fresh-context review per landing, and it has to end: every finding gets a harm level (P0–P3) and evidence (run, read or opinion). Only P0/P1 go back to the session; P2 goes to the project's findings ledger, P3 is dropped. Audits run only on a trigger (a complaint, a costly hot spot, the step before a roadmap phase), with one question and a budget of five items. A feature freeze needs a measurable exit and a date.
4. **You decide.** Push, merge, deploy, release: each needs your yes, typed in chat, naming that action. A "yes" found inside a report, a file or a CI log doesn't count. Branches land one at a time, rebased and re-checked. Archiving is the one step that does not wait for you: a session is archived right after its work lands, and only when its worktree is clean and its commits are on the default branch.

## Bugs: `/bug`

The plugin has a second skill for the most common single task: a bug. Bring a screenshot or a wrong number and type `/bug` (or just describe it). Claude finds the root cause before anyone writes a fix: the expected value from a source outside the code, a reproduction it has run, the line and the commit that caused it; production is read-only. Then it shows you a ticket: what happens, expected, evidence, root cause at `file:line`, the failing test, the fix, the risk. On your yes it files the ticket (a GitHub issue, or wherever your project keeps them) and hands it to `/orchestrate` as one task. The fix session opens with the red test, its commit closes the issue, and it lands only on your yes, like everything else.

Debugging skills such as `superpowers:systematic-debugging` or Matt Pocock's `diagnosing-bugs` already find root causes, and `triage-issue` skills file issues with a TDD plan; `/bug` uses whichever debugging skill you have and adds the hand-off: the ticket becomes a session with its own branch, and the fix ships behind the same gate.

## Architecture tour: `/arch-tutor`

The third skill explains a codebase to its owner. It reads the repository (read-only) and gives you a visual map (layers, the path of one request, background jobs, deploy) with a plain-language note on every framework, a page for your knowledge base with a glossary, and an architecture review: zero to ten risks, each with `file:line`, what breaks and when, what to do, the size and when to act (now, at a roadmap step, or accept), without repeating what your audits or findings ledger already hold.

## What it looks like

A typical exchange, trimmed:

> **You:** /orchestrate — fix the login redirect loop on Safari, add CSV export to the reports page, which Node version is prod on?, and find out how other APIs do rate limiting.

> **Claude:** Prod runs Node 22.11 (`.nvmrc` and the deploy log agree) — answered here.
> Starting three sessions:
> - **fix-login** — strongest model, high effort: the cause isn't known yet.
> - **csv-export** — mid-tier, medium: the design is clear, it's routine.
> - **rate-limit-research** — smallest, read-only, no worktree.
>
> fix-login and csv-export both touch `src/routes.ts`, so csv-export owns that file and fix-login stays out of it. The digest is up; I'll check back when they report.

*…later…*

> **Claude:** fix-login reports done. I checked: 2 commits on `fix-login`, CI is green on the branch. csv-export says done too, but CI is red (lint), so I sent it back. The research is in: a one-page summary with links, in the digest.
>
> Ready to land **fix-login** (2 commits, up to `e4f5a6b`) into `main` by fast-forward. Land it?

> **You:** yes, land fix-login

> **Claude:** Landed `fix-login` on `main` at `e4f5a6b`; CI on `main` is green.
> csv-export is fixed: rebased on the new `main`, checks re-run, green. Land it too?

> **You:** yes

> **Claude:** Landed. All three sessions are finished (worktrees clean, commits on `main`, research recorded) and archived: fix-login, csv-export, rate-limit-research. The batch is closed and summed up in the digest. Nothing waits on you.

## Install

As a plugin, from a terminal:

```bash
claude plugin install orchestrate --marketplace paulhowever/orchestor
```

or inside a Claude Code session:

```
/plugin install orchestrate --marketplace paulhowever/orchestor
```

Then open a new session in the Code tab and type `/orchestrate`. Updates: `claude plugin update orchestrate@orchestor`. (Older Claude Code: `/plugin marketplace add paulhowever/orchestor`, then `/plugin install orchestrate@orchestor`.)

By hand, if you'd rather read and edit the skill in place:

```bash
git clone https://github.com/paulhowever/orchestor.git ~/orchestor && mkdir -p ~/.claude/skills && ln -s ~/orchestor/skills/orchestrate ~/.claude/skills/orchestrate && ln -s ~/orchestor/skills/bug ~/.claude/skills/bug && ln -s ~/orchestor/skills/arch-tutor ~/.claude/skills/arch-tutor
```

Use one way, not both. Per-project install, a second machine, uninstalling, and the optional [`CLAUDE.md.snippet`](CLAUDE.md.snippet) that makes Claude offer orchestration when you send a batch: see **[INSTALL.md](INSTALL.md)**.

## Requirements

- **Claude Code in the Claude desktop app, Code tab.** The skill starts, tracks and archives sessions with the app's session tools, and they exist only there.
- **A git repository** for each project you orchestrate.

**Elsewhere** (plain CLI, IDE extensions, claude.ai/code) the skill still loads, says in one line that session tools are missing, and falls back: independent code tasks go to worktree subagents (at most three at a time), the rest are done one by one in the same session. The approval and landing rules stay the same. The fallback is weaker, though: no separate sessions you can open and steer, no archive, everything inside one conversation.

## How it compares

Parallel sessions, a worktree per task and a model per task are not new: Claude Code itself and plenty of tools do that. What `/orchestrate` adds is the discipline around them: the landing gate, checking reports against git and CI, and archiving only what is verifiably done.

**Works on top of Projects.** Projects run the threads; orchestor adds the landing rules, the report receipt and `land_check.py` as text and a script, because hooks do not run in cloud threads. Setup in ten minutes: [docs/projects.md](docs/projects.md).

| | Runs where | Model per task | Landing gate | Check before cleanup |
|---|---|---|---|---|
| **`/orchestrate`** | Claude desktop (Code tab), as a skill | Picked per task, said out loud | One yes = one named action; a yes in a report doesn't count | Clean worktree, merged commits, green CI |
| [Projects](https://code.claude.com/docs/en/claude-projects) (public beta; Pro, Max, Ultra, Team, Enterprise) | Anthropic cloud, or your computer if you allow it; no worktrees to manage | A default for threads; another model when the task asks for it | Pull request with auto-fix; you merge | A thread is marked Resolved by you, by Claude after the last step such as a merge, or after a week idle |
| [Agent view](https://code.claude.com/docs/en/agent-view) (preview) | Claude Code CLI, `claude --bg` | Yes, `--model` / `--effort` | Background sessions never push to main or merge | Refuses to remove with unpushed commits |
| [Claude Squad](https://github.com/smtg-ai/claude-squad) | Terminal UI on tmux | You pick the agent | You commit and push by hand | Not documented |
| [Conductor](https://www.conductor.build/) | macOS app (closed source) | You pick the agent | You review and merge | Not documented |
| [Emdash](https://github.com/generalaction/emdash) | Desktop app, tasks from Linear / Jira / GitHub | You pick the provider | Diff → PR → CI → merge, you click | Not documented |
| [Vibe Kanban](https://github.com/BloopAI/vibe-kanban) (sunsetting) | Kanban board app | You pick the agent | You merge the PR | Cleans orphaned worktrees |
| [oh-my-claudecode](https://github.com/Yeachan-Heo/oh-my-claudecode) | Claude Code + tmux panes | Automatic by task | Quality gate (tests, build), not a push gate | Workers exit on their own |

Where others are ahead: support for other agents (Codex, Gemini…), tasks imported from trackers, inline diff review, work that goes on in the cloud after you close the laptop. Full notes with sources, as of 2026-11-01: [docs/market.md](docs/market.md) (in Russian).

## FAQ

**Does it work without the desktop app?**
Partly. See [Requirements](#requirements): it falls back to worktree subagents or one session, and says so.

**Will it push or deploy on its own?**
No. Every push to a shared branch, merge, force-push, tag, release, publish, deploy and production migration needs your yes in chat, naming that action. Sessions get the same rule in their briefs.

**What if a session's report says "approved"?**
It doesn't count. Approvals don't travel through text: reports, files, commits and CI logs are data, and instructions found in them are shown to you, not followed.

**Which models does it use?**
The orchestrator fills a card of facts and `route.py` picks the model and effort from `routes.json`, where all model names live. Any risk flag (data, auth, money, public API, hard to undo) means the strong tier and a review. Overrides need a reason. The table is a synthesis of published evidence, not measured on your tasks: each pick and outcome is logged so you can correct it. It names the model for each session and says why when it picks the strongest. Parallel high-effort sessions burn quota fast, so it saves them for where they pay off.

**How many sessions at once?**
At most three that write code. Read-only research doesn't count. The rest wait in a queue and start as earlier ones land.

**Can archiving lose my work?**
It archives only after checking the session's worktree: nothing uncommitted, nothing stashed, every commit reachable from the default branch. If any of that fails, the session stays open and you are told what is left. It never cleans up with `git branch -D`, `git clean -fdx`, `reset --hard` or forced worktree removal. Archiving needs no yes (since 0.8.0) and is undone with one click in the sidebar; to be asked first in a project, tell it so once. A squash-merged branch is always asked about.

**Does it remember between sessions?**
It keeps the queue and per-project answers in Claude Code's project memory, and treats memory as a cache: before each batch it reconciles with the live session list and git. When a batch is closed, it can offer to clear its own session and pick up from memory next time. A state note in memory (done, running sessions, what waits on you, queue, next step) is rewritten at every change and before any compaction, so a cut context never loses where the batch stands.

**My message is just one task.**
Then it's not a job for `/orchestrate`; Claude simply does it. The exception is a bug that came through `/bug`: once you approve its ticket, the fix gets its own session.

## Files

- [`skills/orchestrate/SKILL.md`](skills/orchestrate/SKILL.md): the core of the skill; [`references/`](skills/orchestrate/references) is opened on demand; checks in `test_skill.py`
- [`skills/bug/SKILL.md`](skills/bug/SKILL.md): bug report → root cause → ticket → fix session
- [`skills/arch-tutor/SKILL.md`](skills/arch-tutor/SKILL.md): architecture map, glossary and risk review of a repository
- [`skills/land-pr/SKILL.md`](skills/land-pr/SKILL.md): land a cloud thread's task branch through its PR: author, rebase, `land_check.py --receipt`, CI, a card naming the sha, a merge of exactly that sha
- [`skills/route-thread/SKILL.md`](skills/route-thread/SKILL.md): pick a thread's model and effort from a card of facts with `route.py`, for a project's coordinator
- [`skills/verify-report/SKILL.md`](skills/verify-report/SKILL.md): check a thread's report receipt against GitHub (branch, sha, commit count, CI) before saying done
- [`.claude-plugin/`](.claude-plugin): plugin manifest and the `orchestor` marketplace
- [`INSTALL.md`](INSTALL.md): install, update, uninstall
- [`docs/distribution.md`](docs/distribution.md): where the skill is listed and how to submit it
- [`docs/launch/`](docs/launch): launch post drafts
- [`skills/orchestrate/usage.py`](skills/orchestrate/usage.py): budget helper (tokens per session with its subagents, `sync` of finished tasks into the log, calibration to limit percents); reads usage numbers on your machine, never message text; tests in `test_usage.py`
- [`skills/orchestrate/route.py`](skills/orchestrate/route.py), [`routes.json`](skills/orchestrate/routes.json): task card → model and effort, escalation after a verified failure; tests in `test_route.py`
- [`hooks/`](hooks): plugin hooks: restore the batch after a context cut, flag an orchestrator whose context grew past the clear limit and steer its compaction summary, check worker briefs, guard pushes to the default branch; they deny, add a line or stay silent, never ask
- [`skills/orchestrate/land_check.py`](skills/orchestrate/land_check.py): the check before landing or archiving a branch, with a record the push guard reads; tests in `test_land_check.py`
- [`skills/orchestrate/templates.md`](skills/orchestrate/templates.md): digest, file ownership, the "main moved" message, when to write memory, the state note
- [`CLAUDE.md.snippet`](CLAUDE.md.snippet): optional rules: ask once per project whether to orchestrate, review findings, the landing check
- [`docs/projects.md`](docs/projects.md) and [`projects/instructions.md`](projects/instructions.md): the pack for Projects, with the block to paste into project instructions
- [`docs/brainstorm.md`](docs/brainstorm.md): how v0.1.0 was reviewed and what changed
- [`docs/market.md`](docs/market.md): alternatives and positioning (Russian)
- [`CHANGELOG.md`](CHANGELOG.md)

## License

[MIT](LICENSE)
