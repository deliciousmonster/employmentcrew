# The crew, as CrewAI's scaffold names it: EmploymentCrew().crew(tasks, inputs).kickoff(inputs=inputs).
# crewkit builds it from config/ (agents.yaml, tasks.yaml, crew.yaml, models.yaml, tools.yaml), with
# each role's knowledge/ inlined and the resume tools and ATS gate registered here.
from pathlib import Path

from crewkit.inference.builder import build_crew
from crewkit.crew.config import CrewConfig

from employmentcrew.tools.custom_tool import TOOLS, ats_gate

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = Path(__file__).resolve().parent
KEY_FILE = Path.home() / ".config/employmentcrew/ANTHROPIC_API_KEY"

GATES = {"ats_check": ats_gate}


def config() -> CrewConfig:
    return CrewConfig(PACKAGE / "config", ROOT / "knowledge", key_file=KEY_FILE)


class EmploymentCrew:
    def __init__(self):
        self.config = config()

    def crew(self, tasks: list, inputs: dict):
        return build_crew(self.config, tasks, inputs, TOOLS, GATES)
