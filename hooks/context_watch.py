#!/usr/bin/env python3
"""UserPromptSubmit and PreCompact: keep an orchestrator's context small.

Claude cannot run /compact, and no hook can start one. What can be done: tell the orchestrator how big its
context is, so that at a safe point it rewrites the state note and clears itself with clear_session("self")
(the SessionStart hook then puts back the rules and the note); and, when Claude Code compacts anyway, tell the
summary what a batch must not lose.

Acts only in an orchestrator session: its transcript holds a start_session call. Silent everywhere else.
- UserPromptSubmit: when the last model call of this session read more than `clear_at` tokens (default
  200,000), adds one line of context. With `auto_clear` on, the line says to clear at the next safe point;
  without it, to offer the clear to the user.
- PreCompact: prints instructions for the summary (Claude Code uses a PreCompact hook's stdout that way).

Settings: $ORCHESTRATE_HOME/config.json (default ~/.claude/orchestrate/config.json), for example
{"auto_clear": true, "clear_at": 200000}. Reads usage numbers from the transcript, never message text.
Changes nothing. Fails open.
"""
import json, os, sys
sys.dont_write_bytecode = True      # no __pycache__ in the plugin's install directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hooklib import run

CLEAR_AT = 200_000
MARK = b'"name":"mcp__ccd_session__start_session"'
CHUNK = 1 << 20
TAIL = 512 * 1024

SUMMARY = """orchestrate: this session is an orchestrator. The summary must keep, word for word where it can:
- every session it started: name, id (local_...), branch, state (running, waiting, landed, archived);
- what waits on the user: each open question, and which action a yes would cover; never record a yes that was not typed by the user in chat;
- landed commits (sha), pushes, tags, releases and deploys done, and what is not done yet;
- the queue and the one next step.
Keep it short; drop file contents, diffs and report bodies. The project's orchestrate-state.md note holds the same facts and wins where they differ."""


def config():
    home = os.environ.get("ORCHESTRATE_HOME") or os.path.join(
        os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "orchestrate")
    try:
        with open(os.path.join(home, "config.json"), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    at = data.get("clear_at", CLEAR_AT)
    at = at if isinstance(at, int) and not isinstance(at, bool) and at >= 20_000 else CLEAR_AT
    return data.get("auto_clear") is True, at


def is_orchestrator(path):
    """True when the transcript holds a start_session call; read in chunks, so a long one costs no memory."""
    keep = len(MARK)
    with open(path, "rb") as f:
        prev = b""
        while True:
            block = f.read(CHUNK)
            if not block:
                return False
            if MARK in prev + block:
                return True
            prev = block[-keep:]


def context_tokens(path):
    """Tokens the last main-conversation model call read (input + cache), or 0 if none is in the tail."""
    with open(path, "rb") as f:
        f.seek(0, os.SEEK_END)
        f.seek(max(0, f.tell() - TAIL))
        lines = f.read().split(b"\n")
    for line in reversed(lines):
        if b'"usage"' not in line or b'"assistant"' not in line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") != "assistant" or d.get("isSidechain"):
            continue
        u = (d.get("message") or {}).get("usage") or {}
        n = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        if n:
            return n
    return 0


def transcript(event):
    path = event.get("transcript_path")
    path = os.path.expanduser(path) if isinstance(path, str) and path else None
    return path if path and os.path.isfile(path) else None


def handle(event):
    path = transcript(event)
    if not path or not is_orchestrator(path):
        return None
    name = event.get("hook_event_name")
    if name == "PreCompact":
        print(SUMMARY)
        return None
    if name != "UserPromptSubmit":
        return None
    auto, at = config()
    n = context_tokens(path)
    if n < at:
        return None
    k = f"about {n // 1000}k tokens, over the {at // 1000}k limit"
    if auto:
        say = (f"orchestrate: this orchestrator's context is {k}. The user turned auto-clear on: at the end of this "
               f"turn, if it is a safe point (SKILL.md section 9), rewrite the state note, quote it, and call "
               f'clear_session with session_id "self". If it is not a safe point, clear at the first turn that is.')
    else:
        say = (f"orchestrate: this orchestrator's context is {k}. At the next safe point (SKILL.md section 9), "
               f'rewrite the state note and offer the user to clear this session with clear_session "self".')
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": say}}


if __name__ == "__main__":
    run(handle)
