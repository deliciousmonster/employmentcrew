# The headless CrewAI run: `employmentcrew [--dry-run] <workspace> <posting_url> <folder> <resumes_dir> <task> ...`,
# also `run_crew` and `dry_run`. It needs the `run` extra. CREW_LLM_BACKEND picks who pays for it: api (an API key),
# plan (each call through `claude -p` on the Claude plan Claude Code is signed in to) or auto, the default (the key
# when one is set or filed, else the plan). Tasks marked runtime: claude_code are skipped; /employ runs them.
# crewkit's own CLI takes only crew.yaml's inputs, so this adds {owner}, {target_title} and {base_resume} from the
# workspace's fact bank.
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def kickoff(args: list, dry: bool = False) -> None:
    try:
        from crewkit.inference.builder import describe
        from crewkit.inference.llm import backend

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
