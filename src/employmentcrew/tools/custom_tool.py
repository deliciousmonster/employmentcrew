# The crew's CrewAI tools: BaseTool wrappers for building a resume PDF and checking it, and the ATS
# gate that crewkit attaches to tailor_resume as its guardrail. build_resume.py and ats_check.py stay
# plain scripts with their own CLI, which /employ runs directly. Only this module imports CrewAI.
import subprocess
import sys
import tempfile
from pathlib import Path

from crewai.tools import BaseTool

from employmentcrew.tools import ats_check

BUILD = Path(__file__).resolve().parent / "build_resume.py"


def build(resume: str, out: str) -> tuple[bool, str]:
    run = subprocess.run([sys.executable, str(BUILD), resume, "-o", out], capture_output=True, text=True)
    return run.returncode == 0, (run.stdout + run.stderr).strip()


class BuildResumeTool(BaseTool):
    name: str = "build_resume"
    description: str = "Build an ATS-safe PDF from a resume.md. Arguments: resume (path to resume.md), out (path of the PDF)."

    def _run(self, resume: str, out: str) -> str:
        return build(resume, out)[1]


class AtsCheckTool(BaseTool):
    name: str = "ats_check"
    description: str = "Check a resume PDF against its resume.md and the fact bank. Arguments: pdf, source (resume.md), keywords (keywords.txt, optional)."

    def _run(self, pdf: str, source: str, keywords: str = "") -> str:
        return "\n".join(ats_check.report(ats_check.check(pdf, source, keywords=keywords or None)))


TOOLS = {"BuildResumeTool": BuildResumeTool, "AtsCheckTool": AtsCheckTool}


def ats_gate(inputs: dict):
    """The guardrail for tailor_resume: build {folder}/resume.md and pass only if every gate passes."""
    folder = Path(inputs["folder"])

    def guardrail(output):
        resume, keywords = folder / "resume.md", folder / "keywords.txt"
        if not resume.exists():
            return False, f"{resume} was not written"
        with tempfile.TemporaryDirectory() as tmp:
            pdf = str(Path(tmp) / "resume.pdf")
            ok, detail = build(str(resume), pdf)
            if not ok:
                return False, f"build_resume failed: {detail}"
            results = ats_check.check(pdf, str(resume), keywords=str(keywords) if keywords.exists() else None)
        failing = [line for line in ats_check.report(results) if line.startswith("FAIL")]
        return (True, output) if not failing else (False, "Fix these ATS check failures:\n" + "\n".join(failing))

    return guardrail
