"""Tests for factory/bin/issues. Run: python3 -m unittest test/test_issues.py"""

import contextlib
import io
import json
import subprocess
import unittest
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path

PATH = str(Path(__file__).resolve().parents[1] / "factory" / "bin" / "issues")
_loader = SourceFileLoader("issues", PATH)
issues = module_from_spec(spec_from_loader("issues", _loader))
_loader.exec_module(issues)

TASKS = """# M4 — Due dates

Every task: read `docs/learnings.md` first.

## M4-T1 — Add due dates

- Do: add a due_date column.

## M4-T2 — Sort by due date

- Do: sort the list.

## M5-T1 — Not this milestone
"""


class FakeRun:
    def __init__(self, listed=None, on_origin=True, text=TASKS):
        self.calls = []
        self.listed = listed or []
        self.on_origin = on_origin
        self.text = text

    def __call__(self, cmd):
        self.calls.append(cmd)
        if cmd[:2] == ["git", "show"]:
            if not self.on_origin:
                raise subprocess.CalledProcessError(128, cmd)
            return self.text
        if cmd[:3] == ["gh", "issue", "list"]:
            return json.dumps(self.listed)
        if cmd[:3] == ["gh", "issue", "create"]:
            return "https://github.com/o/r/issues/12\n"
        return ""

    def creates(self):
        return [c for c in self.calls if c[:3] == ["gh", "issue", "create"]]


def run_main(argv, fake, err=None):
    issues.run = fake
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err or io.StringIO()):
        issues.main(argv)
    return out.getvalue()


def run_failing(argv, fake):
    err = io.StringIO()
    with unittest.TestCase().assertRaises(SystemExit) as e:
        run_main(argv, fake, err)
    return e.exception.code, err.getvalue()


class ParseTasksTest(unittest.TestCase):
    def test_parse_tasks(self):
        tasks = issues.parse_tasks(TASKS, "M4")
        self.assertEqual([(t[0], t[1]) for t in tasks],
                         [("M4-T1", "Add due dates"), ("M4-T2", "Sort by due date")])
        self.assertTrue(tasks[0][2].startswith("## M4-T1"))
        self.assertIn("due_date column", tasks[0][2])
        self.assertNotIn("M4-T2", tasks[0][2])


class MainTest(unittest.TestCase):
    def test_refuses_when_not_on_origin(self):
        fake = FakeRun(on_origin=False)
        with self.assertRaises(SystemExit) as e:
            run_main(["M4"], fake)
        self.assertEqual(e.exception.code, 1)
        self.assertFalse([c for c in fake.calls if c[0] == "gh"])

    def test_skips_existing_exact_title_only(self):
        fake = FakeRun(listed=[{"number": 7, "title": "M4-T10: other"},
                               {"number": 3, "title": "M4-T1: Add due dates"}])
        out = run_main(["M4"], fake)
        self.assertIn("exists #3 M4-T1", out)
        self.assertFalse([c for c in fake.creates() if "M4-T1: Add due dates" in c])

    def test_creates_missing(self):
        fake = FakeRun()
        out = run_main(["M4"], fake)
        self.assertIn("created #12 M4-T1", out)
        create = fake.creates()[0]
        self.assertIn("M4-T1: Add due dates", create)
        self.assertEqual(create[create.index("--label") + 1], "factory")
        body = create[create.index("--body") + 1]
        self.assertIn("`docs/tasks/M4.md` → M4-T1", body)
        self.assertIn("due_date column", body)

    def test_lists_issues_once_without_search_index(self):
        # GitHub's search index lags, so a just-created issue could be missed and duplicated.
        fake = FakeRun()
        run_main(["M4"], fake)
        lists = [c for c in fake.calls if c[:3] == ["gh", "issue", "list"]]
        self.assertEqual(len(lists), 1)
        self.assertNotIn("--search", lists[0])
        self.assertIn("--limit", lists[0])

    def test_malformed_heading_stops_before_creating(self):
        text = TASKS + "\n## M4-T3 - Hyphen instead of em dash\n"
        fake = FakeRun(text=text)
        code, err = run_failing(["M4"], fake)
        self.assertEqual(code, 1)
        self.assertIn("## M4-T3 - Hyphen", err)
        self.assertEqual(fake.creates(), [])

    def test_bad_milestone(self):
        for argv in (["4"], ["m4"], []):
            with self.assertRaises(SystemExit) as e:
                run_main(argv, FakeRun())
            self.assertEqual(e.exception.code, 1)


if __name__ == "__main__":
    unittest.main()
