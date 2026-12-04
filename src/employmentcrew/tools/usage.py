"""How much context a crew run used, read from Claude Code's own transcripts.

Usage: employmentcrew usage [--ws <path>] [--session <id>] [--turn last|all|cycle|<n>] [--top N] [--save] [--json] [--line]

Claude Code writes each session to ~/.claude/projects/<the folder's path, dashed>/<session>.jsonl and
each subagent to <session>/subagents/agent-<id>.jsonl (with a .meta.json naming its type and
description). Every API call there carries `usage`; the context an agent held at that call is
input + cache_creation + cache_read tokens. This reports, for the Lead's turns (a turn starts at a
prompt the owner typed) and for each subagent spawned in them:

  start, end, peak   the context held at the first, last and largest call
  calls              API calls made
  top results        the tool results that added the most text, by characters (about 4 to a token)

  tokens             every token the calls processed: input, cache writes and cache reads (the
                     context sent again on each call, billed at a fraction) plus output, each API call
                     once (Claude Code writes a call as several rows)
  usd                those calls at API list price by model (crewkit.usage.PRICES), not a plan's bill

`--turn cycle` covers the whole /employ cycle: from the last prompt that ran /employ to now, across
the owner's replies in between, with every subagent spawned in it. `--line` prints only the totals,
the line the Lead ends the cycle with: tokens and API price (2026-11-04, the owner: "print out the total
tokens used once the entire cycle is complete"; 2026-11-05: add the API price).

It checks each subagent's peak against BUDGET, the context a run that finds nothing new should
stay under (2026-11-04: a quiet inbox leg of 3 threads took 99,558 tokens). `--save` appends the
report to <ws>/evidence/<date>/usage.jsonl, so runs can be compared day to day. The newest session
of the workspace's folder is read unless --session names one.
"""
import json
import sys
from datetime import date
from pathlib import Path

from crewkit import usage as ck
from employmentcrew.tools import workspace

# The peak context, in tokens, a role's run should stay under when it finds nothing new. The Lead's
# budget is what one turn may add on top of the context it started with.
BUDGET = {"lead": 40_000, "employ-correspondent": 60_000, "employ-alerts": 60_000, "employ-scout": 60_000, "employ-tailor": 90_000,
          "employ-applicant": 90_000, "employ-profile-editor": 90_000, "employ-reviewer": 60_000}

project_dir = ck.project_dir
walk = ck.walk


def report(session: Path, turn: str = "last", top: int = 5) -> dict:
    return ck.report(session, turn, top, command="/employ", budgets=BUDGET)


def line(rep: dict) -> str:
    """The one line the Lead ends an /employ cycle with: total tokens and their API price (owner,
    2026-11-04: "I want one number: total tokens"; 2026-11-05: add the API price)."""
    return ck.line(rep)


def text(rep: dict) -> str:
    return ck.text(rep)


def main(argv=None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    if {"-h", "--help"} & set(argv):
        raise SystemExit(__doc__)
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else d
    ws = workspace.root_of(opt("--ws"))
    pdir = project_dir(Path(opt("--ws") or ".") if opt("--ws") else Path.cwd())
    if not pdir.exists():
        pdir = project_dir(ws)
    sessions = sorted(pdir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    if opt("--session"):
        named = ck.session_path(opt("--session"))  # any folder's session, and never a path the id spells
        if named is None:
            raise SystemExit(f"no Claude Code transcript for session {opt('--session')}")
        sessions = [named]
    if not sessions or not sessions[-1].exists():
        raise SystemExit(f"no Claude Code transcript under {pdir}")
    rep = report(sessions[-1], opt("--turn", "last"), int(opt("--top", 5)))
    if "--save" in argv:
        out = ws / "evidence" / f"{date.today():%Y-%m-%d}" / "usage.jsonl"
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("a", encoding="utf-8") as f:
            for t in rep["turns"]:
                f.write(json.dumps({"session": rep["session"], **t}, ensure_ascii=False) + "\n")
    print(json.dumps(rep, indent=1) if "--json" in argv else line(rep) if "--line" in argv else text(rep))


if __name__ == "__main__":
    main()
