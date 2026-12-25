"""Tests for factory/bin/gate. Run: python3 -m unittest test/test_gate.py"""

import io
import json
import subprocess
import sys
import tempfile
import time
import unittest
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from unittest import mock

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

    def test_hook_finds_the_prompt_after_queued_commands(self):
        root = gate.FACTORY
        gate.CHECKS.write_text("echo broken; exit 3\n")
        (root / "jobs" / "001-job" / "job.json").write_text(json.dumps({"worktree": str(self.worktree)}))
        transcript = root / "agent-1.jsonl"
        transcript.write_text("\n".join(json.dumps(line) for line in [
            {"type": "attachment", "attachment": {"type": "queued_command"}},
            {"type": "user", "message": {"content": "Job folder: /x/\nJob: 001-job. Round: 1."}}]))
        event = io.StringIO(json.dumps({"agent_transcript_path": str(transcript)}))
        with mock.patch("sys.stdin", event), mock.patch("sys.stderr", io.StringIO()) as err:
            with self.assertRaises(SystemExit) as stop:
                gate.hook()
        self.assertEqual(stop.exception.code, 2)
        self.assertIn("broken", err.getvalue())


class ProgressTest(unittest.TestCase):
    """A planned task's branch must tick the task."""

    def missing(self, title, progress):
        with tempfile.TemporaryDirectory() as tmp:
            if progress is not None:
                (Path(tmp) / "docs").mkdir()
                (Path(tmp) / "docs" / "progress.md").write_text(progress)
            return gate.progress_missing({"title": title}, tmp)

    def test_unticked_task_is_missing(self):
        self.assertEqual(self.missing("M1-T1: Add x", "- [ ] M1-T1 Add x\n"), "M1-T1")

    def test_ticked_task_is_fine(self):
        self.assertIsNone(self.missing("M1-T1: Add x", "- [ ] M1-T2 y\n\n- [x] M1-T1 Add x\n"))

    def test_longer_task_id_does_not_count(self):
        self.assertEqual(self.missing("M1-T1: Add x", "- [x] M1-T10 Add x\n"), "M1-T1")

    def test_no_progress_file(self):
        self.assertEqual(self.missing("M1-T1: Add x", None), "M1-T1")

    def test_unplanned_issue_needs_no_tick(self):
        self.assertIsNone(self.missing("Fix typo", None))


if __name__ == "__main__":
    unittest.main()
