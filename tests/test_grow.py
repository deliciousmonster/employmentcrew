"""The factory's Project 2 acceptance, on this crew: a tool re-added through `crewkit tool add` comes back with the
same declaration and is taught in the same flow, and the lint that links tools to narrative fails both ways: on a
flow that teaches a command no tool provides, and on a command no flow teaches. docs/factory.md named mail, added by
hand; mail is crewkit's now, so pangram, also added by hand with a flow of its own, stands in for it."""
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml
from crewkit import generate, tool
from crewkit.onboard import set_text

ROOT = Path(__file__).resolve().parents[1]
IGNORE = shutil.ignore_patterns(".venv", ".git", "__pycache__", "uv.lock")


class ReAddPangram(unittest.TestCase):
    def setUp(self):
        self.crew = Path(self.enterContext(tempfile.TemporaryDirectory())) / "employmentcrew"
        shutil.copytree(ROOT, self.crew, ignore=IGNORE)
        self.spec_text = (self.crew / "crew.spec.yaml").read_text()
        self.before = generate.commands_of(yaml.safe_load(self.spec_text), "employmentcrew")
        # take pangram out: its module, its test and its declaration, then regenerate the crew without it
        (self.crew / "src/employmentcrew/tools/pangram.py").unlink()
        (self.crew / "tests/test_pangram.py").unlink()
        lines = [x for x in self.spec_text.split("\n") if not x.startswith("    pangram: employmentcrew.tools.pangram")]
        (self.crew / "crew.spec.yaml").write_text("\n".join(lines))
        self.assertEqual(generate.generate(self.crew)[0], 0)

    def test_without_pangram_the_lint_names_the_flows_that_still_teach_it(self):
        problems = tool.check(self.crew)
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(problems[0].startswith("`employmentcrew pangram` is taught in "), problems)
        self.assertIn("skills/employ/flows/pangram.md", problems[0])
        self.assertTrue(problems[0].endswith("but is no command"))

    def test_tool_add_brings_back_the_same_declaration_taught_in_the_same_flow(self):
        answers = {"name": "pangram", "purpose": "Check a document against Pangram's AI-text detector",
                   "flow": "skills/employ/flows/pangram.md", "writes": "none",
                   "usage": "`employmentcrew pangram <file>` records the run beside the document."}
        done = tool.add(self.crew, answers)
        self.assertIn("src/employmentcrew/tools/pangram.py", done)
        after = generate.commands_of(yaml.safe_load((self.crew / "crew.spec.yaml").read_text()), "employmentcrew")
        self.assertEqual(after["pangram"], self.before["pangram"])  # the same module, the same command word
        self.assertEqual(after, self.before)  # and nothing else in the table moved
        self.assertEqual(generate.generate(self.crew, check=True)[0], 0)  # main.py and the config agree with the spec
        self.assertIn("skills/employ/flows/pangram.md", tool.taught(self.crew, "employmentcrew")["pangram"])
        self.assertIn("\n## `employmentcrew pangram`\n", (self.crew / "skills/employ/flows/pangram.md").read_text())
        self.assertEqual(tool.check(self.crew), [])

    def test_a_command_no_flow_teaches_fails_the_lint(self):
        text = set_text((self.crew / "crew.spec.yaml").read_text(), "cli.commands.pangram", "employmentcrew.tools.pangram")
        text = set_text(text, "cli.commands.orphan", "employmentcrew.tools.tracker")
        (self.crew / "crew.spec.yaml").write_text(text)
        self.assertEqual(tool.check(self.crew), ["`employmentcrew orphan` is a command no file in skills/ teaches; "
                                                 "add it to the flow that runs it"])


if __name__ == "__main__":
    unittest.main()
