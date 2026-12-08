"""The lint that links tools to narrative fails both ways: on a flow that teaches a command no tool provides
(pangram, taken out), and on a command no flow teaches."""
import shutil
import tempfile
import unittest
from pathlib import Path

from crewkit.crew import generate, tool
from crewkit.interview.onboard import set_text

ROOT = Path(__file__).resolve().parents[1]
IGNORE = shutil.ignore_patterns(".venv", ".git", "__pycache__", "uv.lock")


class ReAddPangram(unittest.TestCase):
    def setUp(self):
        self.crew = Path(self.enterContext(tempfile.TemporaryDirectory())) / "employmentcrew"
        shutil.copytree(ROOT, self.crew, ignore=IGNORE)
        spec_text = (self.crew / "crew.spec.yaml").read_text()
        # take pangram out: its module, its test and its declaration, then regenerate the crew without it
        (self.crew / "src/employmentcrew/tools/pangram.py").unlink()
        (self.crew / "tests/test_pangram.py").unlink()
        lines = [x for x in spec_text.split("\n") if not x.startswith("    pangram: employmentcrew.tools.pangram")]
        (self.crew / "crew.spec.yaml").write_text("\n".join(lines))
        self.assertEqual(generate.generate(self.crew)[0], 0)

    def test_without_pangram_the_lint_names_the_flows_that_still_teach_it(self):
        problems = tool.check(self.crew)
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(problems[0].startswith("`employmentcrew pangram` is taught in "), problems)
        self.assertIn("skills/employ/flows/pangram.md", problems[0])
        self.assertTrue(problems[0].endswith("but is no command"))

    def test_a_command_no_flow_teaches_fails_the_lint(self):
        text = set_text((self.crew / "crew.spec.yaml").read_text(), "cli.commands.pangram", "employmentcrew.tools.pangram")
        text = set_text(text, "cli.commands.orphan", "employmentcrew.tools.tracker")
        (self.crew / "crew.spec.yaml").write_text(text)
        self.assertEqual(tool.check(self.crew), ["`employmentcrew orphan` is a command no file in skills/ teaches; "
                                                 "add it to the flow that runs it"])


if __name__ == "__main__":
    unittest.main()
