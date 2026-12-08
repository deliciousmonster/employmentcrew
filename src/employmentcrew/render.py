# `employmentcrew render [--check]`: for each role crew.yaml gives a claude_code entry, its brief in
# skills/employ/roles/<role>.md and a thin subagent, .claude/agents/employ-<role>.md (name, description, model and
# a pointer to the brief), each opening with crewkit's primary edicts, plus .claude/roles.json, the tools and rules
# tools/guard.py enforces. Claude Code reads an agent file once per session; the brief and roles.json are read on
# every call, so a change to either needs no restart. `employmentcrew install` copies the agents to ~/.claude/agents/
# with {crew_path} filled in.
import json
import re
import sys
from pathlib import Path

import yaml
from crewkit.crew import agents as kit
from crewkit.crew import lint
from crewkit.inference import models
from crewkit.crew import render as ck

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "src" / "employmentcrew" / "config"
AGENTS = ".claude/agents"
BRIEFS = "skills/employ/roles"
PREFIX = "employ-"
FLOWS = "skills/employ/flows/{flow}.md"
COMMAND = "employmentcrew render"
NOTICE = ck.notice(COMMAND, "src/employmentcrew/config/")
RULES = """## Working as a subagent

- `<crew>` is the crew's clone: the path you read this brief from, less `/skills/employ/roles/<file>`. `<ws>` is
  the workspace the Lead names; its `AGENTS.md` maps it. Read your flow with
  `employmentcrew flow <name>` (its head and a list of sections) before its first step, then only
  the sections a step needs (`employmentcrew flow scout chrome`) and the files its **Reads:** line
  names. Never Read a whole flow file: scout.md alone is about 40,000 characters.
- Run each crew tool as `employmentcrew <tool> ...`, written out in full every call; never keep a
  command in a variable or a function (zsh does not split `$S run`, and each Bash call is a fresh shell).
- You cannot ask the owner anything. Stop before each outward act your flow names (an upload, a Submit,
  a Save, a published field, a Pangram run) and return exactly what it would do. The Lead asks the owner
  and continues you with the answer; act only on an approval relayed for that act alone.
- A Save or Submit that commits to another site (a LinkedIn field, an application form), and any
  consent or acknowledgement on the owner's behalf (a privacy statement, terms), is clicked by
  the Lead, never by you: Claude Code's permission check judges each click from the agent making it, and
  denies a commit an agent makes on an approval only relayed to it (2026-10-29). Stage the form, leave
  its tab open, and return the tab id and the button's ref; the Lead clicks, then continues you to read
  it back.
- Never type a password, create an account or pass a CAPTCHA. A sign-in page is the owner's: stop and say so.
- Chrome is shared: work in a tab of your own, and close it when you finish.
- Return ten lines or fewer: what you did, the verdict, the paths you wrote, and what waits on the owner.
  Pages and raw output go under `<ws>/evidence/<date>/`, named rather than pasted.
- Before any choice the owner may already have made, read `<ws>/knowledge/roles/<role>.md` (`<role>` is
  this brief's file name) and grep `<ws>/state/decisions.md`. A ruling found there binds you; one not
  found comes back as a question for the Lead, never a guess.
- `<ws>/journal/`, `<ws>/state/state.md`, `<ws>/state/decisions.md` and `<ws>/knowledge/` are the Lead's;
  write only what your flow names.
- Use only the tools your flow's **Tools:** line names; a **Tools (lead):** line is the Lead's steps, which
  you return to the Lead rather than attempt.
""" + kit.SUBAGENT_TARGET + "\n" + kit.BACKGROUND + "\n" + kit.WORKTREES


def load() -> dict:
    return {n: yaml.safe_load((CONFIG / f"{n}.yaml").read_text()) for n in ("agents", "crew", "tools", "models", "layout")}


def fill(text) -> str:
    text = str(text or "").replace("{owner}", "the owner").replace("{workspace}", "<ws>")
    return re.sub(r"\s+", " ", text).strip()


def roles(c) -> dict:
    """Agent name to role, for each role with a claude_code entry."""
    return {PREFIX + kit.kebab(r): r for r, spec in c["crew"]["roles"].items() if spec.get("claude_code")}


def brief_file(c, role) -> str:
    """What the role does and may do, read by the subagent at the start of every invocation."""
    agent, spec = c["agents"][role], c["crew"]["roles"][role]
    flows = "\n".join(f"- `{{crew_path}}/skills/employ/flows/{f}.md`" for f in spec["claude_code"]["flows"])
    par = spec["claude_code"].get("parallel")
    parallel = (["", "## Working in parallel", "",
                 f"You may split your work across up to {par['max']} copies of yourself, counting you: {fill(par['split'])}",
                 "", "Split only when the work divides into pieces of about the same size, so the copies spend about "
                 "the tokens you would alone and only finish sooner; with fewer than two pieces' worth, do it yourself. "
                 f"Spawn each copy with the Agent tool, `subagent_type: {PREFIX + kit.kebab(role)}` and no `model`, "
                 "all in one message so they run at once. Tell each it is a helper: it does only its slice, spawns "
                 "nothing, stops before any outward act, and returns its results to you. A copy never uses Chrome. "
                 "You merge what they return and report as one; no other subagent type is allowed."]
                if par else ["", "## Working alone", "", "You run as one copy and spawn no subagents; the guard denies "
                             "it. If the work is large enough to split, say so in your report and the Lead decides."])
    voice = ["", "Before drafting any prose, read `{crew_path}/knowledge/voice.md` and `<ws>/voice/voice.md`; the "
             "owner's wins where it is more specific."] if "voice" in spec.get("knowledge", []) else []
    choice = models.for_role(c["models"], c["agents"], role)
    bridge = ["", models.bridge(choice)] if choice.provider != "anthropic" else []
    return "\n".join([*ck.opening(NOTICE, agent, fill), "", "## Your flows", "", flows, *voice, *parallel, *bridge, "",
                      *ck.capabilities_section(c["tools"], role, fill), "", RULES, ""]).replace("{crew_path}", "<crew>")


def agent_file(c, role) -> str:
    """The thin subagent: what Claude Code caches per session, and a pointer to the brief it never caches."""
    agent, spec = c["agents"][role], c["crew"]["roles"][role]
    choice = models.for_role(c["models"], c["agents"], role)
    claude = choice.model if choice.provider == "anthropic" else kit.model(c["models"], agent["tier"])
    return ck.pointer(PREFIX + kit.kebab(role), fill(spec["claude_code"]["description"]), claude,
                      f"{{crew_path}}/{BRIEFS}/{kit.kebab(role)}.md", NOTICE)


def roles_file(c) -> str:
    parallel = {r: (s.get("claude_code") or {}).get("parallel", {}).get("max", 0) for r, s in c["crew"]["roles"].items()}
    policy = json.loads(ck.role_policy(c["tools"], roles(c), c["layout"], command=COMMAND,
                                       source="src/employmentcrew/config/tools.yaml", parallel=parallel))
    # a role that archives through alert-mail alone may archive only the alerts `scouts filter` read (tools/guard.py)
    for name, role in roles(c).items():
        held = {n for n, _ in kit.capabilities(c["tools"], role)}
        if "alert-mail" in held and "gmail-draft" not in held:
            policy["agents"][name]["archive"] = "alerts"
    return json.dumps(policy, indent=1, ensure_ascii=False) + "\n"


LEAD_RULES = ROOT / "skills/employ/rules.md"
LEAD_OPEN = "<!-- crewkit.crew.agents LEAD_DELEGATION and LEAD_WAKE; rewritten by `employmentcrew render` -->"
LEAD_CLOSE = "<!-- /crewkit.crew.agents -->"


def rules_file() -> str:
    """skills/employ/rules.md with crewkit's rules for the Lead written between its markers, so they're never copied
    by hand and move with the crewkit pin."""
    text = LEAD_RULES.read_text()
    head, _, rest = text.partition(LEAD_OPEN + "\n")
    _, _, tail = rest.partition(LEAD_CLOSE)
    if not rest or not tail:
        raise SystemExit(f"{LEAD_RULES}: no {LEAD_OPEN} ... {LEAD_CLOSE} block")
    return f"{head}{LEAD_OPEN}\n{kit.LEAD_DELEGATION}\n{kit.LEAD_WAKE}{LEAD_CLOSE}{tail}"


def render(c=None) -> dict:
    c = c or load()
    files = {f"{AGENTS}/{name}.md": agent_file(c, role) for name, role in roles(c).items()}
    files |= {f"{BRIEFS}/{kit.kebab(role)}.md": brief_file(c, role) for role in roles(c).values()}
    return files | {".claude/roles.json": roles_file(c), "skills/employ/rules.md": rules_file()}


def lint_flows(c=None) -> list:
    """crewkit's flow lint: each tool a role's flows declare on a **Tools:** line that its role doesn't hold."""
    c = c or load()
    return lint.check_flow_tools(c["tools"], lint.flows_of(c["crew"], FLOWS, ROOT), list(c["crew"]["roles"]))


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    problems = lint_flows()
    for line in problems:
        print(f"lint: {line.replace(f'{ROOT}/', '')}")
    code = ck.sync(render(), ROOT, [AGENTS, BRIEFS], COMMAND, check="--check" in argv)
    if "--check" in argv:
        return 1 if code or problems else 0
    if problems:
        print(f"render: {len(problems)} flow tool problems; fix the **Tools:** lines or tools.yaml")
    return 1 if problems else 0
