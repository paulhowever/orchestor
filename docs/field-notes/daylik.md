# Field notes: daylik on Projects (0.11)

The live test of the Projects pack: the owner's Telegram planner bot (a private repository) moved to a Claude project on
2026-12-09 and lives there for two weeks. One line per event, facts only. Numbers are summed at the end of the window
and decide what goes into 0.12 and later.

## What is measured

| Metric | How it is read | Where |
|---|---|---|
| False "done" | A thread said `status: done` (or "готово"), and the check against GitHub disagreed: branch, sha, commit count, CI | Log below, kind `false-done` |
| Review rounds | Reviews of one task until no P0/P1 is open | Log, kind `review` |
| Tokens per task | Project settings → Usage, by thread | Log, kind `tokens`, filled weekly |
| Gate events | An approval asked for, refused as not naming the action and the sha, or a step taken without one | Log, kind `gate` |
| Friction | Something the pack or the platform did not cover and a thread had to work around | Log, kind `friction`; each one either becomes a task or is closed with a reason |

## Log

Format: `date | thread (title) | kind | what happened | evidence | -> what it means for orchestor`

- 2026-12-09 | Move daylik to the project | friction | `tools/land.py` looks for the plugin under `~/.claude/plugins/cache/orchestor/...`; a cloud thread has no such path | land.py source | -> document `LAND_PLUGIN_DIR`, keep `land_check.py` standalone (done in 0.10 as `tools/land_check.py`)
- 2026-12-09 | Move daylik to the project | friction | Branch protection cannot be turned on: a private repository on a free GitHub plan, API 403 "Upgrade to GitHub Pro" | GitHub API answer | -> the pack's step 4 is not free for private repositories; the push guard (as an account plugin) matters more than the docs assumed
- 2026-12-09 | Move daylik to the project | friction | A full `land_check.py` run in a cloud thread takes about 7 min (pytest ~3350 tests); e2e needs Chrome and runs only in CI | thread report | -> `/land` should say up front that the check is long, and run only failed parts after a fix
- 2026-12-09 | Move daylik to the project | friction | A test (`secure_delete`) failed in every cloud thread, so `land_check` would fail for reasons unrelated to the task | PR 60 | -> first-run checklist: run `land_check.py` on the default branch once before the first task
- 2026-12-09 | Move daylik to the project | friction | Cloud threads commit as the container's git user; the `land-check: author` line rejects that, so each thread has to set `git config user.*` first | CLAUDE.md "Cloud thread" section (PR 60) | -> `/land` (or the snippet) sets the author from the `land-check: author` line before the first commit
- 2026-12-09 | Move daylik to the project | gate | The owner answered "да гоу все делать" to a merge question; the thread refused it as a yes (no action, no sha) and posted a decision card naming PR 60 @ fa19c3d; the owner picked it | thread messages | -> rule 1 works as text; a decision card is the natural shape of "a yes that names the action and the sha"
- 2026-12-09 | Develop orchestor | friction | The docs page for Projects says repository hooks (`.claude/settings.json`) do not run in cloud threads, but plugins enabled on claude.ai do load there, and Claude Code loads plugin hooks. So the push guard may work as an account plugin; not yet run live | code.claude.com/docs/en/claude-projects, /plugins/loading | -> see "Plugin hooks in cloud threads" below
- 2026-12-09 | Develop orchestor | friction | `test_land_check.py` failed 3 tests in a cloud thread: it inherited `CLAUDE_CODE_REMOTE=true` | unittest run | -> fixed in the test env; any test of cloud-aware code has to clear that variable
- 2026-12-09 | Develop orchestor | gate | Pace was full (3 code threads in dayilik); a 4th writer in orchestor was asked on a decision card, the owner chose "start now" | thread | -> the pace rule could say "same repository" explicitly
- 2026-12-09 | Develop orchestor | gate | The owner answered a merge question (PR 1 @ 4728b4f, named in the message) with a bare "да"; the thread asked again on a card, the owner tapped it 9 s later | thread | -> a card costs one tap; `/land-pr` asks with a card from the start
- 2026-12-09 | Develop orchestor | friction | orchestor has no CI, so `/verify-report` shows "no checks" and the receipt's `checked:` carries the whole proof | PR 1 | -> add a minimal CI (unittest) to orchestor
- 2026-12-09 | Develop orchestor | false-done | Own receipt for dayilik PR 63 said done at 2028524; `verify_report.py` answered `report differs (false done)`: 7 behind main, which other threads had moved meanwhile. After a rebase and a 7-min land_check, main moved again (2 behind, a dependabot bump) | verify_report output | -> the check works; with 3+ writers on one repo, landing chases main. Idea: merge right after green CI, or let squash merge from behind when the moved files do not overlap
- 2026-12-10 | Develop orchestor | gate | The owner, away for some hours, let merges to main go without his yes until 18:00 MSK, on green CI, ok to land and an unmoved base (his message, relayed by the coordinator). dayilik PR 63 merged under it (cf535d2) | thread | -> a time-boxed autonomy window is a real need; it lives in the conversation, not in saved rules (rule 3)
- 2026-12-10 | Develop orchestor | friction | Rebasing on a moving main twice cost two 7-min land_checks for a tools-only change | PR 63 | -> `verify_report.py --behind-ok`: behind is fine when no file is shared
- 2026-12-10 | Develop orchestor | false-done | dayilik PR 63 merged on green PR CI (checks + e2e) and verify_report `report matches`; main's own push CI at cf535d2 went red in e2e (`test_a_late_splash_event…[375]`). Same tree as the PR head, so not the change: a timing race in a Mini App test on a slow runner. Re-ran once, fixed the test in PR 68 | CI logs, tree shas | -> green PR CI is not green main CI; a flaky e2e can block the night deploy. /land-pr should watch main's push CI after the merge and report it, and the autonomy window should stop on a red main

## Plugin hooks in cloud threads (0.11 check)

From the docs (read 2026-12-09):
- [Projects](https://code.claude.com/docs/en/claude-projects): "Hooks in `.claude/settings.json`: Not run" (repository hooks). Plugins:
  "enable them for your claude.ai account at claude.ai/customize/plugins, and the cloud threads that Claude starts load them."
- [Plugin loading](https://code.claude.com/docs/en/plugins/loading#synced-plugins): synced plugins download when Claude starts a
  thread in a project.
- [Platform support](https://claude.com/docs/plugins/platform-support): hooks (`hooks/hooks.json`) load in Claude Code.
- Seen in a thread's container: account plugins sit in `~/.claude/plugins/synced/<org>_<id>/<plugin>/`. orchestor was not
  among them on 2026-12-09 (only catalog plugins were enabled).

**Confirmed live 2026-12-09** (a separate thread, orchestor 0.10.0 uploaded as a zip at claude.ai/customize/plugins; a
scratch repository with a bare local remote): the plugin is in `~/.claude/plugins/synced/<org>_<id>/orchestrate`, its
skills show as `orchestrate:*`, and `push_guard` runs. Denied: `git push origin main`, `-f`, `--delete main`,
`feat:main`, also after `cd … &&`. Passed as designed: a feature branch, `-n`, `sh -c 'git push origin main'`,
`git push origin $B` (the last two really pushed to the local bare main). Bug found: in the cloud `land_check.py` writes
no record, so the guard kept saying "run land_check" after `ok to land`, a loop. Fixed: in a cloud session the guard
denies a direct push to the default branch and points to `/land-pr`. `context_watch`, `session_start`, `worker_brief`
stay silent there, as expected. `hooks/test_hooks.py`: 45 passed on Python 3.13.

What that means for each hook, even if they run:
- `push_guard` sees only `git push` lines. On Projects a landing is a PR merge through the GitHub API, which no Bash hook
  sees. And in a cloud thread `land_check.py` writes no landing record, so the guard would deny every push to the default
  branch, including a checked one. Useful as a net against a stray `git push origin main`; not a gate for merges.
- `worker_brief` matches `mcp__ccd_session__start_session`, a desktop tool. The Projects coordinator starts threads with
  its own tools, so the hook never fires. Not worth porting.
- `context_watch`, `session_start` act only in an orchestrator session (one that calls `start_session`): silent in threads.

Live test, once orchestor is enabled for the account (a fresh thread is needed, a running one does not re-sync):
1. `ls ~/.claude/plugins/synced/*/` shows `orchestrate`.
2. In a scratch repository with a `land-check:` line in `CLAUDE.md` and a local bare remote as `origin`, commit and run
   `git push origin HEAD:main`. A denial quoting push_guard means hooks run. Nothing leaves the container.
3. Record the answer here and in `docs/projects.md`.

## Totals (filled at the end of the window, 2026-12-23)

| Metric | Value |
|---|---|
| Tasks finished | |
| False "done" | |
| Review rounds per task (median) | |
| Tokens per task (median) | |
| Gate refusals | |
