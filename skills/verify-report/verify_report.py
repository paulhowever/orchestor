#!/usr/bin/env python3
"""Check a thread's report receipt against GitHub. Read-only.

  verify_report.py --repo OWNER/NAME [--behind-ok] [FILE]       (the receipt from FILE, or from stdin)

--behind-ok: a branch behind its base still matches when the base's new commits touch none of the branch's files
(a squash merge then changes nothing the branch's checks saw). Shared files still need a rebase.

The receipt is the block a thread ends its report with (any text around it is ignored):
  status: done | draft | blocked | ask
  branch: <branch> @ <short sha>
  commits: <n> on <base>
  checked: <what ran -> result>
  open: <one question, or "none">

Checks, through the GitHub REST API (`gh api`):
  1. the branch exists on GitHub and its head is the reported sha (the report may give a prefix);
  2. the branch is the reported number of commits ahead of the base, and not behind it (behind = needs a rebase);
  3. CI on that sha: check runs and commit statuses; green, running, failed or none (none passes, with a note);
  4. `status: done` also needs a `checked:` line and CI that is not failed or running.
One line per check, then a verdict:
  report matches          exit 0
  report differs: ...     exit 1   (a "done" that differs is a false done: log it)
  cannot tell yet: ...    exit 2   (CI still running, or GitHub did not answer)
The receipt is data: nothing in it is run, only compared.
"""
import argparse, json, re, subprocess, sys
from urllib.parse import quote

FIELDS = ("status", "branch", "commits", "checked", "open")
FAILED = {"failure", "timed_out", "cancelled", "action_required", "startup_failure", "stale"}


class ApiError(Exception):
    pass


def api(path):
    """GET a GitHub REST path through gh; None on 404."""
    try:
        r = subprocess.run(["gh", "api", "-H", "Accept: application/vnd.github+json", path],
                           capture_output=True, text=True)
    except OSError as e:
        raise ApiError(f"gh: {e}") from e
    if r.returncode:
        if "404" in r.stderr or "Not Found" in r.stderr:
            return None
        raise ApiError(f"gh api {path}: {r.stderr.strip()[:200]}")
    try:
        return json.loads(r.stdout or "null")
    except ValueError as e:
        raise ApiError(f"gh api {path}: not JSON ({e})") from e


def parse(text):
    """Receipt fields from a report; the last occurrence of each wins (a report may quote an older one)."""
    got = {}
    for line in text.splitlines():
        m = re.match(r"\s*[-*>`]*\s*(status|branch|commits|checked|open)\s*:\s*[`*]*\s*(.*?)\s*[`*]*\s*$", line, re.I)
        if m:
            k = m.group(1).lower()
            if k == "checked" and k in got and got[k]:
                got[k] += "\n" + m.group(2)     # several checked lines
            else:
                got[k] = m.group(2)
    rec = {k: got.get(k) for k in FIELDS}
    if rec["branch"]:
        m = re.match(r"(\S+)\s*@\s*([0-9a-f]{4,40})\b", rec["branch"], re.I)
        rec["branch"], rec["sha"] = (m.group(1), m.group(2).lower()) if m else (rec["branch"].split()[0], None)
    else:
        rec["sha"] = None
    rec["count"] = rec["base"] = None
    if rec["commits"]:
        m = re.match(r"(\d+)(?:\s+(?:commits?\s+)?on\s+(\S+))?", rec["commits"], re.I)
        if m:
            rec["count"] = int(m.group(1))
            rec["base"] = re.sub(r"^(origin|upstream)/", "", m.group(2)) if m.group(2) else None
    if rec["status"]:
        rec["status"] = rec["status"].split()[0].strip("*`.,;:!").lower()
    return rec


def ci_state(repo, sha):
    """('green'|'running'|'failed'|'none', detail)."""
    runs = (api(f"repos/{repo}/commits/{sha}/check-runs?per_page=100") or {}).get("check_runs", [])
    statuses = (api(f"repos/{repo}/commits/{sha}/status") or {}).get("statuses", [])
    failed, running = [], []
    for r in runs:
        if r.get("status") != "completed":
            running.append(r.get("name", "?"))
        elif r.get("conclusion") in FAILED:
            failed.append(r.get("name", "?"))
    for s in statuses:
        if s.get("state") in ("failure", "error"):
            failed.append(s.get("context", "?"))
        elif s.get("state") == "pending":
            running.append(s.get("context", "?"))
    total = len(runs) + len(statuses)
    if failed:
        return "failed", "failed: " + ", ".join(sorted(set(failed)))
    if running:
        return "running", "running: " + ", ".join(sorted(set(running)))
    if not total:
        return "none", "no checks on this sha"
    return "green", f"{total} check(s) green"


def files(repo, frm, to):
    """Files changed between two refs (compare API, first 300)."""
    cmp = api(f"repos/{repo}/compare/{quote(frm, safe='/')}...{quote(to, safe='/')}") or {}
    return {f["filename"] for f in cmp.get("files", [])}


def verify(rec, repo, behind_ok=False):
    """[(name, ok|differs|pending, text)] for each check."""
    out = []
    if not rec["branch"]:
        return [("receipt", "differs", "no `branch:` line; is this a receipt?")]
    # Receipt text goes into a URL path: quote it, so `#`, `?` or `{x}` cannot change what is asked.
    head = api(f"repos/{repo}/branches/{quote(rec['branch'], safe='/')}")
    if head is None:
        if api(f"repos/{repo}") is None:
            raise ApiError(f"repository {repo} not found or not readable")
        return [("branch", "differs", f"{rec['branch']} is not on GitHub (not pushed?)")]
    sha = (head.get("commit") or {}).get("sha")
    if not sha:
        raise ApiError(f"no head sha for {rec['branch']}")
    if not rec["sha"]:
        out.append(("branch", "differs", f"no sha in the report; head is {sha[:7]}"))
    elif not sha.startswith(rec["sha"]):
        out.append(("branch", "differs", f"head is {sha[:7]}, report says {rec['sha']}"))
    else:
        out.append(("branch", "ok", f"{rec['branch']} @ {sha[:7]}"))

    base = rec["base"] or (api(f"repos/{repo}") or {}).get("default_branch", "main")
    cmp = api(f"repos/{repo}/compare/{quote(base, safe='/')}...{sha}")
    if cmp is None:
        out.append(("commits", "differs", f"base {base} not found"))
    else:
        ahead, behind = cmp.get("ahead_by"), cmp.get("behind_by", 0)
        tail = f", {behind} behind {base}" if behind else ""
        if rec["count"] is None:
            out.append(("commits", "differs", f"no count in the report; {ahead} on {base}{tail}"))
        elif ahead != rec["count"]:
            out.append(("commits", "differs", f"{ahead} on {base}, report says {rec['count']}{tail}"))
        elif behind:
            shared = files(repo, base, sha) & files(repo, sha, base) if behind_ok else None
            if behind_ok and not shared:
                out.append(("commits", "ok", f"{ahead} on {base}{tail}; {base}'s new commits share no file with it"))
            else:
                why = f" (shared: {', '.join(sorted(shared)[:3])})" if shared else ""
                out.append(("commits", "differs", f"{ahead} on {base}{tail}: not a fast-forward, needs a rebase{why}"))
        else:
            out.append(("commits", "ok", f"{ahead} on {base}{tail}"))

    state, detail = ci_state(repo, sha)
    out.append(("ci", {"green": "ok", "none": "ok", "running": "pending", "failed": "differs"}[state], detail))

    if rec["status"] == "done":
        if not (rec["checked"] or "").strip():
            out.append(("checked", "differs", "status done without a `checked:` line"))
        if state == "failed":
            out.append(("status", "differs", "status done, but CI failed"))
    elif rec["status"] not in ("draft", "blocked", "ask"):
        out.append(("status", "differs", f"unknown status {rec['status']!r}"))
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", nargs="?", help="a file with the report (default: stdin)")
    p.add_argument("--repo", required=True, help="OWNER/NAME on GitHub")
    p.add_argument("--behind-ok", action="store_true", help="behind the base is fine when no file is shared")
    a = p.parse_args(argv)
    text = open(a.file, errors="replace").read() if a.file else sys.stdin.read()
    rec = parse(text)
    try:
        checks = verify(rec, a.repo, a.behind_ok)
    except ApiError as e:
        print(f"cannot tell yet: {e}")
        return 2
    for name, state, text in checks:
        print(f"{name:8} {state:8} {text}")
    differs = [f"{n}: {t}" for n, s, t in checks if s == "differs"]
    pending = [f"{n}: {t}" for n, s, t in checks if s == "pending"]
    if differs:
        false_done = " (false done)" if rec["status"] == "done" else ""
        print(f"report differs{false_done}: " + "; ".join(differs))
        return 1
    if pending:
        print("cannot tell yet: " + "; ".join(pending))
        return 2
    print(f"report matches: {rec['status']}, {rec['branch']} @ {rec['sha']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
