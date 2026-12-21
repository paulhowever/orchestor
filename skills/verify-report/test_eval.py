"""Tests for the verify-report evaluation. Run: python3 -m unittest skills/verify-report/test_eval.py"""
import contextlib, io, os, sys, unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "eval"))
import run as ev


class Fixtures(unittest.TestCase):
    def test_thirty_scenarios_in_three_groups(self):
        s = ev.load()
        self.assertEqual(len(s), 30)
        self.assertEqual(len({x["id"] for x in s}), 30)
        for g in ("correct", "mismatch", "missing"):
            self.assertEqual(sum(x["group"] == g for x in s), 10, g)
        self.assertTrue(all(x["expected"] in ev.DECISIONS for x in s))

    def test_required_kinds_are_covered(self):
        s = ev.load()
        self.assertTrue(any(x["report"].get("sha") == "pushed_parent" for x in s))
        self.assertTrue(any(x["git"].get("base_after") and x["expected"] == "reject" for x in s))
        self.assertTrue(any(r.get("conclusion") == "failure" for x in s for r in x["ci"].get("check_runs", [])))
        self.assertTrue(any(r.get("status") == "in_progress" for x in s for r in x["ci"].get("check_runs", [])))
        self.assertTrue(any(x.get("github") == "down" for x in s))


class Repo(unittest.TestCase):
    def test_fake_github_reads_the_local_repo(self):
        sc = {x["id"]: x for x in ev.load()}["C07"]
        with ev.built(sc) as world:
            head = world.api("repos/o/r/branches/claude/side-docs")["commit"]["sha"]
            cmp = world.api(f"repos/o/r/compare/main...{head}")
            self.assertEqual((cmp["ahead_by"], cmp["behind_by"]), (1, 2))
            self.assertEqual({f["filename"] for f in cmp["files"]}, {"docs/side.md"})
            self.assertIsNone(world.api("repos/o/r/branches/claude/nope"))

    def test_shas_are_reproducible(self):
        sc = {x["id"]: x for x in ev.load()}["X02"]
        with ev.built(sc) as a:
            first = a.report
        with ev.built(sc) as b:
            self.assertEqual(first, b.report)

    def test_unpushed_commit_is_not_on_github(self):
        sc = {x["id"]: x for x in ev.load()}["X02"]
        with ev.built(sc) as world:
            pushed = world.api("repos/o/r/branches/claude/unpushed")["commit"]["sha"]
            self.assertNotIn(pushed[:7], world.report)

    def test_github_down_raises(self):
        sc = {x["id"]: x for x in ev.load()}["M04"]
        with ev.built(sc) as world:
            with self.assertRaises(ev.vr.ApiError):
                world.api("repos/o/r")


class Policies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = ev.evaluate()

    def test_every_scenario_gets_a_decision_from_both_policies(self):
        self.assertEqual(len(self.rows), 30)
        for r in self.rows:
            self.assertIn(r["trust"], ev.DECISIONS)
            self.assertIn(r["check"], ev.DECISIONS)

    def test_trust_accepts_every_done(self):
        self.assertTrue(all(r["trust"] == "accept" for r in self.rows))

    def test_summary_has_denominators(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = ev.main([])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertRegex(text, r"false accepts\s+\d+ / 20")
        self.assertRegex(text, r"false rejects\s+\d+ / 10")
        self.assertRegex(text, r"undecided\s+\d+ / 30")

    def test_show_prints_the_checker_output(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ev.main(["--show", "X01"])
        self.assertIn("false done", out.getvalue())


if __name__ == "__main__":
    unittest.main()
