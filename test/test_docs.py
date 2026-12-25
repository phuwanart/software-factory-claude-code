"""The prompts and docs name real files and commands. Run: python3 -m unittest test/test_docs.py"""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".claude" / "skills" / "factory"
AGENTS = sorted((ROOT / ".claude" / "agents").glob("*.md"))
PROMPTS = [*AGENTS, *sorted(SKILL.glob("*.md")), *sorted((ROOT / "templates").rglob("*.md"))]


class PromptsTest(unittest.TestCase):
    def test_scripts_named_in_prompts_exist(self):
        for path in PROMPTS:
            for name in set(re.findall(r"factory/bin/([a-z]+)", path.read_text())):
                with self.subTest(path=path.name, script=name):
                    self.assertTrue((ROOT / "factory" / "bin" / name).exists())

    def test_docs_named_in_prompts_have_a_template(self):
        made_later = {"docs/archive", "docs/sessions", "docs/tasks", "docs/design", "docs/intent", "docs/adr"}
        for path in PROMPTS:
            for name in set(re.findall(r"docs/[a-z-]+(?:\.md)?", path.read_text())) - made_later:
                with self.subTest(path=path.name, doc=name):
                    self.assertTrue((ROOT / "templates" / name).exists())

    def test_skill_links_its_files(self):
        text = (SKILL / "SKILL.md").read_text()
        for name in ("milestones.md", "release.md"):
            self.assertIn(name, text)
            self.assertTrue((SKILL / name).exists())

    def test_every_command_is_in_the_skill(self):
        text = (SKILL / "SKILL.md").read_text()
        for command in ("run", "issues", "plan", "close", "release", "hotfix"):
            self.assertIn(f"/factory {command} ", text)

    def test_agent_frontmatter_has_only_known_keys(self):
        for path in AGENTS:
            keys = set(re.findall(r"^(\w+):", path.read_text().split("---")[1], re.M))
            with self.subTest(agent=path.name):
                self.assertLessEqual(keys, {"name", "description", "tools", "model", "hooks"})

    def test_planning_docs_are_protected(self):
        protected = json.loads((ROOT / "factory" / "config.json").read_text())["protected_paths"]
        for doc in ("docs/requirement.md", "docs/intent/*", "docs/design/*", "docs/adr/*", "docs/tasks/*"):
            self.assertIn(doc, protected)


if __name__ == "__main__":
    unittest.main()
