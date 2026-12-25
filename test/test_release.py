"""Tests for factory/bin/release. Run: python3 -m unittest discover -s test -p test_release.py"""

import subprocess
from datetime import date

from sandbox import Sandbox


class ReleaseTest(Sandbox):
    def worktree(self, name):
        return self.repo / ".worktrees" / name

    def ship(self, version, *hotfix):
        """A release or hotfix from start to finish."""
        self.tool("release", *(("hotfix", version, *hotfix) if hotfix else ("start", version)))
        self.tool("release", "ready", version)
        self.merge(len(self.prs()))
        self.tool("release", "finish", version)

    def is_ancestor(self, a, b):
        self.git("fetch", "-q", "--tags", "origin")
        return subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=self.repo).returncode == 0

    def test_start_drafts_the_first_release(self):
        self.feature("x", "Add x")
        self.tool("release", "start", "1.0.0")
        self.assertEqual(self.on("origin/release/1.0.0", "VERSION"), "1.0.0")
        log = self.on("origin/release/1.0.0", "CHANGELOG.md")
        self.assertIn(f"## [1.0.0] - {date.today().isoformat()}", log)
        self.assertIn("- Add x (#1)", log)
        self.assertLess(log.index("## [Unreleased]"), log.index("## [1.0.0]"))
        pr = self.prs()[-1]
        self.assertEqual((pr["base"], pr["head"], pr["isDraft"]), ("main", "release/1.0.0", True))
        self.assertEqual(self.git("branch", "--show-current"), "develop")
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_start_keeps_what_was_written_under_unreleased(self):
        self.write("CHANGELOG.md", "# Changelog\n\n## [Unreleased]\n\n- By hand\n\n## [0.1.0] - 2026-01-01\n\n- Old\n")
        self.commit("Write the changelog")
        self.git("push", "-q", "origin", "develop")
        self.tool("release", "start", "1.0.0")
        log = self.on("origin/release/1.0.0", "CHANGELOG.md")
        order = [log.index(s) for s in ("## [Unreleased]", "## [1.0.0]", "- By hand", "## [0.1.0]", "- Old")]
        self.assertEqual(order, sorted(order))

    def test_start_refuses_bad_versions_and_a_second_release(self):
        self.tool("release", "start", "1.0", ok=False)
        self.git("tag", "v1.10.0")
        self.git("push", "-q", "origin", "v1.10.0")
        self.tool("release", "start", "1.9.0", ok=False)
        self.tool("release", "start", "1.10.0", ok=False)
        self.assertEqual(self.prs(), [])
        self.tool("release", "start", "1.11.0")
        self.assertIn("release/1.11.0", self.tool("release", "start", "1.12.0", ok=False))

    def test_ready_stops_on_failing_checks(self):
        self.tool("release", "start", "1.0.0")
        self.write("broken", "", self.worktree("release-1.0.0"))
        self.assertIn("uncommitted", self.tool("release", "ready", "1.0.0", ok=False))
        self.commit("Break it", self.worktree("release-1.0.0"))
        self.assertIn("checks.sh", self.tool("release", "ready", "1.0.0", ok=False))
        self.assertTrue(self.prs()[-1]["isDraft"])

    def test_ready_stops_on_a_conflict_and_leaves_the_worktree_usable(self):
        self.tool("release", "start", "1.0.0")
        wt = self.worktree("release-1.0.0")
        self.write("app.txt", "release\n", wt)
        self.commit("Change it here", wt)
        self.git("switch", "-q", "main")
        self.write("app.txt", "main\n")
        self.commit("Change it there")
        self.git("push", "-q", "origin", "main")
        self.assertIn("app.txt", self.tool("release", "ready", "1.0.0", ok=False))
        self.assertEqual(self.git("status", "--porcelain", cwd=wt), "")
        self.assertEqual((wt / "app.txt").read_text(), "release\n")

    def test_finish_waits_for_a_human_merge(self):
        self.tool("release", "start", "1.0.0")
        self.tool("release", "ready", "1.0.0")
        self.assertFalse(self.prs()[-1]["isDraft"])
        self.assertIn("isn't merged", self.tool("release", "finish", "1.0.0", ok=False))
        self.assertEqual(self.git("ls-remote", "--tags", "origin"), "")
        self.assertEqual(self.prs()[-1]["state"], "OPEN")

    def test_finish_tags_and_merges_back(self):
        self.tool("release", "start", "1.0.0")
        self.tool("release", "ready", "1.0.0")
        self.merge(1)
        self.feature("late", "Land on develop meanwhile")
        self.tool("release", "finish", "1.0.0")
        self.git("fetch", "-q", "--tags", "origin")
        self.assertEqual(self.git("rev-parse", "v1.0.0^{commit}"), self.prs()[0]["mergeCommit"]["oid"])
        self.assertEqual(self.on("origin/develop", "VERSION"), "1.0.0")
        self.assertTrue(self.is_ancestor("v1.0.0", "origin/develop"))
        self.assertFalse(self.worktree("release-1.0.0").exists())
        self.assertNotIn("release/1.0.0", self.git("ls-remote", "--heads", "origin"))
        self.assertEqual(self.git("branch", "--list", "release/*"), "")
        self.assertIn("already", self.tool("release", "finish", "1.0.0"))

    def test_finish_can_be_run_again_after_it_failed_halfway(self):
        self.tool("release", "start", "1.0.0")
        self.tool("release", "ready", "1.0.0")
        self.merge(1)
        wt = self.worktree("release-1.0.0")
        self.write("factory/checks.sh", "exit 1\n", wt)
        self.commit("Break the checks", wt)
        self.tool("release", "finish", "1.0.0", ok=False)
        self.write("factory/checks.sh", "test ! -e broken\n", wt)
        self.commit("Repair the checks", wt)
        self.tool("release", "finish", "1.0.0")
        self.assertEqual(self.on("origin/develop", "VERSION"), "1.0.0")
        self.assertEqual(len(self.git("tag", "--list").splitlines()), 1)

    def test_finish_works_when_github_already_deleted_the_branch(self):
        self.tool("release", "start", "1.0.0")
        self.tool("release", "ready", "1.0.0")
        self.merge(1)
        self.git("push", "-q", "origin", "--delete", "release/1.0.0")
        self.tool("release", "finish", "1.0.0")
        self.assertEqual(self.on("origin/develop", "VERSION"), "1.0.0")

    def test_the_next_release_lists_only_what_is_new(self):
        self.feature("x", "Add x")
        self.ship("1.0.0")
        self.feature("y", "Add y")
        self.tool("release", "start", "1.1.0")
        new = self.on("origin/release/1.1.0", "CHANGELOG.md").split("## [1.1.0]")[1].split("## [1.0.0]")[0]
        self.assertEqual([line for line in new.splitlines() if line.startswith("- ")], ["- Add y (#4)"])

    def test_hotfix_starts_from_production(self):
        self.ship("1.0.0")
        self.feature("y", "Add y")
        self.tool("release", "hotfix", "1.0.1", "Fix the total")
        files = self.git("ls-tree", "--name-only", "origin/hotfix/1.0.1")
        self.assertNotIn("y.txt", files)
        self.assertIn("- Fix the total", self.on("origin/hotfix/1.0.1", "CHANGELOG.md"))
        self.assertIn("Fix the total", self.prs()[-1]["title"])

    def test_a_hotfix_during_a_release_reaches_both(self):
        self.ship("1.0.0")
        self.tool("release", "start", "1.1.0")
        self.ship("1.0.1", "Fix the total")
        self.assertEqual(self.on("origin/develop", "VERSION"), "1.0.1")
        self.tool("release", "ready", "1.1.0")
        self.assertTrue(self.is_ancestor("v1.0.1", "origin/release/1.1.0"))
        self.assertEqual(self.on("origin/release/1.1.0", "VERSION"), "1.1.0")
        log = self.on("origin/release/1.1.0", "CHANGELOG.md")
        order = [log.index(f"## [{v}]") for v in ("Unreleased", "1.1.0", "1.0.1", "1.0.0")]
        self.assertEqual(order, sorted(order))
        self.assertNotIn("<<<<", log)

    def test_ready_refuses_a_version_that_was_overtaken(self):
        self.ship("1.0.0")
        self.tool("release", "hotfix", "1.0.1", "Fix the total")
        self.ship("1.1.0")
        self.assertIn("1.1.0", self.tool("release", "ready", "1.0.1", ok=False))

    def test_a_version_belongs_to_one_branch(self):
        self.ship("1.0.0")
        self.tool("release", "start", "1.0.1")
        self.assertIn("release/1.0.1", self.tool("release", "hotfix", "1.0.1", "Fix the total", ok=False))
        self.assertEqual(len(self.prs()), 3)

    def test_a_long_history_fits_in_the_pr(self):
        for i in range(12):
            self.git("commit", "-q", "--allow-empty", "-m", f"{i} " + "x" * 6000)
        self.git("push", "-q", "origin", "develop")
        self.tool("release", "start", "1.0.0")
        self.assertLess(len(self.prs()[0]["body"]), 65536)
        self.assertIn("- 0 xxx", self.on("origin/release/1.0.0", "CHANGELOG.md"))

    def test_old_release_branches_do_not_block_a_new_one(self):
        self.git("tag", "v1.0.0")
        self.git("push", "-q", "origin", "v1.0.0", "develop:refs/heads/release/legacy", "develop:refs/heads/release/0.9.0")
        self.tool("release", "start", "1.1.0")

    def test_runs_from_inside_the_release_worktree(self):
        self.tool("release", "start", "1.0.0")
        wt = self.worktree("release-1.0.0")
        res = subprocess.run([str(wt / "factory" / "bin" / "release"), "ready", "1.0.0"], cwd=wt, capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_a_dev_version_on_develop_does_not_break_the_merge_back(self):
        self.write("VERSION", "0.1.0\n")
        self.commit("Add a version")
        self.git("push", "-q", "origin", "develop")
        self.tool("release", "start", "1.0.0")
        self.write("VERSION", "1.1.0-dev\n")
        self.commit("Open the next version")
        self.git("push", "-q", "origin", "develop")
        self.tool("release", "ready", "1.0.0")
        self.merge(1)
        self.tool("release", "finish", "1.0.0")
        self.assertEqual(self.on("origin/develop", "VERSION"), "1.1.0-dev")

    def test_finish_works_from_a_clone_that_never_had_the_branch(self):
        self.tool("release", "start", "1.0.0")
        self.tool("release", "ready", "1.0.0")
        self.merge(1)
        self.git("push", "-q", "origin", "--delete", "release/1.0.0")
        self.git("worktree", "remove", "--force", str(self.worktree("release-1.0.0")))
        self.git("branch", "-D", "release/1.0.0")
        self.tool("release", "finish", "1.0.0")
        self.assertEqual(self.on("origin/develop", "VERSION"), "1.0.0")
        self.assertTrue(self.is_ancestor("v1.0.0", "origin/develop"))

    def test_moves_a_plain_unreleased_heading_too(self):
        self.write("CHANGELOG.md", "# Changelog\n\n## Unreleased\n\n- By hand\n\n## 0.1.0\n\n- Old\n")
        self.commit("Write the changelog")
        self.git("push", "-q", "origin", "develop")
        self.tool("release", "start", "1.0.0")
        log = self.on("origin/release/1.0.0", "CHANGELOG.md")
        self.assertEqual(log.count("nreleased"), 1)
        order = [log.index(s) for s in ("Unreleased", "## [1.0.0]", "- By hand", "## 0.1.0")]
        self.assertEqual(order, sorted(order))

    def test_a_hotfix_is_checked_with_the_checks_of_its_own_code(self):
        self.ship("1.0.0")
        self.write("new-tool", "")
        self.write("factory/checks.sh", "test -e new-tool\n")
        self.commit("Check with a tool production lacks")
        self.git("pull", "-q", "--no-rebase", "origin", "develop")
        self.git("push", "-q", "origin", "develop")
        self.ship("1.0.1", "Fix the total")
        self.assertEqual(self.on("origin/main", "VERSION"), "1.0.1")
