# Install

## Requirements

- **Claude Code in the Claude desktop app, Code tab.** The skill starts and archives sessions with the app's session tools (`start_session`, `archive_session`, `list_sessions`, `clear_session`, `mark_chapter`). They exist only there.
- **A git repository** for each project you orchestrate. Sessions work in their own worktrees and branches.
- Plain CLI, IDE extensions and claude.ai/code have no session tools. The skill still loads there: it falls back to subagents or to doing the work in one session, and says so.

## Install as a plugin (recommended)

From a terminal (Claude Code 2.1.292 or later):

```bash
claude plugin install orchestrate --marketplace paulhowever/orchestor
```

Or inside a Claude Code session (2.1.275 or later):

```
/plugin install orchestrate --marketplace paulhowever/orchestor
```

On older versions, in two steps: `/plugin marketplace add paulhowever/orchestor`, then `/plugin install orchestrate@orchestor` (or `claude plugin marketplace add …` / `claude plugin install …` in a terminal).

The plugin lands in `~/.claude`, which the desktop app's Code tab shares with the CLI, so a terminal install is enough. The skills run as `/orchestrate`, `/bug` and `/arch-tutor` (full plugin names `/orchestrate:orchestrate`, `/orchestrate:bug` and `/orchestrate:arch-tutor`, if another command already uses the short name).

**Hooks (plugin only, since 0.7.0).** Five hooks, in every project: after `/compact`, `/clear` or a resume they print the hard rules and the state note if the project has one; in an orchestrator session they add a line to your message once its context passes the clear limit (200k tokens by default), and tell a compaction's summary what a batch must keep; they send back a worker brief that misses a required part; they deny a push to the default branch without a fresh `land_check.py` record, only in repositories whose `CLAUDE.md` has a `land-check:` line. They deny or stay silent, never open a confirmation, and let the action through if they fail. They guard against forgetting and are not a security boundary. They need `python3`. The hand install below has no hooks.

**Keeping the orchestrator small (since 0.9.0).** Claude cannot run `/compact` itself, so the orchestrator clears its own session at a safe point instead: the state note carries the batch over, and the hooks put back the rules and the note. By default it offers the clear; for automatic clears, create `~/.claude/orchestrate/config.json` with `{"auto_clear": true}` (`"clear_at"` sets the limit in tokens, default 200000), or just ask the orchestrator to turn it on. The app may still show its own approval card for each clear.

**Archiving.** Since 0.8.0 the orchestrator archives a session itself once its work has landed and `land_check.py --archive` passes. For sessions it never comes back to (you closed the batch, a side session went quiet), turn on the app's own backstop: Settings → Claude Code → "Archive inactive sessions" (7 days is a fair start). It skips running sessions and keeps a worktree that has uncommitted changes. "Auto-archive when the pull request closes" helps only where work lands through PRs.

**Updates.** The plugin carries a version. Run `claude plugin update orchestrate@orchestor` (or `/plugin` → Marketplaces → update), or turn on auto-update for the `orchestor` marketplace in `/plugin`. [CHANGELOG.md](CHANGELOG.md) says what changed.

**Uninstall.** `claude plugin uninstall orchestrate@orchestor`, and `claude plugin marketplace remove orchestor` to forget the marketplace.

## Install by hand (clone + symlink)

Use this if you want to read or edit the skill in place, or you don't use plugins. Pick one way: with both the plugin and the hand-installed skill you get two copies of the same skill.

User-wide (every project):

```bash
git clone https://github.com/paulhowever/orchestor.git ~/orchestor
mkdir -p ~/.claude/skills
ln -s ~/orchestor/skills/orchestrate ~/.claude/skills/orchestrate
ln -s ~/orchestor/skills/bug ~/.claude/skills/bug
ln -s ~/orchestor/skills/arch-tutor ~/.claude/skills/arch-tutor
```

The `bug` and `arch-tutor` skills are optional; skip their symlinks if you only want `/orchestrate`. The symlink keeps the skill in step with the clone. To copy instead: `cp -R ~/orchestor/skills/orchestrate ~/orchestor/skills/bug ~/.claude/skills/`.

One project only: put the folders under `<project>/.claude/skills/` instead.

## Optional: ask once per project

Paste [`CLAUDE.md.snippet`](CLAUDE.md.snippet) into `~/.claude/CLAUDE.md`. With it, Claude asks once per project whether to orchestrate when you send several tasks in one message, and remembers the answer. Without it, the skill runs when you type `/orchestrate` (or when Claude matches a batch of tasks to the skill's description).

## Check

Open a new session in the Code tab (skills load at session start) and type `/orchestrate`. Claude should load the skill and either ask whether to orchestrate in this project or start splitting your message. If `/orchestrate` is not offered: for the plugin, `claude plugin list` should show `orchestrate@orchestor` as enabled; for the hand install, check that `~/.claude/skills/orchestrate/SKILL.md` exists (`ls -L` follows the symlink).

## Update (hand install)

```bash
git -C ~/orchestor pull
```

With the symlink, new sessions pick it up. With a copy, copy the folder again. [CHANGELOG.md](CHANGELOG.md) says what changed.

## Second machine

With the plugin, run the install command there too. With the hand install, repeat the clone and the symlink on the other machine, and `git pull` on both when you update. If you sync `~/.claude` some other way (a dotfiles repo, iCloud), sync the clone too, or use a copy instead of the symlink there. The per-project answer ("orchestrate here: yes/no") lives in Claude Code's project memory on each machine, so each machine asks once.

## Uninstall (hand install)

```bash
rm -r ~/.claude/skills/orchestrate ~/.claude/skills/bug ~/.claude/skills/arch-tutor
```

(`rm` without `-r` for the symlinks.) Remove the snippet from `~/.claude/CLAUDE.md` if you added it.
