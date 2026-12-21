# Does `/verify-report` change the decision?

An agent ends its task with `status: done`. The reviewer can trust that line, or run `/verify-report`, which compares the report with GitHub: is the branch at the reported sha, is the commit count right, is it behind its base, is CI green on that sha. This page measures how often the two policies reach the right decision on 30 designed scenarios.

**What this is not.** These are scenarios I wrote to exercise the checker. They are not runs of real agents, and the mix (10 correct, 10 wrong, 10 with missing data) is chosen, not observed. The numbers say how the checker behaves on these cases. They say nothing about how often real agents report a false done.

## Run it

```bash
python3 skills/verify-report/eval/run.py
```

One scenario in full (the report, the checker's output, both decisions):

```bash
python3 skills/verify-report/eval/run.py --show X02
```

Standard library and `git` only. No network, no `gh`, no access to any real repository.

## Method

- **Scenarios.** [`skills/verify-report/eval/scenarios.json`](../skills/verify-report/eval/scenarios.json) lists 30 cases: 10 correct reports, 10 reports that contradict GitHub (wrong sha, unpushed commit, branch never pushed, behind its base on a shared file, wrong commit count, failed, errored or timed-out CI, invented test evidence), and 10 with missing data (CI running, pending or queued, GitHub unreachable, CI API failing, no CI run yet, and receipts with no sha, no count, no `checked:` line or no receipt at all).
- **Expected decisions were fixed first.** Each scenario carries the decision a careful reviewer should make: `accept`, `reject` (send it back) or `wait`. The file was committed on its own, before the commit that adds the evaluation code: compare `git log -- skills/verify-report/eval/scenarios.json` with `git log -- skills/verify-report/eval/run.py`.
- **A real git repository per scenario.** The runner builds a throwaway repository in a temporary directory: branches, commits on the base after the fork, local commits that were never pushed. A small fake GitHub answers the REST paths `verify_report.py` asks for. Branch heads and compare results (`ahead_by`, `behind_by`, changed files) come from `git rev-parse`, `git rev-list` and `git diff` on that repository. CI answers and outages come from the scenario. Commit dates are fixed, so the shas are the same on every run.
- **Two policies on the same report.** *Trust done* accepts any report that says done. *Run the check* calls `verify_report.main` unchanged and maps its exit code: 0 accept, 1 reject, 2 wait.
- **Counts.** A false accept is an `accept` where the expected decision is `reject` or `wait` (denominator 20). A false reject is a `reject` where the expected decision is `accept` (denominator 10). Undecided counts every `wait` (denominator 30).

## Results

|                     | trust done | run the check |
|---------------------|-----------:|--------------:|
| false accepts       |    20 / 20 |        2 / 20 |
| false rejects       |     0 / 10 |        0 / 10 |
| undecided           |     0 / 30 |        5 / 30 |
| agree with expected |    10 / 30 |       28 / 30 |

Rows are the expected decision, columns the checker's decision:

| run the check | accept | reject | wait |
|---|---:|---:|---:|
| expected accept | 10 | 0 | 0 |
| expected reject | 1 | 13 | 0 |
| expected wait | 1 | 0 | 5 |

Trust done puts all 30 in the accept column. Every scenario's report says done, so this baseline accepts every wrong and every incomplete report by construction. The informative column is the checker's.

All five `wait` outcomes are expected waits (running, pending and queued CI, GitHub down, CI API failing). Every reject names the right reason: the wrong sha, the missing count, the shared file and so on (`--show <id>` prints it).

## Where the check is wrong

Two of 30, both false accepts:

- **M06: no CI run yet.** The repository has a workflow, the agent pushed a few seconds ago, and GitHub has no check runs on the sha yet. `verify_report.py` treats "no checks" as passing, with the note `no checks on this sha`, so it accepts. This is documented behaviour that keeps repositories without CI usable: C03 gets the same answer from GitHub, and accept is right there. Through the check-runs and status APIs the two cases look the same. Telling them apart needs one more question to GitHub, for example whether the repository has workflow files. That is a behaviour change, so it is recorded as finding F7 in `docs/quality/findings.md` and not fixed here.
- **X10: invented test evidence.** The `checked:` line says `pytest -> 214 passed` in a repository with no tests and no CI. The checker only requires that the line exists, by design: it does not read code or rerun tests. CI is the only independent evidence it has, and here there is none.

## Worked example: green CI on the wrong commit

Scenario X02. The agent pushed one commit, made a second commit locally, and reported the local one:

```
status: done
branch: claude/unpushed @ ff2ccdb
commits: 2 on main
checked: python3 -m unittest -> OK
open: none
```

CI on GitHub is green, so a reviewer who glances at the PR sees a green check next to a done report. The checker's output:

```
branch   differs  head is 2144238, report says ff2ccdb
commits  differs  1 on main, report says 2
ci       ok       1 check(s) green
report differs (false done): branch: head is 2144238, report says ff2ccdb; commits: 1 on main, report says 2
```

The green run belongs to `2144238`, a commit the report does not describe. The commit it does describe, `ff2ccdb`, is not on GitHub at all. Trusting done would approve work nobody can see. The check flips the decision from accept to send back, and its first line says why.

## Field notes (real use, separate from the scenarios)

[`docs/field-notes/daylik.md`](field-notes/daylik.md) logs the first days of running the check on a real repository. It is too thin for rates: the notes do not record how many reports were checked in total (the totals table is filled only at the end of the window), so there is no denominator. What the log lines do show:

| What | Count | Line in the notes |
|---|---:|---|
| Entries of kind `false-done` | 2 | 32, 35 |
| False done caught by the check before merge (branch 7 commits behind main) | 1 | 32 |
| Problem the check could not see: PR CI green and `report matches`, then main's own CI went red on a flaky e2e test after the merge | 1 | 35 |
| Repository with no CI, so the check showed "no checks" and the `checked:` line carried the proof (the M06/C03 situation) | 1 | 31 |
| Approval refused because the "yes" named no action and no sha (a separate gate, not this checker) | 2 | 26, 30 |

One catch and one miss are anecdotes, not a measurement; the scenario table above is the measurement of the checker.

## Limits

- Designed scenarios with a chosen mix. Change the mix and the totals change; the per-scenario outcomes are the stable result.
- The fake GitHub covers only the paths `verify_report.py` uses, with git playing the server. Real GitHub details are not modelled: pagination past 100 check runs, the 300-file limit of compare, rate limits, delays between a push and the API seeing it.
- "Expected" is one reviewer's judgement, written down in advance. M06 and M07 are the cases where another reviewer might choose differently.
- Trust done is the simplest baseline. A careful reviewer who opens the PR would catch some of these cases by hand. This compares the checker with not checking, not with a person checking.
