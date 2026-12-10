"""Tests for verify_report.py with a fake GitHub. Run: python3 -m unittest skills/verify-report/test_verify_report.py"""
import contextlib, io, os, sys, unittest, unittest.mock

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verify_report as vr

SHA = "fa19c3d" + "0" * 33
RECEIPT = """Done, PR 60 is open.

```
status: done
branch: claude/task @ fa19c3d
commits: 2 on origin/main
checked: land_check.py -> ok to land
open: none
```
"""


class Fake:
    """A GitHub with one branch; fields are changed per test."""

    def __init__(self):
        self.head, self.ahead, self.behind = SHA, 2, 0
        self.runs = [{"name": "checks", "status": "completed", "conclusion": "success"}]
        self.statuses = []
        self.fail = False
        self.base_files = ["uv.lock"]

    def __call__(self, path):
        if self.fail:
            raise vr.ApiError("boom")
        if path == "repos/o/r/branches/claude/task":
            return {"commit": {"sha": self.head}}
        if path.startswith("repos/o/r/branches/"):
            return None
        if path.startswith("repos/o/r/compare/main..."):
            return {"ahead_by": self.ahead, "behind_by": self.behind, "files": [{"filename": "tools/x.py"}]}
        if path.startswith("repos/o/r/compare/" + SHA[:7]) or path.startswith("repos/o/r/compare/" + SHA):
            return {"files": [{"filename": f} for f in self.base_files]}
        if path.startswith("repos/o/r/compare/"):
            return None
        if "/check-runs" in path:
            return {"check_runs": self.runs}
        if path.endswith("/status"):
            return {"statuses": self.statuses}
        if path == "repos/o/r":
            return {"default_branch": "main"}
        raise AssertionError(path)


class T(unittest.TestCase):
    def setUp(self):
        self.gh = Fake()
        self._api, vr.api = vr.api, self.gh

    def tearDown(self):
        vr.api = self._api

    def run_on(self, text, *extra):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), unittest.mock.patch("sys.stdin", io.StringIO(text)):
            code = vr.main(["--repo", "o/r", *extra])
        return code, out.getvalue()

    def test_parse(self):
        r = vr.parse(RECEIPT)
        self.assertEqual((r["status"], r["branch"], r["sha"], r["count"], r["base"]),
                         ("done", "claude/task", "fa19c3d", 2, "main"))

    def test_parse_last_receipt_wins_and_bullets(self):
        r = vr.parse("status: draft\nbranch: old @ 1234567\n- status: **done**\n- branch: `claude/task @ fa19c3d`\n")
        self.assertEqual((r["status"], r["branch"], r["sha"]), ("done", "claude/task", "fa19c3d"))

    def test_matches(self):
        code, out = self.run_on(RECEIPT)
        self.assertEqual(code, 0, out)
        self.assertIn("report matches", out)

    def test_wrong_sha_is_false_done(self):
        self.gh.head = "abcdef1" + "0" * 33
        code, out = self.run_on(RECEIPT)
        self.assertEqual(code, 1)
        self.assertIn("false done", out)
        self.assertIn("head is abcdef1", out)

    def test_branch_not_pushed(self):
        code, out = self.run_on(RECEIPT.replace("claude/task", "claude/other"))
        self.assertEqual(code, 1)
        self.assertIn("not on GitHub", out)

    def test_commit_count_and_behind(self):
        self.gh.ahead, self.gh.behind = 3, 1
        code, out = self.run_on(RECEIPT)
        self.assertEqual(code, 1)
        self.assertIn("3 on main, report says 2, 1 behind main", out)

    def test_behind_base_differs(self):
        self.gh.behind = 5
        code, out = self.run_on(RECEIPT)
        self.assertEqual(code, 1)
        self.assertIn("needs a rebase", out)

    def test_behind_ok_when_no_shared_file(self):
        self.gh.behind = 2
        code, out = self.run_on(RECEIPT, "--behind-ok")
        self.assertEqual(code, 0, out)
        self.assertIn("share no file", out)
        self.gh.base_files = ["tools/x.py"]
        code, out = self.run_on(RECEIPT, "--behind-ok")
        self.assertEqual(code, 1)
        self.assertIn("shared: tools/x.py", out)

    def test_branch_name_is_quoted(self):
        seen = []
        orig = self.gh.__call__
        vr.api = lambda path: seen.append(path) or orig(path)
        self.run_on(RECEIPT.replace("claude/task", "fix#12?ref=x"))
        self.assertIn("repos/o/r/branches/fix%2312%3Fref%3Dx", seen)

    def test_status_with_punctuation(self):
        self.assertEqual(vr.parse("status: done.\nbranch: b @ 1234567")["status"], "done")

    def test_gh_missing_cannot_tell(self):
        vr.api = self._api
        with unittest.mock.patch("subprocess.run", side_effect=FileNotFoundError("gh")):
            code, out = self.run_on(RECEIPT)
        self.assertEqual(code, 2)

    def test_ci_failed(self):
        self.gh.runs.append({"name": "e2e", "status": "completed", "conclusion": "failure"})
        code, out = self.run_on(RECEIPT)
        self.assertEqual(code, 1)
        self.assertIn("failed: e2e", out)
        self.assertIn("status done, but CI failed", out)

    def test_ci_running_cannot_tell(self):
        self.gh.statuses = [{"context": "deploy", "state": "pending"}]
        code, out = self.run_on(RECEIPT)
        self.assertEqual(code, 2)
        self.assertIn("cannot tell yet: ci: running: deploy", out)

    def test_no_ci_is_fine(self):
        self.gh.runs = []
        code, out = self.run_on(RECEIPT)
        self.assertEqual(code, 0, out)

    def test_done_without_checked(self):
        code, out = self.run_on(RECEIPT.replace("checked: land_check.py -> ok to land\n", ""))
        self.assertEqual(code, 1)
        self.assertIn("without a `checked:` line", out)

    def test_draft_with_failed_ci_is_not_false_done(self):
        self.gh.runs[0]["conclusion"] = "failure"
        code, out = self.run_on(RECEIPT.replace("status: done", "status: draft"))
        self.assertEqual(code, 1)
        self.assertNotIn("false done", out)

    def test_base_defaults_to_repo_default_branch(self):
        code, out = self.run_on(RECEIPT.replace("commits: 2 on origin/main", "commits: 2"))
        self.assertEqual(code, 0, out)

    def test_no_receipt(self):
        code, out = self.run_on("just some text")
        self.assertEqual(code, 1)
        self.assertIn("no `branch:` line", out)

    def test_api_error(self):
        self.gh.fail = True
        code, out = self.run_on(RECEIPT)
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
