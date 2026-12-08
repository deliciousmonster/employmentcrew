#!/usr/bin/env python3
"""Print a task's subagent brief from config/: crewkit's primary edicts, the agent's role, goal and backstory, then the task.

Usage: python3 src/employmentcrew/brief.py <task> [name=value ...]

workspace=<ws> (the workspace root) also fills {owner}, {target_title} and {base_resume} from
its fact bank, and {crew} with this clone's path, unless the arguments give them.

/employ hands this to the Scout and Tailor subagents, so Claude Code and CrewAI run from one text.
A {name} the arguments do not fill stays as written for the Lead to fill in the brief.
"""
import re
import sys
from pathlib import Path

import yaml
from crewkit.crew.agents import edicts

CONFIG = Path(__file__).resolve().parent / "config"


def owner_values(ws: str) -> dict:
    """{owner}, {target_title} and {base_resume} from the workspace's fact bank."""
    facts = Path(ws) / "facts" / "facts.yaml"
    if not facts.exists():
        return {}
    bank = yaml.safe_load(facts.read_text()) or {}
    name = (bank.get("person") or {}).get("name")
    title = (bank.get("target") or {}).get("title")
    out = {"crew": str(CONFIG.parents[2])}
    if name:
        out["owner"] = name
    if title:
        out["target_title"] = title
        out["base_resume"] = str(Path(ws) / "resumes" / "base" / (re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") + ".md"))
    return out


def brief(task: str, values: dict) -> str:
    if values.get("workspace"):
        values = {**owner_values(values["workspace"]), **values}
    tasks = yaml.safe_load((CONFIG / "tasks.yaml").read_text())
    agents = yaml.safe_load((CONFIG / "agents.yaml").read_text())
    if task not in tasks:
        raise SystemExit(f"no task {task}; tasks: {', '.join(tasks)}")
    spec = tasks[task]
    agent = agents[spec.get("agent", "lead")]
    fill = lambda text: re.sub(r"\{(\w+)\}", lambda m: values.get(m.group(1), m.group(0)), text.strip())
    return edicts() + "\n" + "\n\n".join([  # crewkit's primary edicts before the role and the task
        f"# {agent['role'].strip()} brief: {task}",
        fill(agent["backstory"]),
        f"Goal: {fill(agent['goal'])}",
        fill(spec["description"]),
        f"Return: {fill(spec['expected_output'])}",
    ]) + "\n"


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    print(brief(sys.argv[1], dict(arg.split("=", 1) for arg in sys.argv[2:])), end="")
