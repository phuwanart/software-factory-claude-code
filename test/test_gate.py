"""Tests for factory/bin/gate. Run: python3 -m unittest test/test_gate.py"""

import subprocess
import sys
import tempfile
import time
import unittest
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path

PATH = str(Path(__file__).resolve().parents[1] / "factory" / "bin" / "gate")
_loader = SourceFileLoader("gate", PATH)
gate = module_from_spec(spec_from_loader("gate", _loader))
_loader.exec_module(gate)

HOLD = "import fcntl,sys,time;f=open(sys.argv[1],'w');fcntl.flock(f,fcntl.LOCK_EX);print('held',flush=True);time.sleep(2)"


class RunChecksLock(unittest.TestCase):
    """The builder's stop hook and the gate must not run the checks in one worktree at once."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.worktree = root / ".worktrees" / "001-job"
        self.worktree.mkdir(parents=True)
        (root / "jobs" / "001-job").mkdir(parents=True)
        checks = root / "checks.sh"
        checks.write_text("echo ran\n")
        self.saved = gate.FACTORY, gate.CHECKS
        gate.FACTORY, gate.CHECKS = root, checks
        self.addCleanup(lambda: setattr(gate, "FACTORY", self.saved[0]) or setattr(gate, "CHECKS", self.saved[1]))
        self.lock = root / "jobs" / "001-job" / "checks.lock"

    def hold(self):
        holder = subprocess.Popen([sys.executable, "-c", HOLD, str(self.lock)], stdout=subprocess.PIPE)
        self.addCleanup(holder.wait)
        self.addCleanup(holder.stdout.close)
        holder.stdout.readline()

    def test_runs_when_free(self):
        code, log, _ = gate.run_checks(self.worktree)
        self.assertEqual((code, log), (0, "ran\n"))

    def test_gate_waits_for_a_run_in_progress(self):
        self.hold()
        start = time.monotonic()
        code, _, seconds = gate.run_checks(self.worktree)
        self.assertEqual(code, 0)
        self.assertGreater(time.monotonic() - start, 1.5)
        self.assertLess(seconds, 1, "the wait is not counted as check time")

    def test_hook_skips_when_a_run_is_in_progress(self):
        self.hold()
        self.assertIsNone(gate.run_checks(self.worktree, wait=False))


if __name__ == "__main__":
    unittest.main()
