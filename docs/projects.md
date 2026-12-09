# orchestor on top of Projects

[Projects](https://code.claude.com/docs/en/claude-projects) (public beta on Pro, Max, Ultra, Team and Enterprise) already do the running part of orchestration: a coordinator takes your message, starts threads for unrelated tasks, each thread works in the cloud (or on your computer, if you let it), reports back, and its pull request is watched and auto-fixed. You can steer all of it from a phone.

So on Projects orchestor is not an orchestrator. It is the **discipline layer**: the landing gate, reports checked against git and CI, a review that ends, a model picked from facts. This page is the "Projects pack": what to paste and what to copy. The desktop skill (`/orchestrate`) stays for local work; new features are built for Projects first.

## Why a pack and not the plugin

Facts from the docs, read 2026-12-09 ([Projects](https://code.claude.com/docs/en/claude-projects), [cloud environments](https://code.claude.com/docs/en/cloud-environments)):

- Cloud threads **do not run the repository's hooks** and do not apply permission rules or `env` from its `.claude/settings.json`.
- Threads **do load**: `CLAUDE.md`, `.claude/CLAUDE.md` and `.claude/rules/` at the repository root; skills, agents and commands under `.claude/`; skills and plugins enabled for your claude.ai account; the project's instructions (up to 16,000 characters) and its memory (`MEMORY.md`).
- `/orchestrate` itself needs the desktop app's session tools (`start_session`, `archive_session`). The docs do not describe them for threads, and the coordinator already does that job.

So the rules have to live in **text** the thread reads (project instructions, `CLAUDE.md`) and in a **script** the thread runs itself (`land_check.py`). The real boundary is branch protection on GitHub, because text is a rule the model follows, not a lock.

Hooks of a plugin enabled for your claude.ai account are a different case: the docs say such plugins load in cloud threads ([plugin loading](https://code.claude.com/docs/en/plugins/loading#synced-plugins)), and Claude Code loads plugin hooks. **Confirmed live on 2026-12-09:** with orchestor uploaded at claude.ai/customize/plugins, a new cloud thread has it under `~/.claude/plugins/synced/` and the push guard denies a push, a force-push and a delete of the default branch. In a cloud session it denies every direct push to the default branch and points to `/land-pr`. It sees only `git push`, not a merge through the GitHub API, so branch protection is still the boundary where you can have it. Details in [field-notes/daylik.md](field-notes/daylik.md).

## Set up (10 minutes)

1. **Instructions.** Open Project settings → Instructions and paste [`projects/instructions.md`](../projects/instructions.md) as it is (under 3,000 characters, so 13,000 stay for your own rules). It holds the six hard rules, the receipt every thread report ends with, the check before a merge, the review rule, the model table and the pace.
2. **The check.** Copy [`skills/orchestrate/land_check.py`](../skills/orchestrate/land_check.py) to `tools/land_check.py` in your repository and commit it. It is one file, standard library only, and writes nothing in a cloud session.
3. **Its commands.** Add the "Landing check" section of [`CLAUDE.md.snippet`](../CLAUDE.md.snippet) to the repository's `CLAUDE.md`, with your lint and test commands in the `land-check:` lines.
4. **Branch protection.** On GitHub, protect the default branch: require a pull request and green checks, forbid force-pushes. This replaces the push guard hook.
5. **Models.** In Project settings set the Threads model to your everyday choice. A different model for one task is asked for in the task text, which is what the "Models" rule in the instructions tells the coordinator to do.
6. Recommended: upload the plugin at claude.ai/customize/plugins (a zip of the repository, `.claude-plugin/plugin.json` at its root). New threads then get the push guard and the skills `/land-pr`, `/verify-report`. Also optional: enable the plugin's skills for your account (`/bug`, `/arch-tutor` work in a thread as ordinary skills; `/verify-report` is for the coordinator: it checks a receipt against GitHub before "done"), and add the "Review findings" section of the snippet to `CLAUDE.md` for the findings ledger.

## What goes where

| Part of orchestor | On Projects | How |
|---|---|---|
| Hard rules 1–6 | Project instructions | The block, pasted as it is |
| The receipt at the end of a report | Project instructions | A thread ends with `status / branch / commits / checked / open`; the coordinator checks it against GitHub |
| `land_check.py` | `tools/land_check.py` + `land-check:` lines in `CLAUDE.md` | The thread runs it before it asks for a merge and quotes `ok to land` |
| Push guard hook | The plugin uploaded to the account, plus branch protection | Plugin hooks run in cloud threads (checked 2026-12-09); the guard denies direct pushes to the default branch there |
| `route.py`, `routes.json` | The "Models" rule + the Threads model setting | The table as six lines of text; logging is postponed |
| Finding card P0–P3, the ledger | `CLAUDE.md` (the snippet) | The same rule as on the desktop |
| `/bug`, `/arch-tutor` | Account skills, or `.claude/skills/` in the repository | Ordinary skills in a thread |
| Checking a receipt (section 7 of the skill) | `/verify-report`, or `tools/verify_report.py` | The coordinator runs it before it tells you a task is done |
| State note, `clear_session`, context hook | Not needed | The coordinator does not carry a long history; project memory is built in |
| Archive only after the check | "Closing a thread" in the instructions | A thread is marked Resolved by you, by Claude after the last step such as a merge, or after a week idle; the rule adds "commits on the default branch and CI green" |
| `usage.py` | Stays local | Project settings → Usage shows tokens by thread; cloud transcripts are not on your disk |

## Limits to know

- The instructions are text. A thread can still ignore them; the receipt check by the coordinator and branch protection are what catch it.
- `land_check.py` checks the thread's own clone: fast-forward from the base, clean worktree, authors, trailers, lint, tests. It does not read CI; the coordinator checks CI on GitHub.
- A coordinator may hand a message to a thread that already works in that area instead of starting a new one. The pace rule ("same files → one thread") leans on that.

## Roadmap

**0.10, the pack** (this page): the instructions block, a standalone `land_check.py`, the snippet section, the README row.

**0.11, a live project.** Move one real project to Projects with the pack for two weeks and measure: how many "done" reports failed the check against git and CI, review rounds per task, tokens per task (Usage). Check whether hooks of an account-enabled plugin run in cloud threads; if they do, bring back the push guard and the brief check as a plugin.

Notes from the live project: [field-notes/daylik.md](field-notes/daylik.md).

**0.12, what Projects lack.** In this order:

1. **`/verify-report`** (M, done). `skills/verify-report/verify_report.py` reads a thread's receipt (`status / branch / commits / checked / open`) and checks it through the GitHub REST API (`gh api`): the branch exists and its head is the sha, the commit count on the base matches, CI on that sha is green or still running. Prints one line per field and `report matches` or what differs; exit 0/1. The skill tells the coordinator to run it before it says "done", and to log a mismatch as `false-done` in the field notes. First because it measures 0.11.
2. **`/land-pr`** (M, done). A thread skill: set the git author from the `land-check: author` line, fetch and rebase on the base, run `land_check.py` (long: say so, re-run only what failed), quote `ok to land`, end with the receipt, then ask with a decision card that names the action, the PR and the sha. After that yes: merge the PR through the API, watch CI. Never merges on any other text.
3. **Routing as a skill** (S, done: `/route-thread`). `route.py pick "<task>"` prints the model and effort from `routes.json`; the skill tells the coordinator to ask for a thread on that model and to say why when it climbs.

**Not planned:** an own status board, notifications, a scheduler, other agents (Codex, Gemini). The platform covers these or they are not the focus.
