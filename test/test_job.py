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


if __name__ == "__main__":
    unittest.main()
