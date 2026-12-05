"""The fact bank: its shape checked, and what the crew still wants to know from the owner kept beside it.

Usage: employmentcrew facts <command> --ws <path>

  check [--file F]      the bank's shape: `person.name`, each role's id and company, each fact's id, text and
                        source, every id once; exits 1 with one line a problem. The onboarding interview runs the
                        same check on the bank it drafts, before the owner sees it.
  questions [--all]     the questions as JSON for the console, {"questions": [...]}
  ask --about A --question Q [--why W] [--by ROLE]
                        add one open question and print its id. A is where its answer goes: a role id from
                        `roles:`, or person, person.<field>, education, target, positioning, skills, publications
                        or form_answers
  answer <id> [--state answered|deferred] [--by owner] [--words TEXT]
                        record the owner's words verbatim (stdin unless --words); `deferred` sets it aside
  file <id> --facts ID[,ID...]
                        once the crew has written the facts an answer gave: append the question, the answer and
                        those fact ids to interviews/<today>.md, and take the question out of the bank
  withdraw <id> [--why TEXT]
                        the crew no longer needs it: append it to interviews/<today>.md as withdrawn and take it out

The questions are crewkit.questions over facts/facts.yaml, as the layout's `questions:` block names it; this module
adds the bank's own check. A question is never read by a resume, a letter or a form; only filed facts are.
"""
from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

import yaml

from crewkit import questions
from crewkit.questions import Refused  # noqa: F401  the error the commands raise

from employmentcrew.tools import workspace

ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")
SOURCE = re.compile(r"^(resume|answer|linkedin|interview|lead)[-a-zA-Z0-9_. ()]*")


def store(ws: Path) -> questions.Store:
    return questions.Store.of(Path(ws), workspace.LAYOUT)


def ask(ws: Path, about: str, question: str, why: str = "", by: str = "lead", today: date | None = None) -> str:
    return questions.ask(store(ws), about, question, why, by, today)


def answer(ws: Path, qid: str, words: str, state: str = "answered", by: str = "owner", today: date | None = None) -> dict:
    return questions.answer(store(ws), qid, words, state, by, today)


def file(ws: Path, qid: str, fact_ids: list[str], today: date | None = None) -> Path:
    return questions.file(store(ws), qid, fact_ids, today)


def withdraw(ws: Path, qid: str, why: str = "", today: date | None = None) -> Path:
    return questions.withdraw(store(ws), qid, why, today)


def for_console(ws: Path) -> dict:
    return questions.for_console(store(ws))


def check(bank) -> list[str]:
    """What is wrong with a bank's shape, one line each; [] when nothing is."""
    if not isinstance(bank, dict):
        return ["the bank is a mapping: person, roles, education, skills, ..."]
    out = []
    person = bank.get("person")
    if not isinstance(person, dict) or not str(person.get("name") or "").strip():
        out.append("person.name: the owner's name is needed")
    roles = bank.get("roles") or []
    if not isinstance(roles, list):
        return out + ["roles: a list of roles"]
    seen: dict[str, str] = {}
    for i, r in enumerate(roles):
        where = f"roles[{i}]"
        if not isinstance(r, dict):
            out.append(f"{where}: a role is a mapping")
            continue
        rid = str(r.get("id") or "")
        where = f"roles.{rid or i}"
        if not ID.match(rid):
            out.append(f"{where}: an id of lowercase letters, digits and dashes")
        elif rid in seen:
            out.append(f"{where}: the id {rid} is used twice")
        seen[rid] = where
        if not str(r.get("company") or "").strip():
            out.append(f"{where}: company")
        for j, f in enumerate(r.get("facts") or []):
            if not isinstance(f, dict):
                out.append(f"{where}.facts[{j}]: a fact is a mapping")
                continue
            fid = str(f.get("id") or "")
            at = f"{where}.facts.{fid or j}"
            if not ID.match(fid):
                out.append(f"{at}: an id of lowercase letters, digits and dashes")
            elif fid in seen:
                out.append(f"{at}: the id {fid} is used twice")
            seen[fid] = at
            if not str(f.get("text") or "").strip():
                out.append(f"{at}: text")
            if not SOURCE.match(str(f.get("source") or "")):
                out.append(f"{at}: source, where the fact came from (resume-<file>, answer-<date>, linkedin-<date>)")
    qs = bank.get("questions")
    if qs is not None and (not isinstance(qs, list) or not all(isinstance(q, dict) for q in qs)):
        out.append("questions: a list of questions")
    return out


def bank_check(ctx) -> list[str]:
    """The onboarding interview's check on the bank it drafts (crewkit.interview: `check: {fn: ...}`)."""
    return check(ctx.value)


def main(argv: list | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    rest = [a for a in argv if a not in ("--all",)]
    words = [a for i, a in enumerate(rest) if not a.startswith("--") and (i == 0 or rest[i - 1] not in ("--ws", "--file"))]
    if words[:1] == ["check"]:
        opt = lambda k: rest[rest.index(k) + 1] if k in rest and rest.index(k) + 1 < len(rest) else None
        path = Path(opt("--file")) if opt("--file") else workspace.root_of(opt("--ws")) / workspace.FACTS
        problems = check(yaml.safe_load(path.read_text()) or {})
        print("\n".join(problems) or f"{path}: the bank's shape is sound")
        return 1 if problems else 0
    return questions.main(rest, lambda ws: store(workspace.root_of(ws)), "employmentcrew facts")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
