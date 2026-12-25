"""Tests for factory/bin/guard. Run: python3 -m unittest test/test_guard.py"""

import json
import shutil
import subprocess
import tempfile
import unittest
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True, capture_output=True)


class GuardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        cls.repo, cls.feature, cls.job, cls.other = (root / n for n in ("repo", "feature", "job", "other"))
        (cls.repo / "factory" / "bin").mkdir(parents=True)
        shutil.copy(ROOT / "factory" / "config.json", cls.repo / "factory")
        cls.script = shutil.copy(ROOT / "factory" / "bin" / "guard", cls.repo / "factory" / "bin")
        git(cls.repo, "init", "-b", "main")
        git(cls.repo, "commit", "--allow-empty", "-m", "start")
        git(cls.repo, "switch", "-c", "develop")
        git(cls.repo, "worktree", "add", "-b", "feature/x", str(cls.feature))
        git(cls.repo, "worktree", "add", "-b", "factory/001-a", str(cls.job))
        cls.other.mkdir()
        git(cls.other, "init", "-b", "main")
        loader = SourceFileLoader("guard", str(cls.script))
        cls.guard = module_from_spec(spec_from_loader("guard", loader))
        loader.exec_module(cls.guard)

    def check(self, cwd, commands, blocked):
        for command in commands:
            with self.subTest(command=command):
                self.assertEqual(bool(self.guard.blocked(command, str(cwd))), blocked)

    def test_blocks_history_changes_on_a_shared_branch(self):
        self.check(self.repo, ["git commit -m x", "git merge feature/x", "git cherry-pick abc", "git revert abc",
                               "git push", "git push origin", "git push origin HEAD", "git add a && git commit -m x",
                               "git add a\ngit commit -m x", "FOO=1 git -c a=b commit -m x", "(git commit -m x)",
                               f"cd {self.job} && git status; cd {self.repo} && git commit -m x"], True)

    def test_blocks_pushes_to_a_shared_branch_from_anywhere(self):
        self.check(self.feature, ["git push origin main", "git push origin HEAD:main", "git push origin +develop",
                                  "git push origin feature/x:refs/heads/develop", "git push origin --delete main",
                                  "git push origin :main", "git push --all", "git push --mirror",
                                  "git push -o ci.skip origin main"], True)

    def test_blocks_merging_a_pr(self):
        self.check(self.feature, ["gh pr merge 3", "gh pr merge --merge 3", "gh -R o/r pr merge 3"], True)

    def test_allows_work_on_other_branches(self):
        self.check(self.feature, ["git commit -m x", "git merge origin/develop", "git push -u origin feature/x",
                                  "git push", "git push origin main-menu", "gh pr view 3", "gh pr create --base develop"], False)

    def test_allows_a_worktree_while_the_session_is_on_develop(self):
        self.check(self.repo, [f"cd {self.job} && git commit -m x", f"git -C {self.job} commit -m x",
                               f"cd {self.job} && git push -u origin factory/001-a", "git push origin factory/001-a",
                               "git merge --ff-only origin/develop", "git pull --ff-only", "git status"], False)

    def test_text_that_only_mentions_a_command_is_fine(self):
        self.check(self.feature, ['git commit -m "git push origin main"',
                                  "git commit -m \"$(cat <<'EOF'\ngit push origin main\nEOF\n)\"",
                                  "cat > a.md <<'EOF'\ngit push origin main\nEOF",
                                  "cat > a.md <<EOF\nit's `git push origin main`\nEOF\ngit status",
                                  "echo git push origin main # git push origin main"], False)

    def test_a_command_after_a_heredoc_is_still_checked(self):
        self.check(self.repo, ["cat > a.md <<'EOF'\nit's text\nEOF\ngit commit -m x"], True)

    def test_follows_a_branch_change_in_the_same_command(self):
        self.check(self.repo, ["git switch -c feature/z && git commit -m x", "git switch feature/x && git commit -m x",
                               "git checkout -b feature/z origin/develop && git add a && git commit -m x",
                               "git switch --no-track -c feature/z origin/develop && git push -u origin HEAD"], False)
        self.check(self.feature, ["git switch develop && git commit -m x",
                                  "git checkout main && git merge feature/x && git push"], True)
        self.check(self.repo, ["git checkout a.txt && git commit -m x", "git checkout -- main && git commit -m x"], True)

    def test_sees_through_timeout_and_nohup(self):
        self.check(self.feature, ["timeout 60 git push origin main", "timeout -k 5 60s git push origin main",
                                  "nohup git push origin main"], True)
        self.check(self.feature, ["timeout 60 git push origin feature/x"], False)

    def test_pushing_only_tags_is_fine_on_a_shared_branch(self):
        self.check(self.repo, ["git push origin --tags", "git push --tags"], False)
        self.check(self.repo, ["git push --tags origin develop"], True)

    def test_reads_continued_lines(self):
        self.check(self.feature, ["git push \\\n origin main"], True)
        self.check(self.repo, ["git push -u \\\n origin feature/x"], False)

    def test_other_repos_and_unreadable_commands_pass(self):
        self.check(self.other, ["git commit -m x", "git push origin main"], False)
        self.check(self.repo, ["echo 'unclosed"], False)

    def test_cli_exit_codes(self):
        for command, code in (("git commit -m x", 2), ("git status", 0)):
            event = {"tool_name": "Bash", "cwd": str(self.repo), "tool_input": {"command": command}}
            res = subprocess.run([self.script], input=json.dumps(event), capture_output=True, text=True)
            self.assertEqual(res.returncode, code)
            self.assertEqual("develop" in res.stderr, code == 2)


if __name__ == "__main__":
    unittest.main()
