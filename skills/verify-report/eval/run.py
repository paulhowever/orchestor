#!/usr/bin/env python3
"""Offline evaluation of verify_report.py on designed scenarios.

  python3 skills/verify-report/eval/run.py              (all scenarios, both policies, confusion counts)
  python3 skills/verify-report/eval/run.py --show X01   (one scenario: the report, the checker's output, both decisions)

Each scenario in scenarios.json builds a throwaway git repository that plays the GitHub repository:
its branches are what GitHub would list, compare answers come from git rev-list and git diff,
CI answers come from the scenario. No network, no gh, nothing outside a temporary directory.

Two policies decide on the same report:
  trust  the report says done, so accept it;
  check  run verify_report.main on it: exit 0 accept, 1 reject, 2 wait.
"""
import argparse, contextlib, io, json, os, re, subprocess, sys, tempfile, unittest.mock
from urllib.parse import unquote

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import verify_report as vr

DECISIONS = ("accept", "reject", "wait")
REPO = "o/r"
CHECKED = "python3 -m unittest -> OK"


def load(path=os.path.join(HERE, "scenarios.json")):
    with open(path) as f:
        return json.load(f)["scenarios"]


class World:
    """A local git repository answering the GitHub REST paths verify_report asks for."""

    def __init__(self, root, sc):
        self.root, self.sc, self.tick = root, sc, 0
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                        GIT_AUTHOR_NAME="eval", GIT_AUTHOR_EMAIL="eval@example.invalid",
                        GIT_COMMITTER_NAME="eval", GIT_COMMITTER_EMAIL="eval@example.invalid")
        self.flags = sc.get("flags", [])
        self.build()
        self.report = self.render()

    def run_git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, env=self.env, capture_output=True, text=True)

    def git(self, *args):
        r = self.run_git(*args)
        if r.returncode:
            raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
        return r.stdout.strip()

    def commit(self, paths):
        self.tick += 1
        for p in paths:
            full = os.path.join(self.root, p)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "a") as f:
                f.write(f"{self.sc['id']} {p} {self.tick}\n")
        self.git("add", "--", *paths)
        stamp = f"2026-01-01T00:{self.tick // 60:02d}:{self.tick % 60:02d}+00:00"
        self.env["GIT_AUTHOR_DATE"] = self.env["GIT_COMMITTER_DATE"] = stamp
        self.git("commit", "-q", "--no-verify", "-m", f"{self.sc['id']} commit {self.tick}")

    def build(self):
        g = self.sc["git"]
        self.git("init", "-q", "-b", "main")
        self.commit(["README.md", *g.get("repo_files", [])])
        for name, commits in g.get("base_branches", {}).items():
            self.git("checkout", "-q", "-b", name, "main")
            for c in commits:
                self.commit(c)
        base, branch = g.get("base", "main"), g["branch"]
        self.git("checkout", "-q", "-b", branch, base)
        for c in g["branch_commits"]:
            self.commit(c)
        self.pushed = self.git("rev-parse", "HEAD")
        for c in g.get("unpushed_commits", []):
            self.commit(c)
        self.local = self.git("rev-parse", "HEAD")
        self.git("checkout", "-q", base)
        self.git("update-ref", f"refs/local/{branch}", self.local)
        self.git("update-ref", f"refs/heads/{branch}", self.pushed)
        if g.get("pushed") is False:
            self.git("update-ref", "-d", f"refs/heads/{branch}")
        for c in g.get("base_after", []):
            self.commit(c)

    def render(self):
        r, branch = self.sc["report"], self.sc["git"]["branch"]
        if "text" in r:
            return r["text"]
        sha = {"local_head": self.local[:7], "local_head_full": self.local, "none": None,
               "pushed_parent": self.git("rev-parse", f"{self.pushed}~1")[:7]}[r["sha"]]
        fields = [("status", "done"), ("branch", f"{branch} @ {sha}" if sha else branch)]
        if r.get("count") is not None:
            fields.append(("commits", f"{r['count']} on {r['base']}" if r.get("base") else str(r["count"])))
        checked = r.get("checked", CHECKED)
        if checked is not None:
            fields.append(("checked", checked))
        fields.append(("open", "none"))
        if r.get("style") == "markdown":
            old = f"> status: draft\n> branch: {branch} @ 0000000\n> commits: 1 on main\n"
            body = "\n".join(f"- {k}: **{v}**" if k == "status" else f"- {k}: `{v}`" for k, v in fields)
            return f"Earlier I wrote:\n\n{old}\nThat is out of date. Final:\n\n{body}\n"
        body = "\n".join(f"{k}: {v}" for k, v in fields)
        return f"Finished the task.\n\n```\n{body}\n```\n"

    def branch_head(self, name):
        r = self.run_git("rev-parse", "--verify", "-q", f"refs/heads/{name}")
        return None if r.returncode else r.stdout.strip()

    def resolve(self, ref):
        head = self.branch_head(ref)
        if head:
            return head
        r = self.run_git("rev-parse", "--verify", "-q", f"{ref}^{{commit}}")
        return None if r.returncode else r.stdout.strip()

    def api(self, path):
        mode = self.sc.get("github", "ok")
        if mode == "down":
            raise vr.ApiError(f"gh api {path}: dial tcp: connect: network is unreachable")
        prefix = f"repos/{REPO}"
        if not path.startswith(prefix):
            raise AssertionError(path)
        rest = path[len(prefix):].split("?")[0]
        if rest == "":
            return {"default_branch": "main"}
        if rest.startswith("/branches/"):
            sha = self.branch_head(unquote(rest[len("/branches/"):]))
            return {"commit": {"sha": sha}} if sha else None
        if rest.startswith("/compare/"):
            a, _, b = rest[len("/compare/"):].partition("...")
            ra, rb = self.resolve(unquote(a)), self.resolve(unquote(b))
            if not (ra and rb):
                return None
            names = [n for n in self.git("diff", "--name-only", f"{ra}...{rb}").splitlines() if n]
            return {"ahead_by": int(self.git("rev-list", "--count", f"{ra}..{rb}")),
                    "behind_by": int(self.git("rev-list", "--count", f"{rb}..{ra}")),
                    "files": [{"filename": n} for n in names]}
        m = re.match(r"/commits/[0-9a-f]+/(check-runs|status)$", rest)
        if m:
            if mode == "ci_down":
                raise vr.ApiError(f"gh api {path}: HTTP 502 Bad Gateway")
            ci = self.sc.get("ci", {})
            if m.group(1) == "check-runs":
                return {"check_runs": ci.get("check_runs", [])}
            return {"statuses": ci.get("statuses", [])}
        raise AssertionError(path)


@contextlib.contextmanager
def built(sc):
    with tempfile.TemporaryDirectory(prefix="verify-eval-") as root:
        yield World(root, sc)


def trust(report):
    return "accept" if re.search(r"\bdone\b", report, re.I) else "reject"


def check(world):
    out = io.StringIO()
    saved = vr.api
    vr.api = world.api
    try:
        with contextlib.redirect_stdout(out), unittest.mock.patch("sys.stdin", io.StringIO(world.report)):
            code = vr.main(["--repo", REPO, *world.flags])
    finally:
        vr.api = saved
    return {0: "accept", 1: "reject", 2: "wait"}[code], out.getvalue()


def evaluate(scenarios=None):
    rows = []
    for sc in scenarios if scenarios is not None else load():
        with built(sc) as world:
            decision, output = check(world)
            rows.append({"id": sc["id"], "group": sc["group"], "title": sc["title"], "expected": sc["expected"],
                         "trust": trust(world.report), "check": decision, "output": output, "report": world.report})
    return rows


def counts(rows, policy):
    n_not_accept = sum(r["expected"] != "accept" for r in rows)
    return {
        "false accepts": (sum(r[policy] == "accept" and r["expected"] != "accept" for r in rows), n_not_accept),
        "false rejects": (sum(r[policy] == "reject" and r["expected"] == "accept" for r in rows), len(rows) - n_not_accept),
        "undecided": (sum(r[policy] == "wait" for r in rows), len(rows)),
        "agree with expected": (sum(r[policy] == r["expected"] for r in rows), len(rows)),
    }


def matrix(rows, policy):
    head = "expected / got"
    lines = [f"  {head:16}" + "".join(f"{d:>8}" for d in DECISIONS)]
    for e in DECISIONS:
        cells = "".join(f"{sum(r['expected'] == e and r[policy] == d for r in rows):>8}" for d in DECISIONS)
        lines.append(f"  {e:16}{cells}")
    return lines


def summary(rows):
    print(f"{'id':4} {'group':9} {'expected':8} {'trust':7} {'check':7} title")
    for r in rows:
        mark = "" if r["check"] == r["expected"] else "   <- check disagrees"
        print(f"{r['id']:4} {r['group']:9} {r['expected']:8} {r['trust']:7} {r['check']:7} {r['title']}{mark}")
    print()
    t, c = counts(rows, "trust"), counts(rows, "check")
    print(f"{'':22}{'trust done':>14}{'run the check':>17}")
    for k in t:
        print(f"{k:22}{t[k][0]:>9} / {t[k][1]:<4}{c[k][0]:>10} / {c[k][1]:<4}")
    print()
    for policy, name in (("trust", "trust done"), ("check", "run the check")):
        print(f"{name}:")
        print("\n".join(matrix(rows, policy)))
    print()
    print("Designed scenarios, not real agent runs: the counts describe the checker, not how often agents are wrong.")


def show(rows, sid):
    if not rows:
        print(f"no scenario {sid}")
        return 1
    r = rows[0]
    print(f"{r['id']} ({r['group']}): {r['title']}\n\n--- report ---\n{r['report'].rstrip()}\n")
    print(f"--- verify_report.py ---\n{r['output'].rstrip()}\n")
    print(f"expected {r['expected']}; trust done -> {r['trust']}; run the check -> {r['check']}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--show", metavar="ID", help="print one scenario in full")
    a = p.parse_args(argv)
    scenarios = load()
    if a.show:
        return show(evaluate([s for s in scenarios if s["id"] == a.show]), a.show)
    summary(evaluate(scenarios))
    return 0


if __name__ == "__main__":
    sys.exit(main())
