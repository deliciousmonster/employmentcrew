"""The fact bank's shape: `employmentcrew questions check [--ws W | --file F]`, the one word this crew adds to crewkit.questions
(its `facts` command, over the bank as the layout's `questions:` block names it). It prints one line a problem and exits
1 when there is any: `person.name`, each role's id and company, each fact's id, text and source, every id once. The
onboarding interview runs the same check on the bank it drafts, before the owner sees it.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from employmentcrew.tools import workspace

ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")
SOURCE = re.compile(r"^(resume|answer|linkedin|interview|lead)[-a-zA-Z0-9_. ()]*")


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


FIGURE = re.compile(r"\d[\d,.]*\s?(?:%|x|ms|[KMB]\b)?")


def resume_check(ctx) -> list[str]:
    """The onboarding interview's check on the base resume it drafts: every figure in it is one the bank holds."""
    from crewkit.onboard import get
    bank = get(ctx.doc, "bank") or {}
    told = " ".join(str(f.get("text") or "") for r in bank.get("roles") or [] for f in r.get("facts") or [])
    text = str(ctx.value or "")
    body = text.split("EXPERIENCE", 1)[-1].split("EDUCATION", 1)[0]  # the header's phone and the dates are not claims
    body = "\n".join(line for line in body.splitlines() if not line.count(" | ") >= 2)
    out = [f"the figure {m.group(0).strip()} is in no fact" for m in FIGURE.finditer(body) if m.group(0).strip() not in told]
    if "SUMMARY" not in text or "EXPERIENCE" not in text:
        out.append("the resume has a SUMMARY and an EXPERIENCE section")
    return out


def voice_check(ctx) -> list[str]:
    """The onboarding interview's check on the voice it drafts: the voice file's sections, and each key phrase citing
    facts the bank holds."""
    from crewkit.onboard import get
    v = ctx.value if isinstance(ctx.value, dict) else {}
    ids = {f.get("id") for r in (get(ctx.doc, "bank") or {}).get("roles") or [] for f in r.get("facts") or []}
    out = [f"voice_md: the section {h}" for h in ("## Approved summary", "## Diction", "## Pedigree")
           if h not in str(v.get("voice_md") or "")]
    phrases = v.get("phrases")
    if not isinstance(phrases, list) or not phrases:
        return out + ["phrases: a list of key phrases"]
    for i, ph in enumerate(phrases):
        where = f"phrases.{(ph or {}).get('id') or i}"
        if not isinstance(ph, dict) or not ID.match(str(ph.get("id") or "")):
            out.append(f"{where}: an id of lowercase letters, digits and dashes")
            continue
        if not str(ph.get("text") or "").strip():
            out.append(f"{where}: text")
        out += [f"{where}: the fact {f} is not in the bank" for f in ph.get("facts") or [] if f not in ids]
        if not ph.get("facts"):
            out.append(f"{where}: the facts it rests on")
    return out


def check_command(argv: list[str], ws_of) -> int:
    """`questions check [--ws W | --file F]` (layout `questions.commands.check`)."""
    opt = lambda k: argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else None
    path = Path(opt("--file")) if opt("--file") else Path(ws_of(opt("--ws"))) / workspace.FACTS
    problems = check(yaml.safe_load(path.read_text()) or {})
    print("\n".join(problems) or f"{path}: the bank's shape is sound")
    return 1 if problems else 0
