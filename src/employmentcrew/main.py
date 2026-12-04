# The crew's entry points, as CrewAI lays them out (pyproject's [project.scripts]):
#   uv run --extra run run_crew [--dry-run] <workspace> <posting_url> <folder> <resumes_dir> <task> [<task> ...]
#   uv run --extra run dry_run <workspace> - - - score_postings tailor_resume
#   uv run --project <clone> employmentcrew install|uninstall|doctor|update|lint
#   uv run --project <clone> employmentcrew render [--check]   the role subagents and roles.json
#   employmentcrew <tool> ...   each tool in COMMANDS, from the launcher `install` puts on PATH
# install, uninstall, doctor and update go to crewkit's installer and import nothing from CrewAI; the rest is
# the headless CrewAI run, which needs the `run` extra. CREW_LLM_BACKEND picks who pays for it: api
# (an API key), plan (each call through `claude -p` on the Claude plan Claude Code is signed in to) or
# auto, the default (the key when one is set or filed, else the plan). Tasks marked
# runtime: claude_code are skipped; /employ runs them. crewkit's own CLI takes only crew.yaml's
# inputs, so this adds {owner}, {target_title} and {base_resume} from the workspace's fact bank.
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INSTALLER = {"install", "uninstall", "doctor", "update", "lint"}
COMMANDS = {name: f"employmentcrew.tools.{name}" for name in
            ("scouts", "record", "tracker", "inbox", "upload", "workspace", "pangram", "ats_check", "build_resume", "usage", "flow", "outreach")}
COMMANDS["brief"] = "employmentcrew.brief"
COMMANDS["sdlc"] = "employmentcrew.tools.sdlc"  # crewkit's `sdlc`; init also refreshes AGENTS.md's map
COMMANDS["wake"] = "crewkit.wake"  # the Lead's wake cron runs `employmentcrew wake check --session <id>`


def kickoff(args: list, dry: bool = False) -> None:
    try:
        from crewkit.builder import describe
        from crewkit.llm import backend

        from employmentcrew.brief import owner_values
        from employmentcrew.crew import EmploymentCrew
    except ModuleNotFoundError as e:
        if e.name and e.name.split(".")[0] in ("crewai", "crewai_tools"):
            raise SystemExit(f"the CrewAI run needs the run extra: uv run --extra run --project {ROOT} run_crew ...")
        raise
    ec = EmploymentCrew()
    if args[:1] == ["--dry-run"]:
        dry, args = True, args[1:]
    dry = dry or os.environ.get("CREW_DRY_RUN") == "1"
    names = ec.config.inputs
    if len(args) <= len(names):
        raise SystemExit(f"usage: [--dry-run] {' '.join(f'<{n}>' for n in names)} <task> [<task> ...]")
    inputs = dict(zip(names, args[: len(names)]))
    inputs = {**owner_values(inputs["workspace"]), **inputs}
    crew = ec.crew(args[len(names):], inputs)
    if dry:
        print(f"config {ec.config.config_dir.name}/, backend {backend(ec.config.key_file)}")
        print(describe(crew))
    else:
        print(crew.kickoff(inputs=inputs))


def main() -> None:
    word = sys.argv[1] if sys.argv[1:] else ""
    if word == "render":
        from employmentcrew import render

        sys.exit(render.main(sys.argv[2:]))
    if word in INSTALLER:
        from crewkit import install

        sys.exit(install.main(sys.argv[1:], root=ROOT))
    if word and not word.startswith(("/", "~", ".", "-")):  # a tool, or a word that is none: the list
        from crewkit.commands import dispatch

        sys.exit(dispatch(COMMANDS, sys.argv[1:], prog="employmentcrew"))
    run()


def run() -> None:
    kickoff(sys.argv[1:])


def dry_run() -> None:
    kickoff(sys.argv[1:], dry=True)


if __name__ == "__main__":
    run()
