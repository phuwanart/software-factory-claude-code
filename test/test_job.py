"""Tests for factory/bin/job. Run: python3 -m unittest test/test_job.py"""

import contextlib
import io
import json
import os
import re
import tempfile
import unittest
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from unittest import mock

PATH = str(Path(__file__).resolve().parents[1] / "factory" / "bin" / "job")
_loader = SourceFileLoader("job", PATH)
job = module_from_spec(spec_from_loader("job", _loader))
_loader.exec_module(job)


def reply(message_id, model):
    return {"type": "assistant", "message": {"id": message_id, "model": model, "usage": {"output_tokens": 1_000_000}}}


class CostTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.config = Path(tmp.name)
        env = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": tmp.name})
        env.start()
        self.addCleanup(env.stop)
        self.prompt = {"message": {"content": f"Job: 001-a. Job folder: {job.job_dir('001-a')}/. Go."}}

    def transcript(self, *lines, started_in=job.REPO):
        project = re.sub(r"[^A-Za-z0-9]", "-", str(started_in))
        agents = self.config / "projects" / project / "session" / "subagents"
        agents.mkdir(parents=True)
        (agents / "agent-1.jsonl").write_text("\n".join(map(json.dumps, lines)) + "\n")

    def test_unknown_model_is_skipped_with_a_warning(self):
        self.transcript(self.prompt, reply("a", "claude-haiku-5-5"),
                        reply("b", "claude-future-9"), reply("c", "claude-future-9"))
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            cost = job.cost_usd({"id": "001-a"})
        self.assertEqual(cost, 0.5)
        self.assertEqual(err.getvalue().count("claude-future-9"), 1)

    def test_counts_a_session_started_in_a_subfolder(self):
        self.transcript(self.prompt, reply("a", "claude-haiku-5-5"), started_in=job.REPO / "factory")
        self.assertEqual(job.cost_usd({"id": "001-a"}), 0.5)

    def test_finds_the_prompt_after_queued_commands(self):
        queued = {"type": "attachment", "attachment": {"type": "queued_command"}}
        self.transcript(queued, queued, self.prompt, reply("a", "claude-haiku-5-5"))
        self.assertEqual(job.cost_usd({"id": "001-a"}), 0.5)

    def test_keeps_the_saved_cost_when_transcripts_are_gone(self):
        saved = {"id": "001-a", "round": 0, "cost_usd": 1.25}
        self.assertEqual(job.sync(saved)["cost_usd"], 1.25)

    def test_summary_totals_cost_and_time(self):
        jobs = [{"id": f"00{n}-a", "issue": n, "stage": "merged", "round": 1, "pr": n, "agents": None, "cost_usd": 1.0,
                 "started": "2026-12-01T10:00:00Z", "ended": f"2026-12-01T10:{n}5:00Z"} for n in (3, 4)]
        out = io.StringIO()
        with mock.patch.object(job, "all_jobs", return_value=jobs), contextlib.redirect_stdout(out):
            job.cmd_summary([])
        self.assertIn("total $2.00, 1h20m ", out.getvalue())

    def test_cost_doc_keeps_listed_jobs_and_adds_the_rest(self):
        done = {"stage": "merged", "round": 2, "pr": 7, "agents": None, "cost_usd": 3.0,
                "started": "2026-12-01T10:00:00Z", "ended": "2026-12-01T11:05:00Z"}
        jobs = [{**done, "id": "002-m1-t1-greet", "title": "M1-T1: Greet | by name"},
                {**done, "id": "003-fix-it", "title": "Fix it", "stage": "rejected", "pr": None},
                {**done, "id": "004-m1-t2-running", "title": "M1-T2: Running", "stage": "build"}]
        intro = f"# AI cost\n\nMy own words.\n\n{job.COST_MARK}\n"
        first = job.cost_doc(intro, jobs)
        self.assertTrue(first.startswith(intro))
        self.assertIn("**$6.00, 2h10m, 2 jobs**", first)
        self.assertRegex(first, r"\| 002 \| M1 \| M1-T1: Greet \\\| by name \| #7 \| 2 \| 2026-12-01 \d\d:\d\d "
                                r"\| 2026-12-01 \d\d:\d\d \| 1h05m \| \$3.00 \|\n")
        self.assertIn("| 003 | - | Fix it | rejected |", first)
        self.assertNotIn("Running", first)
        self.assertEqual(first, job.cost_doc(first, []))  # the job folders are gone: the rows stay


if __name__ == "__main__":
    unittest.main()
