"""The fact bank's questions: what the crew still wants to know from the owner, kept beside the facts they'd fill.

Usage: employmentcrew facts <command> --ws <path>

  questions [--all]     the questions as JSON for the console, {"questions": [...]}: open, set aside and answered
                        (--all adds none; filed questions have left the bank for interviews/<date>.md)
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

A question is never read by a resume, a letter or a form; only filed facts are. `questions:` is a top-level key of
facts/facts.yaml, and this module rewrites that block alone, so every comment and key above or below it stays as it
was. Each question:

    - id: q-004
      about: moxie
      asked: 2026-12-04 (lead)
      question: What were your titles at Moxie, and how large was your team?
      why: Gives the Moxie role a title line and a team size.
      state: open                  # open | answered | deferred
      answer: "..."                # the owner's words, verbatim
      answered: 2026-12-04 (owner)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

import yaml

from employmentcrew.tools import workspace

STATES = ("open", "answered", "deferred")
PLACES = ("person", "education", "target", "positioning", "skills", "publications", "form_answers")
HEADER = ("# What the crew still wants to know from you, beside the facts each answer would fill. No resume reads\n"
          "# these; an answer becomes facts when the crew files it, and the question moves to interviews/<date>.md.\n")
# The block runs from `questions:` through its indented lines and blank lines; a comment at column 0 belongs to
# whatever key follows, so it ends the block.
BLOCK = re.compile(r"(?m)^questions:.*\n(?:(?:[ \t].*|[ \t]*)\n)*")
QID = re.compile(r"\bq-(\d+)\b")
LABELS = {"person": "About you", "education": "Education", "target": "What you're looking for",
          "positioning": "How you describe yourself", "skills": "Skills", "publications": "Publications",
          "form_answers": "Application forms"}


class Refused(Exception):
    """A change the bank doesn't allow; nothing was written."""


def _bank_text(ws: Path) -> str:
    return (ws / workspace.FACTS).read_text(encoding="utf-8")


def load(ws: Path) -> tuple[dict, list]:
    """(the bank, its questions)."""
    bank = yaml.safe_load(_bank_text(ws)) or {}
    qs = bank.get("questions") or []
    if not isinstance(qs, list) or not all(isinstance(q, dict) for q in qs):
        raise Refused("facts.yaml: `questions:` is not a list of questions")
    return bank, qs


def _dump(qs: list) -> str:
    """The `questions:` block, its list indented two spaces as the rest of the bank is."""
    if not qs:
        return "questions: []\n"
    body = yaml.safe_dump(qs, sort_keys=False, allow_unicode=True, width=110, default_flow_style=False)
    return "questions:\n" + "".join(f"  {line}\n" if line else "\n" for line in body.rstrip("\n").split("\n"))


def save(ws: Path, qs: list) -> None:
    """Rewrite the bank's `questions:` block alone, then read the file back; nothing else in it changes."""
    path = ws / workspace.FACTS
    before = _bank_text(ws)
    block = _dump(qs)
    m = BLOCK.search(before)
    if m:
        after = before[:m.start()] + block + ("\n" if m.end() < len(before) else "") + before[m.end():]
    else:
        after = before.rstrip("\n") + "\n\n" + HEADER + block
    try:
        parsed = yaml.safe_load(after) or {}
        old = yaml.safe_load(before) or {}
    except yaml.YAMLError as e:
        raise Refused(f"facts.yaml would not parse after the change ({e}); nothing written")
    if (parsed.get("questions") or []) != qs or {k: v for k, v in parsed.items() if k != "questions"} != \
            {k: v for k, v in old.items() if k != "questions"}:
        raise Refused("facts.yaml would change outside `questions:`; nothing written")
    path.write_text(after, encoding="utf-8")


def _next_id(ws: Path, qs: list) -> str:
    seen = [int(m.group(1)) for q in qs for m in [QID.fullmatch(str(q.get("id", "")))] if m]
    folder = ws / workspace.PATHS["interviews"]
    for f in folder.glob("*.md") if folder.is_dir() else []:
        seen += [int(n) for n in QID.findall(f.read_text(errors="ignore"))]
    return f"q-{max(seen, default=0) + 1:03d}"


def _place(bank: dict, about: str) -> str:
    """The label a question's `about` shows under; Refused when it names nothing in the bank."""
    roles = {r.get("id"): r for r in bank.get("roles") or [] if isinstance(r, dict)}
    if about in roles:
        r = roles[about]
        return str(r.get("company") or about)
    head = about.split(".", 1)[0]
    if head in PLACES and (head == "person" or "." not in about):
        return LABELS[head]
    raise Refused(f"`{about}` is not a role id in the bank nor one of {', '.join(PLACES)} (person.<field> too)")


def _find(qs: list, qid: str) -> dict:
    q = next((q for q in qs if q.get("id") == qid), None)
    if q is None:
        raise Refused(f"the bank has no question {qid}")
    return q


def _stamp(by: str, today: date | None) -> str:
    return f"{(today or date.today()).isoformat()} ({by})"


def ask(ws: Path, about: str, question: str, why: str = "", by: str = "lead", today: date | None = None) -> str:
    bank, qs = load(ws)
    _place(bank, about)
    if not question.strip():
        raise Refused("a question needs its text")
    if any(q.get("question", "").strip() == question.strip() and q.get("about") == about for q in qs):
        raise Refused("the bank already asks that")
    qid = _next_id(ws, qs)
    entry = {"id": qid, "about": about, "asked": _stamp(by, today), "question": question.strip()}
    if why.strip():
        entry["why"] = why.strip()
    entry["state"] = "open"
    save(ws, [*qs, entry])
    return qid


def answer(ws: Path, qid: str, words: str, state: str = "answered", by: str = "owner", today: date | None = None) -> dict:
    if state not in ("answered", "deferred"):
        raise Refused(f"state is answered or deferred, not {state}")
    words = words.strip()
    if state == "answered" and not words:
        raise Refused("an answer needs the owner's words")
    _, qs = load(ws)
    q = _find(qs, qid)
    if words:
        q["answer"] = words
    if state == "answered":
        q["answered"] = _stamp(by, today)
    q["state"] = state
    save(ws, qs)
    return q


def _archive(ws: Path, q: dict, last: str, today: date | None) -> Path:
    day = (today or date.today()).isoformat()
    path = ws / workspace.PATHS["interviews"] / f"{day}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"## {q['id']} {q.get('about', '')}", f"- Asked: {q.get('asked', '')}", f"- Question: {q.get('question', '')}"]
    if q.get("why"):
        lines.append(f"- Why: {q['why']}")
    if q.get("answer"):
        lines += [f"- Answer: \"{q['answer']}\"", f"- Answered: {q.get('answered', '')}"]
    lines.append(last)
    head = "" if path.is_file() else f"# Interview, {day}\n\nQuestions filed from the fact bank: each one, the owner's words, and the facts they became.\n"
    with path.open("a", encoding="utf-8") as f:
        f.write(head + "\n" + "\n".join(lines) + "\n")
    return path


def file(ws: Path, qid: str, fact_ids: list[str], today: date | None = None) -> Path:
    bank, qs = load(ws)
    q = _find(qs, qid)
    if q.get("state") != "answered":
        raise Refused(f"{qid} has no answer to file")
    known = {f.get("id") for r in bank.get("roles") or [] if isinstance(r, dict)
             for f in r.get("facts") or [] if isinstance(f, dict)}
    unknown = [i for i in fact_ids if i not in known]
    if not fact_ids or unknown:
        raise Refused(f"file names the facts the answer became; not in the bank: {', '.join(unknown) or '(none named)'}"
                      if unknown else "file names the facts the answer became (--facts)")
    path = _archive(ws, q, f"- Filed: {(today or date.today()).isoformat()} as {', '.join(fact_ids)}", today)
    save(ws, [x for x in qs if x is not q])
    return path


def withdraw(ws: Path, qid: str, why: str = "", today: date | None = None) -> Path:
    _, qs = load(ws)
    q = _find(qs, qid)
    path = _archive(ws, q, f"- Withdrawn: {(today or date.today()).isoformat()}" + (f": {why}" if why else ""), today)
    save(ws, [x for x in qs if x is not q])
    return path


def for_console(ws: Path) -> dict:
    """The console's question shape (crewkit.console): topic is where the answer goes, notes say what it adds."""
    bank, qs = load(ws)
    out = []
    for q in qs:
        try:
            topic = _place(bank, str(q.get("about", "")))
        except Refused:
            topic = str(q.get("about", ""))
        answered, _, by = str(q.get("answered", "")).partition(" ")
        out.append({"id": q.get("id"), "topic": topic, "question": q.get("question", ""),
                    "notes": [f"What it adds: {q['why']}"] if q.get("why") else [],
                    "answer": q.get("answer", ""), "answered": answered, "by": by.strip("()"),
                    "state": q.get("state") if q.get("state") in STATES else "open"})
    return {"questions": out}


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(prog="employmentcrew facts", description="The fact bank's questions for the owner.")
    ap.add_argument("--ws", help="the workspace (default: found from the current folder)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("questions")
    p = sub.add_parser("ask")
    p.add_argument("--about", required=True)
    p.add_argument("--question", required=True)
    p.add_argument("--why", default="")
    p.add_argument("--by", default="lead")
    p = sub.add_parser("answer")
    p.add_argument("id")
    p.add_argument("--state", choices=("answered", "deferred"), default="answered")
    p.add_argument("--by", default="owner")
    p.add_argument("--words")
    p = sub.add_parser("file")
    p.add_argument("id")
    p.add_argument("--facts", required=True, help="the fact ids the answer became, comma separated")
    p = sub.add_parser("withdraw")
    p.add_argument("id")
    p.add_argument("--why", default="")
    a = ap.parse_args(argv)
    ws = workspace.root_of(a.ws)
    try:
        if a.cmd == "questions":
            print(json.dumps(for_console(ws)))
        elif a.cmd == "ask":
            print(ask(ws, a.about, a.question, a.why, a.by))
        elif a.cmd == "answer":
            words = a.words if a.words is not None else ("" if sys.stdin.isatty() else sys.stdin.read())
            print(f"{a.id}: {answer(ws, a.id, words, a.state, a.by)['state']}")
        elif a.cmd == "file":
            print(f"{a.id}: filed in {file(ws, a.id, [x.strip() for x in a.facts.split(',') if x.strip()])}")
        else:
            print(f"{a.id}: withdrawn in {withdraw(ws, a.id, a.why)}")
    except (Refused, yaml.YAMLError) as e:
        print(f"facts: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
