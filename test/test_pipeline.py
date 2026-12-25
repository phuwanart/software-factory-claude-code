"""Walk a planned task from plan to release with the agents' files written by hand.

Run: python3 -m unittest discover -s test -p test_pipeline.py
"""

import json
import shutil
import subprocess
import unittest

import fake_gh
from sandbox import ROOT, Sandbox

PLAN = "# M1 — Greeting\n\n## M1-T1 — Greet by name\n\n- Do: greet the user by name.\n"


class PipelineTest(Sandbox):
    def setUp(self):
        super().setUp()
        shutil.copytree(ROOT / "templates" / "docs", self.repo / "docs")
        self.write("docs/tasks/M1.md", PLAN)
        self.write("docs/progress.md", "# Progress\n\n## M1 — Greeting\n\n- [ ] M1-T1 Greet by name\n")
        self.commit("Plan M1")
        self.git("push", "-q", "origin", "develop")
        db = fake_gh.load(self.state)
        db["issues"].append({"number": 5, "title": "M1-T1: Greet by name", "body": PLAN, "state": "OPEN",
                             "url": "https://github.com/o/r/issues/5", "author": {"login": "operator"},
                             "labels": [{"name": "factory"}], "comments": []})
        self.state.write_text(json.dumps(db))

    def stage(self):
        return json.loads((self.folder / "job.json").read_text())["stage"]

    def to_gate(self, tick=True, also=None):
        """Take the issue through intake, spec and a build, up to the gate."""
        self.job = self.tool("job", "create", "5").strip()
        self.folder = self.repo / "factory" / "jobs" / self.job
        self.wt = self.repo / ".worktrees" / self.job
        (self.folder / "intake.md").write_text("DECISION: ACCEPT\nRISK: low\nSURFACES: none\nRESCOPED: no\n\n## Summary\n- ok\n")
        self.tool("route", self.job)
        self.tool("job", "advance", self.job, "spec")
        (self.folder / "spec.md").write_text("# Greet by name\n")
        self.tool("job", "advance", self.job, "build")
        self.write("greet.txt", "hello\n", self.wt)
        if tick:
            self.write("docs/progress.md", "# Progress\n\n## M1 — Greeting\n\n- [x] M1-T1 Greet by name\n", self.wt)
        if also:
            self.write(also, "changed\n", self.wt)
        self.commit("Greet by name", self.wt)
        self.git("push", "-q", "-u", "origin", f"factory/{self.job}", cwd=self.wt)
        subprocess.run(["gh", "pr", "create", "--draft", "--base", "develop", "--head", f"factory/{self.job}",
                        "--title", "Greet by name", "--body", "Closes #5"], check=True, capture_output=True)
        (self.folder / "build.md").write_text("STATUS: READY\n")
        self.tool("job", "advance", self.job, "gate")

    def to_approve(self, n=1):
        """Take a job in the gate through round n's gate and review."""
        self.assertIn("GATE: PASS", self.tool("gate", self.job))
        self.tool("job", "advance", self.job, "review")
        (self.folder / f"round-{n}" / "review-code.md").write_text("VERDICT: PASS\n")
        self.tool("job", "advance", self.job, "approve")

    def approve(self):
        (self.folder / "decision.md").write_text("APPROVE\n\n## Why\nFine.\n")

    def test_a_conflict_goes_back_to_the_builder(self):
        self.to_gate()
        self.to_approve()
        self.approve()
        self.feature("greet", "Greet the world")  # another job lands first, in the same file
        self.assertIn("round 2", self.tool("job", "merge", self.job))
        self.assertEqual(self.stage(), "build")
        self.assertIn("greet.txt", (self.folder / "round-1" / "merge-conflict.md").read_text())
        self.assertEqual(self.git("status", "--porcelain", cwd=self.wt), "")
        labels = [label["name"] for label in fake_gh.load(self.state)["issues"][0]["labels"]]
        self.assertNotIn("factory:needs-human", labels)

        subprocess.run(["git", "merge", "origin/develop"], cwd=self.wt, capture_output=True)
        self.write("greet.txt", "hello world\n", self.wt)
        self.commit("Merge origin/develop", self.wt)
        self.git("push", "-q", "origin", f"factory/{self.job}", cwd=self.wt)
        self.tool("job", "advance", self.job, "gate")
        self.to_approve(2)
        self.tool("job", "merge", self.job, ok=False)  # round 1's approval doesn't cover round 2
        self.approve()
        self.assertIn("merged PR #1", self.tool("job", "merge", self.job))
        self.assertEqual(self.on("origin/develop", "greet.txt"), "hello world")

    def test_a_conflict_in_the_cost_doc_alone_resolves_itself(self):
        self.to_gate(also="docs/cost.md")
        self.to_approve()
        self.approve()
        other = "| 000 | - | Other | #9 | 1 | 2026-12-01 10:00 | 2026-12-01 10:05 | 5m | $1.00 |"
        self.git("switch", "-q", "-c", "feature/cost", "origin/develop")
        self.write("docs/cost.md", f"# AI cost\n\n<!-- factory/bin/job writes everything below this line -->\n\n{other}\n")
        self.commit("Another job's cost")
        self.git("push", "-q", "origin", "feature/cost:develop")
        self.git("switch", "-q", "develop")
        self.assertIn("merged PR #1", self.tool("job", "merge", self.job))
        doc = self.on("origin/develop", "docs/cost.md")
        self.assertIn(other, doc)
        self.assertIn("| 001 | M1 | M1-T1: Greet by name | #1 |", doc)

    def test_a_conflict_in_the_last_round_goes_to_a_human(self):
        self.to_gate()
        self.to_approve()
        self.approve()
        job = json.loads((self.folder / "job.json").read_text())
        (self.folder / "job.json").write_text(json.dumps({**job, "round_limit": 1}))
        self.feature("greet", "Greet the world")
        self.assertIn("conflicts with develop", self.tool("job", "merge", self.job))
        self.assertEqual(self.stage(), "needs-human")

    def test_a_task_reaches_develop_and_a_release(self):
        self.to_gate()
        self.to_approve()
        self.approve()
        self.assertIn("merged PR #1", self.tool("job", "merge", self.job))
        self.assertEqual(self.stage(), "merged")
        self.assertEqual(self.on("origin/develop", "greet.txt"), "hello")
        self.assertIn("| 001 | M1 | M1-T1: Greet by name | #1 | 1 |", self.on("origin/develop", "docs/cost.md"))
        self.tool("release", "start", "0.1.0")
        self.assertIn("- Greet by name (#1)", self.on("origin/release/0.1.0", "CHANGELOG.md"))
        self.tool("release", "ready", "0.1.0")
        self.merge(2)
        self.tool("release", "finish", "0.1.0")
        self.assertEqual(self.on("origin/main", "greet.txt"), "hello")
        self.assertEqual(self.on("origin/develop", "VERSION"), "0.1.0")

    def test_the_queue_does_not_ask_github_to_filter_by_label(self):
        # GitHub's label filter lags: an issue opened seconds ago would be missing from the queue.
        db = fake_gh.load(self.state)
        db["issues"].append({**db["issues"][0], "number": 6, "title": "Not for the factory", "labels": []})
        self.state.write_text(json.dumps(db))
        self.assertEqual(self.tool("job", "queue").splitlines(), ["new\t5\t-\t-\tM1-T1: Greet by name"])
        listing = next(c for c in fake_gh.load(self.state)["calls"] if c[:2] == ["issue", "list"])
        self.assertNotIn("--label", listing)

    def test_the_gate_fails_an_unticked_task(self):
        self.to_gate(tick=False)
        self.assertIn("M1-T1 isn't ticked", self.tool("gate", self.job, ok=False))
        self.assertIn("docs/progress.md: M1-T1 isn't ticked", (self.folder / "round-1" / "checks.md").read_text())
        self.tool("job", "advance", self.job, "review", ok=False)
        self.tool("job", "advance", self.job, "build")
        self.assertEqual(self.stage(), "build")

    def test_the_gate_fails_a_changed_plan(self):
        self.to_gate(also="docs/requirement.md")
        self.assertIn("docs/requirement.md", self.tool("gate", self.job, ok=False))


if __name__ == "__main__":
    unittest.main()
