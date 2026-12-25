"""A throwaway project with the factory installed, a bare origin and a fake `gh`."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import fake_gh

ROOT = Path(__file__).resolve().parents[1]


class Sandbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.origin, self.repo, self.state = root / "origin.git", root / "repo", root / "gh.json"
        self.state.write_text(json.dumps({"origin": str(self.origin), "prs": [], "issues": [], "calls": []}))
        (root / "bin").mkdir()
        gh = root / "bin" / "gh"
        gh.write_text(f"#!/bin/sh\nexec '{sys.executable}' '{ROOT / 'test' / 'fake_gh.py'}' \"$@\"\n")
        gh.chmod(0o755)
        env = {"PATH": f"{root / 'bin'}:{os.environ['PATH']}", "FAKE_GH": str(self.state),
               "CLAUDE_CONFIG_DIR": str(root / "claude"), "GIT_CONFIG_GLOBAL": os.devnull,
               **{f"GIT_{who}_{what}": "t@t" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")}}
        old = {k: os.environ.get(k) for k in env}
        os.environ.update(env)
        self.addCleanup(lambda: [os.environ.pop(k) if v is None else os.environ.update({k: v}) for k, v in old.items()])
        self.git("init", "-q", "--bare", "-b", "main", str(self.origin), cwd=root)
        self.git("init", "-q", "-b", "main", str(self.repo), cwd=root)
        shutil.copytree(ROOT / "factory", self.repo / "factory",
                        ignore=shutil.ignore_patterns("__pycache__", "jobs"))
        self.write("factory/checks.sh", "test ! -e broken\n")
        self.write(".gitignore", "/factory/jobs/\n/.worktrees/\n")
        self.write("app.txt", "one\n")
        self.git("remote", "add", "origin", str(self.origin))
        self.commit("Start the app")
        self.git("push", "-q", "origin", "main")
        self.git("switch", "-q", "-c", "develop")
        self.git("push", "-q", "-u", "origin", "develop")

    def git(self, *args, cwd=None):
        res = subprocess.run(["git", *args], cwd=cwd or self.repo, capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"git {args}: {res.stderr}")
        return res.stdout.strip()

    def write(self, name, text, cwd=None):
        path = (cwd or self.repo) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def commit(self, message, cwd=None):
        self.git("add", "-A", cwd=cwd)
        self.git("commit", "-q", "-m", message, cwd=cwd)

    def tool(self, name, *args, ok=True, stdin=""):
        res = subprocess.run([str(self.repo / "factory" / "bin" / name), *args], cwd=self.repo,
                             input=stdin, capture_output=True, text=True)
        self.assertEqual(res.returncode == 0, ok, f"{name} {args}: {res.stdout}{res.stderr}")
        return res.stdout + res.stderr

    def prs(self):
        return fake_gh.load(self.state)["prs"]

    def merge(self, number):
        fake_gh.merge_pr(self.state, number)

    def feature(self, slug, title):
        """A feature branch merged into develop through a PR."""
        self.git("fetch", "-q", "origin")
        self.git("switch", "-q", "-c", f"feature/{slug}", "origin/develop")
        self.write(f"{slug}.txt", title)
        self.commit(title)
        self.git("push", "-q", "origin", f"feature/{slug}")
        subprocess.run(["gh", "pr", "create", "--base", "develop", "--head", f"feature/{slug}",
                        "--title", title, "--body", ""], check=True, capture_output=True)
        self.merge(len(self.prs()))
        self.git("switch", "-q", "develop")

    def on(self, ref, path):
        self.git("fetch", "-q", "origin")
        return self.git("show", f"{ref}:{path}")
