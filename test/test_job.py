"""Tests for factory/bin/job. Run: python3 -m unittest test/test_job.py"""

import contextlib
import io
import json
import tempfile
import unittest
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path

PATH = str(Path(__file__).resolve().parents[1] / "factory" / "bin" / "job")
_loader = SourceFileLoader("job", PATH)
job = module_from_spec(spec_from_loader("job", _loader))
_loader.exec_module(job)


def reply(message_id, model):
    return {"type": "assistant", "message": {"id": message_id, "model": model, "usage": {"output_tokens": 1_000_000}}}


class CostTest(unittest.TestCase):
    def test_unknown_model_is_skipped_with_a_warning(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        agents = Path(tmp.name) / "session" / "subagents"
        agents.mkdir(parents=True)
        prompt = {"message": {"content": f"Job: 001-a. Job folder: {job.job_dir('001-a')}/. Go."}}
        lines = [prompt, reply("a", "claude-haiku-5-5"), reply("b", "claude-future-9"), reply("c", "claude-future-9")]
        (agents / "agent-1.jsonl").write_text("\n".join(map(json.dumps, lines)) + "\n")
        self.addCleanup(setattr, job, "transcripts_dir", job.transcripts_dir)
        job.transcripts_dir = lambda: Path(tmp.name)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            cost = job.cost_usd({"id": "001-a"})
        self.assertEqual(cost, 0.5)
        self.assertEqual(err.getvalue().count("claude-future-9"), 1)


if __name__ == "__main__":
    unittest.main()
