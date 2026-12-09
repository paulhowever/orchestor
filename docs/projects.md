# orchestor on top of Projects

[Projects](https://code.claude.com/docs/en/claude-projects) (public beta on Pro, Max, Ultra, Team and Enterprise) already do the running part of orchestration: a coordinator takes your message, starts threads for unrelated tasks, each thread works in the cloud (or on your computer, if you let it), reports back, and its pull request is watched and auto-fixed. You can steer all of it from a phone.

So on Projects orchestor is not an orchestrator. It is the **discipline layer**: the landing gate, reports checked against git and CI, a review that ends, a model picked from facts. This page is the "Projects pack": what to paste and what to copy. The desktop skill (`/orchestrate`) stays for local work; new features are built for Projects first.

## Why a pack and not the plugin

Facts from the docs, read 2026-12-09 ([Projects](https://code.claude.com/docs/en/claude-projects), [cloud environments](https://code.claude.com/docs/en/cloud-environments)):

- Cloud threads **do not run hooks** and do not apply permission rules or `env` from the repository's `.claude/settings.json`. The plugin's push guard and brief check do nothing there.
- Threads **do load**: `CLAUDE.md`, `.claude/CLAUDE.md` and `.claude/rules/` at the repository root; skills, agents and commands under `.claude/`; skills and plugins enabled for your claude.ai account; the project's instructions (up to 16,000 characters) and its memory (`MEMORY.md`).
- `/orchestrate` itself needs the desktop app's session tools (`start_session`, `archive_session`). The docs do not describe them for threads, and the coordinator already does that job.

So the rules have to live in **text** the thread reads (project instructions, `CLAUDE.md`) and in a **script** the thread runs itself (`land_check.py`). The real boundary is branch protection on GitHub, because text is a rule the model follows, not a lock.

Not in the docs, to be checked on a live project (0.11): whether hooks of a plugin enabled for the account run in cloud threads, and whether a thread can use the desktop session tools.

## Set up (10 minutes)

1. **Instructions.** Open Project settings → Instructions and paste [`projects/instructions.md`](../projects/instructions.md) as it is (under 3,000 characters, so 13,000 stay for your own rules). It holds the six hard rules, the receipt every thread report ends with, the check before a merge, the review rule, the model table and the pace.
2. **The check.** Copy [`skills/orchestrate/land_check.py`](../skills/orchestrate/land_check.py) to `tools/land_check.py` in your repository and commit it. It is one file, standard library only, and writes nothing in a cloud session.
3. **Its commands.** Add the "Landing check" section of [`CLAUDE.md.snippet`](../CLAUDE.md.snippet) to the repository's `CLAUDE.md`, with your lint and test commands in the `land-check:` lines.
4. **Branch protection.** On GitHub, protect the default branch: require a pull request and green checks, forbid force-pushes. This replaces the push guard hook.
5. **Models.** In Project settings set the Threads model to your everyday choice. A different model for one task is asked for in the task text, which is what the "Models" rule in the instructions tells the coordinator to do.
6. Optional: enable the plugin's skills for your account (`/bug`, `/arch-tutor` work in a thread as ordinary skills), and add the "Review findings" section of the snippet to `CLAUDE.md` for the findings ledger.

## What goes where

| Part of orchestor | On Projects | How |
|---|---|---|
| Hard rules 1–6 | Project instructions | The block, pasted as it is |
| The receipt at the end of a report | Project instructions | A thread ends with `status / branch / commits / checked / open`; the coordinator checks it against GitHub |
| `land_check.py` | `tools/land_check.py` + `land-check:` lines in `CLAUDE.md` | The thread runs it before it asks for a merge and quotes `ok to land` |
| Push guard hook | Branch protection on GitHub | Hooks do not run in cloud threads |
| `route.py`, `routes.json` | The "Models" rule + the Threads model setting | The table as six lines of text; logging is postponed |
| Finding card P0–P3, the ledger | `CLAUDE.md` (the snippet) | The same rule as on the desktop |
| `/bug`, `/arch-tutor` | Account skills, or `.claude/skills/` in the repository | Ordinary skills in a thread |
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

**0.12, what Projects lack.** A `/land` skill for a thread (rebase, `land_check.py`, receipt, the question that names the action and the sha). A `/verify-report` skill for the coordinator (branch, sha, commit count and CI through the GitHub API). Routing as a skill: `route.py pick` prints a recommendation and the coordinator asks for a thread on that model.

**Not planned:** an own status board, notifications, a scheduler, other agents (Codex, Gemini). The platform covers these or they are not the focus.
