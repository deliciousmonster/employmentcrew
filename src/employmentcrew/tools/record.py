"""The owner's record: the one source the LinkedIn profile and every base resume are rendered from.

The fact bank (`<ws>/facts/facts.yaml`) says what is true. The record (`<ws>/record/`) says how it is
told: the bullets and narratives built on those facts, the LinkedIn sections, and which bullets each
base resume carries. `profile/linkedin.md` and `resumes/base/<slug>.md` are outputs; nobody edits
them by hand.

  record/profile.yaml          LinkedIn's sections (top card, contact, education, publications,
                               skills, recommendations, causes) and the resume's shared lines
  record/history.yaml          every position: its LinkedIn entries, its resume header lines, and
                               its bullet library (each bullet cites the facts it rests on)
  record/narratives/<id>.md    long-form prose with front matter (id, facts, status, basis):
                               about.md, featured-<n>.md, career.md and any story worth keeping
  record/summaries.yaml        the summary sentences every resume composes its summary from
                               (each with the facts it rests on)
  record/letters.yaml          key phrases for cover letters; a letter itself is written for each
                               posting and is the one document not rendered from the record
  record/resumes/<slug>.yaml   one base resume: title, summary (sentence ids), the bullet ids per
                               position, skill lines

A tailored resume is a spec too: `<application folder>/resume.yaml` names a base (`base:`) and
overrides what the posting needs, choosing only bullets and sentences the record holds;
`record tailor <folder>` renders it to `resume.md`. Wording a posting needs that the record lacks
is added to the record first (approved and stamped), then chosen. ats_check's `record` gate fails
a resume line the record doesn't hold.

Each bullet and narrative carries `basis`, a short hash of the facts it cites as they stood when
the owner approved its wording. When a fact changes, its bullets go stale until they are reworded
and stamped again.

Usage: python -m employmentcrew.tools.record <command> --ws <ws>
  import            build record/ from profile/linkedin.md and resumes/base/*.md (once, at setup)
  check             references, figures, retired claims, phrasing, staleness, LinkedIn limits,
                    base resumes that conflict with LinkedIn, resume titles the scout searches for
  render            print what each output would be, and which differ from the files
  regen [--pdf]     write the outputs that differ; with --pdf rebuild and ats_check their PDFs
  tailor <folder>   render <folder>/resume.yaml to <folder>/resume.md; fail a line the record
                    doesn't hold and a conflict with LinkedIn (a position, employer, title, date
                    range or same-fact figure that differs); note each line LinkedIn doesn't tell
                    as resume-only, which needs no approval
  contained <md>    list the lines of a resume the record doesn't hold
  upgrade           move a workspace's record to the current layout (summary sentences,
                    letter phrases); safe to run again
  stamp <id>|--all  record the current facts as the basis of a bullet or narrative
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml
from crewkit.workspace import knowledge

from employmentcrew.tools.workspace import root_of

FIGURE = re.compile(r"(?<![\w.])(?:\$?\d[\d,.]*(?:\s?(?:M|K|MM|ms|x|%|\+))+|\$\d[\d,.]*)")
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
MON_YEAR = re.compile(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (\d{4})\b")
LIMITS = {"headline": 220, "about": 2600, "description": 2000}
LINKEDIN_PREAMBLE = """\
# LinkedIn profile: {url}

Rendered from `../record/` by `python -m employmentcrew.tools.record regen`; edit the record, not this
file. LinkedIn is the published copy, and `linkedin.live.md` beside it is the profile as last read
or published, so `diff -u linkedin.live.md linkedin.md` is what is pending.

Last matched to the live profile: {last_matched}
"""
SKILLS_NOTE = ("Names exactly as LinkedIn spells them. LinkedIn lists new skills first, so this order is "
               "the record's and drift checks compare the names, not their order.")
# Notes earlier renders wrote above the list; read back and compared as no content.
SKILLS_NOTES = {SKILLS_NOTE, "Names exactly as LinkedIn spells them, in its display order."}
SKILLS_SECTION = re.compile(r"^(## Skills \(\d+\)\n)(.*?)(?=^## |\Z)", flags=re.M | re.S)


# ---------------------------------------------------------------- loading


def dump(data) -> str:
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100)


def read_md(path: Path) -> tuple[dict, str]:
    """Front matter and body of a narrative file."""
    text = path.read_text(encoding="utf-8")
    if text.startswith("---\n"):
        head, body = text[4:].split("\n---\n", 1)
        return yaml.safe_load(head) or {}, body.lstrip("\n")
    return {}, text


def write_md(path: Path, meta: dict, body: str) -> None:
    path.write_text("---\n" + dump(meta) + "---\n\n" + body.rstrip("\n") + "\n", encoding="utf-8")


class Record:
    def __init__(self, ws: Path):
        self.ws = Path(ws)
        self.dir = self.ws / "record"
        self.facts = yaml.safe_load((self.ws / "facts/facts.yaml").read_text(encoding="utf-8")) or {}
        self.profile = self._yaml("profile.yaml")
        self.history = self._yaml("history.yaml").get("positions", [])
        self.narratives = {}
        for p in sorted((self.dir / "narratives").glob("*.md")):
            meta, body = read_md(p)
            self.narratives[meta.get("id", p.stem)] = {"meta": meta, "body": body, "path": p}
        self.specs = {p.stem: yaml.safe_load(p.read_text(encoding="utf-8")) or {}
                      for p in sorted((self.dir / "resumes").glob("*.yaml"))}
        self.summaries = {s["id"]: s for s in self._yaml("summaries.yaml").get("sentences", []) or []}
        self.letters = self._yaml("letters.yaml").get("phrases", []) or []

    def _yaml(self, name: str) -> dict:
        p = self.dir / name
        return (yaml.safe_load(p.read_text(encoding="utf-8")) or {}) if p.exists() else {}

    # facts, indexed by id
    def fact_index(self) -> dict:
        out = {}
        for role in self.facts.get("roles", []) or []:
            for f in role.get("facts", []) or []:
                out[f["id"]] = f
        return out

    def basis(self, fact_ids) -> str:
        idx = self.fact_index()
        blob = json.dumps([idx.get(i, {}).get("text", "") for i in fact_ids], ensure_ascii=False)
        return hashlib.sha1(blob.encode()).hexdigest()[:8]

    def bullets(self) -> dict:
        """bullet id -> (position id, bullet)."""
        return {b["id"]: (pos["id"], b) for pos in self.history for b in pos.get("bullets", []) or []}

    def position(self, pid: str) -> dict:
        return next(p for p in self.history if p["id"] == pid)

    def clauses(self) -> dict:
        """clause id -> (bullet id, clause)."""
        return {c["id"]: (b["id"], c) for pos in self.history for b in pos.get("bullets", []) or []
                for c in b.get("clauses", []) or []}


# ---------------------------------------------------------------- bullets and clauses
#
# A bullet's `text` is a base sentence that stands alone; LinkedIn and the base resumes can use it
# as it is. Its `clauses:` are approved details a tailored resume may chain onto it, each with its
# own facts: `{id, text, facts, join}`, where `join` (default ", ") goes before the clause text.
# A choice names a bullet and, optionally, its clauses in order: "acme-17" or
# "acme-17 + acme-17-rag" (or the mapping {acme-17: [acme-17-rag]}).


def choice(item) -> tuple[str, list[str]]:
    if isinstance(item, dict):
        (bid, cids), = item.items()
        return bid, list(cids or [])
    bid, *cids = [x.strip() for x in str(item).split("+")]
    return bid, cids


def bullet_text(bullet: dict, cids=()) -> str:
    """The base sentence with the chosen clauses chained on, in the order given."""
    text = bullet["text"].strip()
    if not cids:
        return text
    by_id = {c["id"]: c for c in bullet.get("clauses", []) or []}
    stem = text[:-1] if text.endswith(".") else text
    return stem + "".join(by_id[c].get("join", ", ") + by_id[c]["text"].strip() for c in cids) + "."


def chosen_facts(bullet: dict, cids=()) -> list:
    by_id = {c["id"]: c for c in bullet.get("clauses", []) or []}
    return list(bullet.get("facts") or []) + [f for c in cids for f in by_id.get(c, {}).get("facts") or []]


def chained(bullet: dict, line: str) -> bool:
    """Whether a line is this bullet's base sentence with some of its clauses chained on."""
    text = bullet["text"].strip()
    if line == text:
        return True
    stem = text[:-1] if text.endswith(".") else text
    if not line.startswith(stem):
        return False
    rest, left = line[len(stem):], list(bullet.get("clauses", []) or [])
    while rest != ".":
        for c in left:
            piece = c.get("join", ", ") + c["text"].strip()
            if rest.startswith(piece):
                rest = rest[len(piece):]
                left.remove(c)
                break
        else:
            return False
    return True


# ---------------------------------------------------------------- rendering


def render_linkedin(rec: Record) -> str:
    li = rec.profile.get("linkedin", {})
    bullets = rec.bullets()
    out = [LINKEDIN_PREAMBLE.format(url=li.get("url", ""), last_matched=li.get("last_matched", "never"))]

    def kv_section(title, mapping):
        out.append(f"## {title}\n")
        out.append("\n".join(f"- {k}: {v}" for k, v in mapping.items()) + "\n")

    kv_section("Top card", li.get("top_card", {}))
    kv_section("Contact info", li.get("contact", {}))

    about = rec.narratives.get("about")
    out.append("## About\n")
    if about:
        out.append(about["body"].rstrip("\n") + "\n")

    out.append("## Featured\n")
    if li.get("featured_note"):
        out.append(li["featured_note"].rstrip("\n") + "\n")
    for item in li.get("featured", []) or []:
        n = rec.narratives[item["narrative"]]
        out.append(f"### {item['heading']}\n")
        out.append(n["body"].rstrip("\n") + "\n")

    out.append("## Experience\n")
    for pos in rec.history:
        entries = pos.get("linkedin", []) or []
        group = pos.get("linkedin_group")
        if group:
            out.append(f"### {group}\n")
        for e in entries:
            out.append(("#### " if group else "### ") + e["heading"] + "\n")
            out.append("\n".join(f"- {k}: {v}" for k, v in (e.get("fields") or {}).items()) + "\n")
            out.append(description(e, bullets) + "\n")

    out.append("## Education\n")
    for ed in li.get("education", []) or []:
        out.append(f"### {ed['school']}\n")
        out.append("\n".join(f"- {k}: {v}" for k, v in (ed.get("fields") or {}).items()) + "\n")

    out.append("## Publications\n")
    if li.get("publications_note"):
        out.append(li["publications_note"].rstrip("\n") + "\n")
    out.append("\n".join(f"- {p}" for p in li.get("publications", []) or []) + "\n")

    skills = li.get("skills", []) or []
    out.append(f"## Skills ({len(skills)})\n")
    out.append(SKILLS_NOTE + "\n")
    out.append(", ".join(skills) + "\n")

    out.append("## Recommendations\n")
    out.append("\n".join(f"- {r}" for r in li.get("recommendations", []) or []) + "\n")
    out.append("## Causes\n")
    out.append(str(li.get("causes", "")) + "\n")
    # Sections the live profile shows that the record keeps as read: Interests, Activity and the like.
    for sec in li.get("sections", []) or []:
        out.append(f"## {sec['heading']}\n")
        body = sec.get("text") or "\n".join(f"- {i}" for i in sec.get("items", []) or [])
        out.append(str(body).rstrip("\n") + "\n")
    if li.get("linkedin_only"):
        out.append("## LinkedIn-only facts (not in the fact bank)\n")
        out.append(li["linkedin_only"].rstrip("\n") + "\n")
    return mask_linkedin("\n".join(out), li)


def mask_linkedin(text: str, li: dict) -> str:
    """Apply `linkedin: replace:` ({from, to}, in order): names the owner keeps on resumes but
    off LinkedIn, such as a customer. Put whole phrases before bare names so grammar holds."""
    for r in li.get("replace", []) or []:
        text = text.replace(r["from"], r["to"])
    return text


def description(entry: dict, bullets: dict) -> str:
    """A LinkedIn position's description box: intro paragraphs, then bullets."""
    parts = [p for p in (entry.get("intro") or [])]
    lines = ["• " + bullet_text(bullets[bid][1], cids)
             for bid, cids in map(choice, entry.get("bullets", []) or [])]
    if lines:
        parts.append("\n".join(lines))
    return "\n\n".join(parts) if parts else "(no description)"


def resolve(rec: Record, spec: dict) -> dict:
    """A spec with its `base:` filled in: every key the spec doesn't set comes from the base."""
    if not spec.get("base"):
        return spec
    return {**rec.specs[spec["base"]], **{k: v for k, v in spec.items() if k != "base"}}


def summary_text(rec: Record, summary) -> str:
    """A summary is a list of sentence ids from summaries.yaml (or, before upgrade, plain text)."""
    if isinstance(summary, str):
        return summary.strip()
    return " ".join(rec.summaries[i]["text"].strip() for i in summary)


def render_resume(rec: Record, slug: str, spec: dict | None = None) -> str:
    spec = resolve(rec, spec if spec is not None else rec.specs[slug])
    rp = rec.profile.get("resume", {})
    bullets = rec.bullets()
    out = [rp["name"], spec["title"], rp["contact"], "", "SUMMARY", "", summary_text(rec, spec["summary"]), "",
           "EXPERIENCE", ""]
    chosen = spec.get("positions", {}) or {}
    for pos in rec.history:
        if pos["id"] not in chosen:
            continue
        out.extend((spec.get("headers") or {}).get(pos["id"]) or (pos.get("resume") or {}).get("lines", []))
        out.extend("- " + bullet_text(bullets[bid][1], cids) for bid, cids in map(choice, chosen[pos["id"]] or []))
        out.append("")
    out.extend(["SKILLS", ""])
    lines = rp.get("skill_lines", {})
    out.extend(lines.get(k, k) for k in spec.get("skills", []))
    out.append("")
    for name in spec.get("sections", ["PUBLICATIONS AND SPEAKING", "EDUCATION"]):
        out.extend([name, ""])
        out.extend((spec.get("section_text") or {}).get(name) or rp.get("sections", {}).get(name, []))
        out.append("")
    return "\n".join(out).rstrip("\n") + "\n"


def outputs(rec: Record) -> dict:
    """output path (relative to ws) -> rendered text."""
    out = {"profile/linkedin.md": render_linkedin(rec)}
    for slug in rec.specs:
        out[f"resumes/base/{slug}.md"] = render_resume(rec, slug)
    return out


# ---------------------------------------------------------------- checking


def check(rec: Record) -> list[tuple[str, str, str]]:
    """(level, where, message): level is FAIL, STALE or WARN."""
    issues = []
    add = lambda level, where, msg: issues.append((level, where, msg))
    idx = rec.fact_index()
    bank_text = re.sub(r"\s+", " ", (rec.ws / "facts/facts.yaml").read_text(encoding="utf-8"))
    retired = rec.facts.get("retired", []) or []
    phrasing = rec.facts.get("phrasing", []) or []

    def claim_checks(where, text, fact_ids):
        for fid in fact_ids:
            if fid not in idx:
                add("FAIL", where, f"cites unknown fact {fid}")
        cited = re.sub(r"\s+", " ", " ".join(idx.get(f, {}).get("text", "") for f in fact_ids)
                       + " " + json.dumps(rec.facts.get("person", {}), ensure_ascii=False))
        for fig in sorted(set(m.group(0).strip() for m in FIGURE.finditer(text))):
            if fig not in bank_text:
                add("FAIL", where, f"figure {fig} is not in the fact bank")
            elif fact_ids and fig not in cited:
                add("WARN", where, f"figure {fig} is in the bank but not in the facts it cites")
        for item in retired:
            for pat in item.get("patterns") or [re.escape(item["claim"])]:
                if re.search(pat, text):
                    add("FAIL", where, f"retired claim: {item['claim']}")
        for item in phrasing:
            m = re.search(item["avoid"], text)
            if m:
                add("FAIL", where, f"'{m.group(0)}' -> {item.get('use', 'rephrase')}")

    seen = set()
    for pos in rec.history:
        for b in pos.get("bullets", []) or []:
            where = f"bullet {b['id']}"
            if b["id"] in seen:
                add("FAIL", where, "duplicate id")
            seen.add(b["id"])
            fids = b.get("facts") or []
            if not fids:
                add("WARN", where, "cites no facts")
            claim_checks(where, b["text"], fids)
            if fids and not b.get("basis"):
                add("WARN", where, "not stamped: approve its wording, then stamp")
            elif fids and b["basis"] != rec.basis(fids):
                add("STALE", where, "a fact it cites changed since its wording was approved; reword, then stamp")
            for c in b.get("clauses", []) or []:
                cw = f"clause {c['id']}"
                if c["id"] in seen:
                    add("FAIL", cw, "duplicate id")
                seen.add(c["id"])
                cf = c.get("facts") or []
                claim_checks(cw, c["text"], cf)
                if cf and not c.get("basis"):
                    add("WARN", cw, "not stamped: approve its wording, then stamp")
                elif cf and c["basis"] != rec.basis(cf):
                    add("STALE", cw, "a fact it cites changed since its wording was approved; reword, then stamp")
        for e in pos.get("linkedin", []) or []:
            where = f"linkedin {e['heading']}"
            claim_checks(where, "\n".join(e.get("intro") or []), e.get("facts") or [])
            for bid, cids in map(choice, e.get("bullets", []) or []):
                if bid not in rec.bullets():
                    add("FAIL", where, f"unknown bullet {bid}")
                for cid in cids:
                    if rec.clauses().get(cid, (None,))[0] != bid:
                        add("FAIL", where, f"{cid} is not a clause of {bid}")
            text = description(e, rec.bullets())
            if len(text) > LIMITS["description"]:
                add("FAIL", where, f"{len(text)} characters; LinkedIn allows {LIMITS['description']}")

    for nid, n in rec.narratives.items():
        where = f"narrative {nid}"
        fids = n["meta"].get("facts") or []
        claim_checks(where, n["body"], fids)
        if fids and n["meta"].get("basis") and n["meta"]["basis"] != rec.basis(fids):
            add("STALE", where, "a fact it cites changed since it was approved; revise, then stamp")
        if n["meta"].get("status", "approved") != "approved":
            add("WARN", where, f"status {n['meta'].get('status')}: not yet approved by the owner")

    li = rec.profile.get("linkedin", {})
    headline = (li.get("top_card") or {}).get("Headline", "")
    if len(headline) > LIMITS["headline"]:
        add("FAIL", "linkedin headline", f"{len(headline)} characters; LinkedIn allows {LIMITS['headline']}")
    if "about" in rec.narratives:
        body = rec.narratives["about"]["body"].strip()
        if len(body) > LIMITS["about"]:
            add("FAIL", "linkedin about", f"{len(body)} characters; LinkedIn allows {LIMITS['about']}")

    for sid, sent in rec.summaries.items():
        claim_checks(f"summary sentence {sid}", sent["text"], sent.get("facts") or [])
        fids = sent.get("facts") or []
        if fids and sent.get("basis") and sent["basis"] != rec.basis(fids):
            add("STALE", f"summary sentence {sid}", "a fact it cites changed since it was approved; reword, then stamp")
    for ph in rec.letters:
        claim_checks(f"letter phrase {ph.get('id')}", ph.get("text", ""), ph.get("facts") or [])
    for slug, spec in rec.specs.items():
        if not isinstance(spec.get("summary"), str):
            for sid in spec.get("summary") or []:
                if sid not in rec.summaries:
                    add("FAIL", f"resume {slug}", f"unknown summary sentence {sid}")

    # Bullets a base resume chooses must exist and sit under their own position. A bullet LinkedIn
    # doesn't tell is fine; what fails is a resume that conflicts with LinkedIn (`conflicts`).
    bullets = rec.bullets()
    for slug, spec in rec.specs.items():
        for pid, ids in (spec.get("positions") or {}).items():
            for bid, cids in map(choice, ids or []):
                for cid in cids:
                    if rec.clauses().get(cid, (None,))[0] != bid:
                        add("FAIL", f"resume {slug}", f"{cid} is not a clause of {bid}")
                if bid not in bullets:
                    add("FAIL", f"resume {slug}", f"unknown bullet {bid}")
                    continue
                if bullets[bid][0] != pid:
                    add("FAIL", f"resume {slug}", f"bullet {bid} belongs to {bullets[bid][0]}, not {pid}")
        for msg in conflicts(rec, spec):
            add("FAIL", f"resume {slug}", msg)
    # Skill lines are words, not facts: warn on a term no LinkedIn section names.
    li_rendered = render_linkedin(rec)
    li_text = li_rendered.lower()
    for term in rec.profile.get("linkedin", {}).get("hide", []) or []:
        if term.lower() in li_text:
            add("FAIL", f"linkedin hide {term}", "still on LinkedIn; add a `linkedin: replace:` entry for it")
    lines = rec.profile.get("resume", {}).get("skill_lines", {})
    absent = {}
    for slug, spec in rec.specs.items():
        for key in spec.get("skills", []) or []:
            body = lines.get(key, key).split(":", 1)[-1]
            for term in (t.strip(" ()") for t in re.split(r";|,| and |\(", body)):
                if term and term.lower() not in li_text:
                    absent.setdefault(term, []).append(slug)
    for term, slugs in absent.items():
        add("WARN", f"skill term {term}", f"on {', '.join(sorted(set(slugs)))} but not on LinkedIn")
        if isinstance(spec.get("summary"), str):
            claim_checks(f"resume {slug} summary", spec["summary"], [])

    # The scout looks for every title the owner keeps a base resume for.
    targets = rec.ws / "state/targets.yaml"
    if targets.exists():
        t = yaml.safe_load(targets.read_text(encoding="utf-8")) or {}
        include = [s.lower() for s in t.get("title_include", []) or []]
        for slug, spec in rec.specs.items():
            title = spec.get("title", "").lower()
            if not any(re.search(rf"\b{re.escape(w)}\b", title) for w in include):
                add("WARN", "targets.yaml", f"title_include matches no part of the {spec.get('title')} resume's title")
    return issues


# ---------------------------------------------------------------- import


def _month(text: str) -> str | None:
    m = MON_YEAR.search(text)
    return f"{m.group(2)}-{MONTHS.index(m.group(1)) + 1:02d}" if m else None


def _role_for(facts: dict, start: str | None) -> str | None:
    """The bank role whose span holds this start month."""
    for role in facts.get("roles", []) or []:
        lo, hi = str(role.get("start")), str(role.get("end") or "9999")
        hi = "9999" if hi == "present" else hi
        if start and lo <= start <= hi:
            return role["id"]
    return None


def _sections(text: str, level: str) -> list[tuple[str, str]]:
    """(heading, body) for each heading of exactly this level."""
    parts = re.split(rf"^{level} (.+)$", text, flags=re.M)
    return [(parts[i].strip(), parts[i + 1]) for i in range(1, len(parts), 2)]


def _kv(body: str) -> dict:
    return {m.group(1): m.group(2) for m in re.finditer(r"^- ([^:\n]+): (.*)$", body, flags=re.M)}


def _paras(body: str) -> list[str]:
    return [p.strip("\n") for p in re.split(r"\n\s*\n", body.strip("\n")) if p.strip()]


def _figures(text: str) -> set:
    return {m.group(0).strip() for m in FIGURE.finditer(text)}


def link_facts(text: str, facts: list) -> list:
    """Facts of the role whose figures the text uses; a first guess the owner's review confirms."""
    figs = _figures(text)
    if not figs:
        return []
    return [f["id"] for f in facts if figs & _figures(f.get("text", ""))]


LINKEDIN = {"name": "linkedin", "via": "profile-sync", "copy": "profile/linkedin.live.md"}


def linkedin_source(ws: Path, answers: dict | None = None) -> list[str]:
    """After `workspace onboard` (layout `onboard.after`): the owner's LinkedIn profile (facts' person.linkedin) is the
    workspace's primary knowledge source, read in their Chrome by Profile sync into profile/linkedin.live.md."""
    ws = Path(ws)
    facts = ws / "facts/facts.yaml"
    person = ((yaml.safe_load(facts.read_text()) or {}).get("person") or {}) if facts.is_file() else {}
    url = str(person.get("linkedin") or "").strip()
    kdir = ws / "knowledge"
    if not url or any(s.get("name") == LINKEDIN["name"] for s in knowledge.load(kdir)):
        return []
    url = url if url.startswith("http") else "https://www." + url.removeprefix("www.").lstrip("/")
    knowledge.declare(ws, kdir, url.rstrip("/") + "/", name=LINKEDIN["name"], kind="web", via=LINKEDIN["via"],
                      copy=LINKEDIN["copy"], first=True)
    return ["declared the LinkedIn profile as the workspace's primary knowledge source"]


def onboarded(ws: Path, answers: dict) -> list[str]:
    """After `workspace onboard` (layout `onboard.after`): file the resume onboarding started from under context/, so
    the workspace's top holds only its map and folders, then build record/ from the base resume onboarding wrote, once,
    in a workspace that has no record yet."""
    ws, out = Path(ws), []
    start = ((answers or {}).get("resume") or {}).get("file")
    if start and "/" not in str(start) and (ws / start).is_file():
        (ws / "context").mkdir(exist_ok=True)
        (ws / start).rename(ws / "context" / start)
        out.append(f"filed the starting resume as context/{start}")
    if (ws / "record/history.yaml").exists() or not list((ws / "resumes/base").glob("*.md")):
        return out
    done = import_record(ws)
    return [*out, f"built record/ from the base resume: {json.dumps(done, sort_keys=True)}"]


def import_record(ws: Path) -> dict:
    """Build record/ from the workspace's profile/linkedin.md and resumes/base/*.md."""
    ws = Path(ws)
    facts = yaml.safe_load((ws / "facts/facts.yaml").read_text(encoding="utf-8")) or {}
    roles = {r["id"]: r for r in facts.get("roles", []) or []}
    text = (ws / "profile/linkedin.md").read_text(encoding="utf-8")
    top = dict(_sections(text, "##"))
    li: dict = {}
    m = re.search(r"^# LinkedIn profile: (.+)$", text, flags=re.M)
    li["url"] = m.group(1).strip() if m else ""
    m = re.search(r"^Last matched to the live profile: (.+)$", text, flags=re.M)
    li["last_matched"] = m.group(1).strip() if m else "never"
    li["top_card"] = _kv(top.get("Top card", ""))
    li["contact"] = _kv(top.get("Contact info", ""))
    narratives = {"about": ({"id": "about", "facts": [], "status": "approved"}, top.get("About", "").strip("\n"))}

    featured = top.get("Featured", "")
    head, *_ = re.split(r"^### ", featured, maxsplit=1, flags=re.M)
    li["featured_note"] = head.strip("\n")
    li["featured"] = []
    for i, (heading, body) in enumerate(_sections(featured, "###"), 1):
        nid = f"featured-{i}"
        li["featured"].append({"heading": heading, "narrative": nid})
        narratives[nid] = ({"id": nid, "title": heading, "facts": [], "status": "approved"}, body.strip("\n"))

    positions: dict[str, dict] = {}
    order: list[str] = []
    bullet_ids: dict[tuple, str] = {}

    def pos_for(pid):
        if pid not in positions:
            positions[pid] = {"id": pid, "bullets": []}
            order.append(pid)
        return positions[pid]

    def bullet(pid, text):
        key = (pid, text)
        if key not in bullet_ids:
            p = pos_for(pid)
            bid = f"{pid}-{len(p['bullets']) + 1}"
            bullet_ids[key] = bid
            p["bullets"].append({"id": bid, "facts": link_facts(text, roles.get(pid, {}).get("facts", []) or []),
                                 "text": text})
        return bullet_ids[key]

    def entry(heading, body):
        fields = _kv(body)
        pid = _role_for(facts, _month(fields.get("Dates", "")))
        rest = re.sub(r"^- [^:\n]+: .*\n?", "", body, flags=re.M)
        intro, bl = [], []
        for para in _paras(rest):
            if para == "(no description)":
                continue
            lines = para.splitlines()
            if all(l.startswith("• ") for l in lines):
                bl.extend(l[2:] for l in lines)
            else:
                intro.append(para)
        e = {"heading": heading, "fields": fields}
        if intro:
            e["intro"] = intro
            e["facts"] = link_facts("\n".join(intro), roles.get(pid, {}).get("facts", []) or [])
        e["bullets"] = [bullet(pid, t) for t in bl]
        return pid, e

    exp = top.get("Experience", "")
    for heading, body in _sections(exp, "###"):
        subs = _sections(body, "####")
        if subs:
            for sh, sb in subs:
                pid, e = entry(sh, sb)
                p = pos_for(pid)
                p["linkedin_group"] = heading
                p.setdefault("linkedin", []).append(e)
        else:
            pid, e = entry(heading, body)
            pos_for(pid).setdefault("linkedin", []).append(e)

    edu = [{"school": h, "fields": _kv(b)} for h, b in _sections(top.get("Education", ""), "###")]
    li["education"] = edu
    li["publications"] = [l[2:] for l in top.get("Publications", "").splitlines() if l.startswith("- ")]
    skills_key = next((k for k in top if k.startswith("Skills")), None)
    skills_body = [l for l in (top.get(skills_key, "") if skills_key else "").splitlines()
                   if l.strip() and l.strip() not in SKILLS_NOTES]
    li["skills"] = [s.strip() for s in ", ".join(skills_body).split(",") if s.strip()]
    li["recommendations"] = [l[2:] for l in top.get("Recommendations", "").splitlines() if l.startswith("- ")]
    li["causes"] = top.get("Causes", "").strip()
    only = next((k for k in top if k.startswith("LinkedIn-only facts")), None)
    if only:
        li["linkedin_only"] = top[only].strip("\n")

    # resumes: each base is the shared header lines and bullets of each position, a summary,
    # skill lines and trailing sections
    resume: dict = {"skill_lines": {}, "sections": {}}
    specs = {}
    for path in sorted((ws / "resumes/base").glob("*.md")):
        lines = path.read_text(encoding="utf-8").splitlines()
        resume.setdefault("name", lines[0])
        resume.setdefault("contact", lines[2])
        spec = {"title": lines[1], "summary": "", "positions": {}, "skills": [], "sections": []}
        blocks: dict[str, list[list[str]]] = {}
        section = None
        for line in lines[3:]:
            s = line.strip()
            if s and re.fullmatch(r"[A-Z][A-Z &/,]+", s):
                section = s
                blocks.setdefault(section, [[]])
                if section not in ("SUMMARY", "EXPERIENCE", "SKILLS"):
                    spec["sections"].append(section)
                continue
            if section is None:
                continue
            if s:
                blocks[section][-1].append(s)
            elif blocks[section][-1]:
                blocks[section].append([])
        spec["summary"] = " ".join(" ".join(b) for b in blocks.get("SUMMARY", []) if b)
        for block in blocks.get("EXPERIENCE", []):
            if not block:
                continue
            head = [l for l in block if not l.startswith("- ")]
            pid = _role_for(facts, _month(head[0]))
            pos = pos_for(pid)
            if "resume" not in pos:
                pos["resume"] = {"lines": head}
            elif pos["resume"]["lines"] != head:
                spec.setdefault("headers", {})[pid] = head
            spec["positions"][pid] = [bullet(pid, l[2:]) for l in block if l.startswith("- ")]
        for s in (l for b in blocks.get("SKILLS", []) for l in b):
            label = s.split(":", 1)[0]
            key = label if resume["skill_lines"].get(label, s) == s else f"{label}@{path.stem}"
            resume["skill_lines"][key] = s
            spec["skills"].append(key)
        for name in spec["sections"]:
            body = [l for b in blocks[name] for l in b]
            if resume["sections"].setdefault(name, body) != body:
                spec.setdefault("section_text", {})[name] = body
        specs[path.stem] = spec

    every = [f for r in roles.values() for f in r.get("facts", []) or []]
    for meta, body in narratives.values():
        meta["facts"] = link_facts(body, every)

    rec_dir = ws / "record"
    (rec_dir / "narratives").mkdir(parents=True, exist_ok=True)
    (rec_dir / "resumes").mkdir(exist_ok=True)
    (rec_dir / "profile.yaml").write_text(dump({"linkedin": li, "resume": resume}), encoding="utf-8")
    hist = [positions[p] for p in order]
    (rec_dir / "history.yaml").write_text(dump({"positions": hist}), encoding="utf-8")
    for nid, (meta, body) in narratives.items():
        write_md(rec_dir / "narratives" / f"{nid}.md", meta, body)
    for slug, spec in specs.items():
        (rec_dir / "resumes" / f"{slug}.yaml").write_text(dump(spec), encoding="utf-8")
    upgrade(ws)
    rec = Record(ws)
    stamp(rec, all_=True)
    return {"positions": len(hist), "bullets": sum(len(p["bullets"]) for p in hist),
            "narratives": len(narratives), "resumes": len(specs), "skills": len(li["skills"])}


# ---------------------------------------------------------------- stamp, regen


def stamp(rec: Record, ids=(), all_=False) -> list:
    """Write the current basis onto bullets and narratives (all, or the named ids)."""
    done = []
    data = yaml.safe_load((rec.dir / "history.yaml").read_text(encoding="utf-8")) or {}
    for pos in data.get("positions", []):
        for b in pos.get("bullets", []) or []:
            if (all_ or b["id"] in ids) and b.get("facts"):
                b["basis"] = rec.basis(b["facts"])
                done.append(b["id"])
            for c in b.get("clauses", []) or []:
                if (all_ or c["id"] in ids) and c.get("facts"):
                    c["basis"] = rec.basis(c["facts"])
                    done.append(c["id"])
    (rec.dir / "history.yaml").write_text(dump(data), encoding="utf-8")
    path = rec.dir / "summaries.yaml"
    if path.exists():
        lib = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for sent in lib.get("sentences", []) or []:
            if (all_ or sent["id"] in ids) and sent.get("facts"):
                sent["basis"] = rec.basis(sent["facts"])
                done.append(sent["id"])
        path.write_text(dump(lib), encoding="utf-8")
    for nid, n in rec.narratives.items():
        if (all_ or nid in ids) and n["meta"].get("facts"):
            n["meta"]["basis"] = rec.basis(n["meta"]["facts"])
            write_md(n["path"], n["meta"], n["body"])
            done.append(nid)
    return done


def pending(rec: Record) -> dict:
    """output -> rendered text, for each output that differs from its file."""
    out = {}
    for rel, text in outputs(rec).items():
        p = rec.ws / rel
        if not p.exists() or p.read_text(encoding="utf-8") != text:
            out[rel] = text
    return out


def skills_unordered(text: str) -> str:
    """The profile text with its Skills section reduced to the sorted names, so that LinkedIn's
    order (new skills first) and the record's never count as a difference."""
    def norm(m):
        lines = [l.strip() for l in m.group(2).splitlines() if l.strip() and l.strip() not in SKILLS_NOTES]
        names = sorted({n.strip() for n in ", ".join(lines).split(",") if n.strip()}, key=str.casefold)
        return m.group(1) + ", ".join(names) + "\n"
    return SKILLS_SECTION.sub(norm, text)


def linkedin_pending(rec: Record) -> bool:
    """Whether linkedin.md holds edits linkedin.live.md lacks, skills compared as a set."""
    live, md = rec.ws / "profile/linkedin.live.md", rec.ws / "profile/linkedin.md"
    if not live.exists() or not md.exists():
        return False
    return skills_unordered(live.read_text(encoding="utf-8")) != skills_unordered(md.read_text(encoding="utf-8"))


def regen(rec: Record, crew: Path, pdf: bool = False) -> list[str]:
    report = []
    changed = pending(rec)
    for rel, text in changed.items():
        (rec.ws / rel).write_text(text, encoding="utf-8")
        report.append(f"wrote {rel}")
    if pdf:
        workdir = rec.ws
        prefix = rec.profile.get("resume", {}).get("name", "").title().replace(" ", "_")
        for slug, spec in rec.specs.items():
            md = rec.ws / f"resumes/base/{slug}.md"
            out = workdir / "resumes/base" / f"{prefix}_{spec['title'].replace(' ', '_')}_Resume.pdf"
            if (f"resumes/base/{slug}.md" not in changed and out.exists()
                    and out.stat().st_mtime >= md.stat().st_mtime):
                continue
            out.parent.mkdir(exist_ok=True)
            tools = crew / "src/employmentcrew/tools"
            subprocess.run([sys.executable, tools / "build_resume.py", md, "-o", out], check=True,
                           capture_output=True)
            r = subprocess.run([sys.executable, tools / "ats_check.py", out, md], capture_output=True, text=True)
            fails = [l for l in r.stdout.splitlines() if l.startswith("FAIL")]
            report.append(f"built {out.name}: " + ("; ".join(fails) if fails else "all gates pass"))
    if linkedin_pending(rec):
        report.append("LinkedIn has pending edits: diff -u profile/linkedin.live.md profile/linkedin.md")
    return report


SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")
HEADING = re.compile(r"[A-Z][A-Z &/,]+")


def contained(rec: Record, text: str) -> list[str]:
    """Lines of a resume (name, title and contact aside) that the record doesn't hold."""
    bullets = [b for _, b in rec.bullets().values()]
    sentences = {s["text"].strip() for s in rec.summaries.values()}
    for spec in rec.specs.values():
        if isinstance(spec.get("summary"), str):
            sentences.update(SENTENCE.split(spec["summary"].strip()))
    rp = rec.profile.get("resume", {})
    lines_ok = set(rp.get("skill_lines", {}).values())
    lines_ok.update(l for v in (rp.get("sections") or {}).values() for l in v)
    for pos in rec.history:
        lines_ok.update((pos.get("resume") or {}).get("lines", []))
    for spec in rec.specs.values():
        lines_ok.update(l for v in (spec.get("headers") or {}).values() for l in v)
        lines_ok.update(l for v in (spec.get("section_text") or {}).values() for l in v)
    out, section = [], None
    for line in text.splitlines()[3:]:
        s = line.strip()
        if not s:
            continue
        if HEADING.fullmatch(s):
            section = s
            continue
        if section == "SUMMARY":
            out.extend(f"summary: {x}" for x in SENTENCE.split(s) if x not in sentences)
        elif s.startswith("- ") and section == "EXPERIENCE":
            if not any(chained(b, s[2:]) for b in bullets):
                out.append(f"bullet: {s[2:]}")
        elif s not in lines_ok:
            out.append(f"line: {s}")
    return out


def linkedin_facts(rec: Record) -> set:
    """Every fact id some LinkedIn section tells."""
    bullets, out = rec.bullets(), set()
    for pos in rec.history:
        for e in pos.get("linkedin", []) or []:
            out.update(e.get("facts") or [])
            for bid, cids in map(choice, e.get("bullets", []) or []):
                out.update(chosen_facts(bullets.get(bid, (None, {}))[1], cids))
    for item in rec.profile.get("linkedin", {}).get("featured", []) or []:
        out.update(rec.narratives.get(item["narrative"], {}).get("meta", {}).get("facts") or [])
    if "about" in rec.narratives:
        out.update(rec.narratives["about"]["meta"].get("facts") or [])
    return out


def _beyond(rec: Record, spec: dict) -> list[tuple[str, list[str]]]:
    """(id, facts LinkedIn doesn't tell) for each summary sentence, bullet and chained clause a spec
    chooses. A clause is checked on its own facts and by its own id. These are resume-only lines:
    allowed, and noted."""
    spec, bullets, told = resolve(rec, spec), rec.bullets(), linkedin_facts(rec)
    out = []

    def add(item_id, fact_ids):
        missing = [f for f in fact_ids or [] if f not in told]
        if missing:
            out.append((item_id, missing))

    summary = spec.get("summary")
    if not isinstance(summary, str):
        for sid in summary or []:
            add(sid, rec.summaries.get(sid, {}).get("facts"))
    for ids in (spec.get("positions") or {}).values():
        for bid, cids in map(choice, ids or []):
            bullet = bullets.get(bid, (None, {}))[1]
            add(bid, bullet.get("facts"))
            by_id = {c["id"]: c for c in bullet.get("clauses", []) or []}
            for cid in cids:
                add(cid, by_id.get(cid, {}).get("facts"))
    return out


def beyond_linkedin(rec: Record, spec: dict) -> list[str]:
    """Summary sentences, bullets and clauses a spec chooses whose facts LinkedIn doesn't tell."""
    return [f"{bid}: {', '.join(missing)}" for bid, missing in _beyond(rec, spec)]


# ---------------------------------------------------------------- LinkedIn conflicts
#
# The resume never conflicts with LinkedIn. It may tell what LinkedIn leaves out, but an ATS or a
# recruiter cross-checks the work history, so every position the resume shows must appear on
# LinkedIn under the same employer, title and dates, and a figure both cite from one fact must
# read the same on both. Formatting is normalized first ("Mar 2021" and "2021-03", "SVP" and
# "Senior Vice President"), so only a real difference fails.

ABBREV = {"svp": "senior vice president", "evp": "executive vice president", "avp": "assistant vice president",
          "vp": "vice president", "sr": "senior", "jr": "junior", "mgr": "manager",
          "ceo": "chief executive officer", "cto": "chief technology officer", "cpo": "chief product officer",
          "coo": "chief operating officer", "cfo": "chief financial officer", "cio": "chief information officer",
          "cro": "chief revenue officer", "cmo": "chief marketing officer", "ciso": "chief information security officer"}
SUFFIXES = {"inc", "llc", "ltd", "corp", "corporation", "co", "company", "gmbh", "plc", "limited"}
MONTH_NAMES = {m.lower(): i for i, m in enumerate(MONTHS, 1)} | {
    m.lower(): i for i, m in enumerate("January February March April May June July August September "
                                         "October November December".split(), 1)} | {"sept": 9}
SPAN_SPLIT = re.compile(r"\s+(?:-|–|—|to)\s+|\s*[–—]\s*")
TITLE_SPLIT = re.compile(r"\s+/\s+|\s*→\s*|\s+->\s+")
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _when(text: str):
    """A date as (year, month or 0), "present", or None: Mar 2021, March 2021, 2021-03, 03/2021, 2021."""
    t = text.strip().strip(".").lower()
    if t in ("present", "current", "now", "today"):
        return "present"
    m = re.fullmatch(r"([a-z]+)\.?\s+(\d{4})", t)
    if m and m.group(1) in MONTH_NAMES:
        return int(m.group(2)), MONTH_NAMES[m.group(1)]
    m = re.fullmatch(r"(\d{4})-(\d{1,2})(?:-\d{1,2})?", t)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.fullmatch(r"(\d{1,2})/(\d{4})", t)
    if m:
        return int(m.group(2)), int(m.group(1))
    m = re.fullmatch(r"(\d{4})", t)
    return (int(m.group(1)), 0) if m else None


def _span(text: str):
    """(start, end) of a date range, or None when the text isn't one. LinkedIn's " · 6 yrs" goes."""
    parts = SPAN_SPLIT.split(text.split("·")[0].strip())
    if len(parts) != 2:
        return None
    start, end = _when(parts[0]), _when(parts[1])
    return (start, end) if start and start != "present" and end else None


def _same_when(a, b) -> bool:
    if a == "present" or b == "present":
        return a == b
    return a[0] == b[0] and (not a[1] or not b[1] or a[1] == b[1])


def _shown(when) -> str:
    if when == "present":
        return "Present"
    return f"{MONTHS[when[1] - 1]} {when[0]}" if when[1] else str(when[0])


def _order(when):
    return (9999, 12) if when == "present" else when


def _words(text: str) -> str:
    t = re.sub(r"[^\w\s]", " ", text.lower().replace("&", " and "))
    return " ".join(ABBREV.get(w, w) for w in t.split())


def _title_forms(title: str) -> set:
    """A title, its parenthesized short form and the title without it, each normalized:
    "Field Chief Technology Officer (Field CTO)" reads as "Field CTO" too."""
    forms = {title, re.sub(r"\s*\([^)]*\)", "", title)} | set(re.findall(r"\(([^)]*)\)", title))
    return {_words(f) for f in forms if f.strip()}


def _employer(name: str) -> str:
    words = [w for w in re.sub(r"[^\w\s]", " ", name.lower().replace("&", " and ")).split()]
    while len(words) > 1 and words[-1] in SUFFIXES:
        words.pop()
    return "".join(words)


def _resume_header(line: str):
    """(title, employer, span) of a resume position line "Title | Employer | Place | Mar 2019 - Present"."""
    fields = [f.strip() for f in line.split(" | ")]
    if len(fields) < 3:
        return None
    span = _span(fields[-1])
    return (fields[0], fields[1], span) if span else None


def linkedin_positions(rec: Record) -> dict:
    """position id -> [(title, employer, span)] as LinkedIn's experience section shows it."""
    li = rec.profile.get("linkedin", {})
    out = {}
    for pos in rec.history:
        group = re.sub(r"\s*\([^)]*\)", "", mask_linkedin(pos.get("linkedin_group") or "", li)).strip()
        rows = []
        for e in pos.get("linkedin", []) or []:
            head = mask_linkedin(e.get("heading", ""), li)
            title, _, employer = (x.strip() for x in head.partition(" | "))
            rows.append((title, employer or group, _span(str((e.get("fields") or {}).get("Dates", "")))))
        out[pos["id"]] = rows
    return out


def _resume_lines(rec: Record, spec: dict) -> list[tuple[str, str, list]]:
    """(id, text, facts) for each summary sentence and position line the spec renders."""
    bullets, out = rec.bullets(), []
    summary = spec.get("summary")
    if not isinstance(summary, str):
        for sid in summary or []:
            s = rec.summaries.get(sid)
            if s:
                out.append((sid, s["text"], s.get("facts") or []))
    for ids in (spec.get("positions") or {}).values():
        for bid, cids in map(choice, ids or []):
            if bid in bullets:
                b = bullets[bid][1]
                out.append(("+".join([bid, *cids]), bullet_text(b, cids), chosen_facts(b, cids)))
    return out


def _linkedin_lines(rec: Record) -> list[tuple[str, str, list]]:
    """(where, text, facts) for each LinkedIn line that cites facts, as LinkedIn shows it."""
    li, bullets, out = rec.profile.get("linkedin", {}), rec.bullets(), []
    for pos in rec.history:
        for e in pos.get("linkedin", []) or []:
            where = f"LinkedIn {mask_linkedin(e.get('heading', ''), li)}"
            if e.get("intro"):
                out.append((where, mask_linkedin("\n".join(e["intro"]), li), e.get("facts") or []))
            for bid, cids in map(choice, e.get("bullets", []) or []):
                if bid in bullets:
                    b = bullets[bid][1]
                    out.append((where, mask_linkedin(bullet_text(b, cids), li), chosen_facts(b, cids)))
    names = [("About", "about")] + [(f"Featured {i['heading']}", i["narrative"]) for i in li.get("featured", []) or []]
    for where, nid in names:
        n = rec.narratives.get(nid)
        if n:
            out.append((f"LinkedIn {where}", mask_linkedin(n["body"], li), n["meta"].get("facts") or []))
    return out


def _figures_for(text: str, number: str) -> set:
    """The figures in a text whose number is this one, whitespace dropped: "$20MM" for "20"."""
    return {re.sub(r"\s+", "", f) for f in _figures(text)
            if (m := NUMBER.search(f)) and m.group(0).replace(",", "") == number}


def conflicts(rec: Record, spec: dict) -> list[str]:
    """Where a resume spec (base or tailored) contradicts LinkedIn: a position LinkedIn doesn't
    list; an employer, title or date range that differs from LinkedIn's; the target title shown as
    a past job title; a figure from one fact that the resume and LinkedIn write differently."""
    spec = resolve(rec, spec)
    out, on_li = [], linkedin_positions(rec)
    headline = str(spec.get("title", ""))
    if _resume_header(headline):
        out.append(f"the headline '{headline}' reads as a past position (title | employer | dates)")
    chosen = spec.get("positions") or {}
    for pos in rec.history:
        pid = pos["id"]
        if pid not in chosen:
            continue
        rows = on_li.get(pid) or []
        lines = (spec.get("headers") or {}).get(pid) or (pos.get("resume") or {}).get("lines", [])
        heads = [h for h in map(_resume_header, lines) if h]
        if not rows:
            shown = heads[0][1] if heads else pid
            out.append(f"position {pid} ({shown}) is on the resume but LinkedIn doesn't list it")
            continue
        aliases = {_employer(a) for a in pos.get("employer_aliases") or []}
        li_employers = {_employer(r[1]) for r in rows} | aliases
        for title, employer, span in heads:
            if _employer(employer) not in li_employers:
                out.append(f"position {pid}: the resume names the employer '{employer}', LinkedIn "
                           f"'{rows[0][1]}'")
            li_titles = " / ".join(dict.fromkeys(r[0] for r in rows))
            matched = []
            for piece in TITLE_SPLIT.split(title):
                hit = [r for r in rows if _title_forms(piece) & _title_forms(r[0])]
                if not hit:
                    target = (" (the target title, shown as a past job title)"
                              if _title_forms(piece) & _title_forms(headline) else "")
                    out.append(f"position {pid}: the resume's title '{piece}'{target} is not LinkedIn's "
                               f"'{li_titles}'")
                matched += hit
            spans = [r[2] for r in (matched or rows) if r[2]]
            whole = [r[2] for r in rows if r[2]]
            if not whole:
                continue
            ok = False
            for group in (spans, whole):
                if group:
                    lo = min((s[0] for s in group), key=_order)
                    hi = max((s[1] for s in group), key=_order)
                    ok = ok or (_same_when(span[0], lo) and _same_when(span[1], hi))
            if not ok:
                group = spans or whole
                lo = min((s[0] for s in group), key=_order)
                hi = max((s[1] for s in group), key=_order)
                out.append(f"position {pid}: the resume's dates {_shown(span[0])} - {_shown(span[1])} are not "
                           f"LinkedIn's {_shown(lo)} - {_shown(hi)}")
    # Figures: only where a resume line and a LinkedIn line cite the same fact, and only for a
    # number that fact's bank text holds.
    idx, seen = rec.fact_index(), set()
    li_lines = _linkedin_lines(rec)
    for rid, rtext, rfacts in _resume_lines(rec, spec):
        for where, ltext, lfacts in li_lines:
            for fid in dict.fromkeys(f for f in rfacts if f in lfacts):
                for number in dict.fromkeys(n.replace(",", "") for n in NUMBER.findall(idx.get(fid, {}).get("text", ""))):
                    r, l = _figures_for(rtext, number), _figures_for(ltext, number)
                    if r and l and r != l:
                        msg = (f"figure for {fid}: the resume's {rid} says {', '.join(sorted(r))}, "
                               f"{where} says {', '.join(sorted(l))}")
                        if msg not in seen:
                            seen.add(msg)
                            out.append(msg)
    return out


def linkedin_gate(rec: Record, spec: dict) -> tuple[list[str], list[str]]:
    """The LinkedIn gate for a resume spec: (conflicts, resume-only lines).

    A conflict with LinkedIn fails (`conflicts`). A summary sentence, bullet or clause whose facts
    LinkedIn doesn't tell is resume-only: it passes and is noted, with no approval needed. Older
    resume.yaml files may still carry `linkedin_exceptions:`; it is read and ignored."""
    return conflicts(rec, spec), [f"resume-only: {line}" for line in beyond_linkedin(rec, spec)]


def tailor(rec: Record, folder: Path) -> Path:
    """Render an application's resume.yaml to resume.md beside it."""
    folder = Path(folder)
    spec = yaml.safe_load((folder / "resume.yaml").read_text(encoding="utf-8")) or {}
    out = folder / "resume.md"
    out.write_text(render_resume(rec, spec.get("base", ""), spec), encoding="utf-8")
    return out


def upgrade(ws: Path) -> list[str]:
    """Bring a record to the current layout. Idempotent."""
    ws = Path(ws)
    rec_dir, done = ws / "record", []
    # 1. resume summaries become sentence ids in summaries.yaml
    path = rec_dir / "summaries.yaml"
    lib = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}) if path.exists() else {}
    sentences = lib.setdefault("sentences", [])
    by_text = {s["text"]: s["id"] for s in sentences}
    for p in sorted((rec_dir / "resumes").glob("*.yaml")):
        spec = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        if not isinstance(spec.get("summary"), str):
            continue
        ids = []
        for sent in SENTENCE.split(spec["summary"].strip()):
            if sent not in by_text:
                sid = f"summary-{len(sentences) + 1}"
                sentences.append({"id": sid, "facts": [], "text": sent})
                by_text[sent] = sid
            ids.append(by_text[sent])
        spec["summary"] = ids
        p.write_text(dump(spec), encoding="utf-8")
        done.append(f"summary of {p.stem} -> {len(ids)} sentences")
    if sentences:
        path.write_text(dump(lib), encoding="utf-8")
    # 2. cover-letter snippets move from letters/base/cover-letter.md to letters.yaml
    letter = ws / "letters/base/cover-letter.md"
    lpath = rec_dir / "letters.yaml"
    if letter.exists() and not lpath.exists():
        text = letter.read_text(encoding="utf-8")
        snips = re.findall(r"^<!-- ([^>]+?) -->(\S.*)$", text, flags=re.M)
        if snips:
            phrases = [{"id": slug_id(label), "use": label, "facts": [], "text": t.strip()} for label, t in snips]
            lpath.write_text(dump({"phrases": phrases}), encoding="utf-8")
            text = re.sub(r"^<!-- [^>]+? -->\S.*\n", "", text, flags=re.M)
            if "{{snippet}}" not in text:
                text = re.sub(r"^\{\{fit\}\}$", "{{snippet}}\n{{fit}}", text, count=1, flags=re.M)
            letter.write_text(text, encoding="utf-8")
            done.append(f"{len(phrases)} letter phrases -> record/letters.yaml")
    return done


def slug_id(label: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="employmentcrew.tools.record", description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["import", "check", "render", "regen", "stamp", "tailor", "contained", "upgrade"])
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--ws", type=Path, help="the workspace or any path in it (default: the current directory)")
    ap.add_argument("--all", action="store_true", help="stamp: every bullet and narrative")
    ap.add_argument("--pdf", action="store_true", help="regen: rebuild and check the resume PDFs")
    ap.add_argument("--force", action="store_true", help="import: replace an existing record/")
    a = ap.parse_args(argv)
    a.ws = root_of(a.ws)
    if a.command == "import":
        if (a.ws / "record/history.yaml").exists() and not a.force:
            print("record/ already exists; pass --force to rebuild it from the outputs", file=sys.stderr)
            return 1
        print(json.dumps(import_record(a.ws)))
        return 0
    if a.command == "upgrade":
        for line in upgrade(a.ws) or ["already current"]:
            print(line)
        return 0
    rec = Record(a.ws)
    if a.command == "tailor":
        print(tailor(rec, Path(a.ids[0])))
        lines = contained(rec, (Path(a.ids[0]) / "resume.md").read_text(encoding="utf-8"))
        spec = yaml.safe_load((Path(a.ids[0]) / "resume.yaml").read_text(encoding="utf-8")) or {}
        conflict, resume_only = linkedin_gate(rec, spec)
        for line in lines:
            print(f"FAIL  not in the record: {line}")
        for line in conflict:
            print(f"FAIL  conflicts with LinkedIn: {line}")
        for line in resume_only:
            print(f"note  {line}")
        return 1 if lines or conflict else 0
    if a.command == "contained":
        lines = contained(rec, Path(a.ids[0]).read_text(encoding="utf-8"))
        for line in lines:
            print(line)
        print(f"{len(lines)} lines the record doesn't hold")
        return 1 if lines else 0
    if a.command == "check":
        issues = check(rec)
        for level, where, msg in issues:
            print(f"{level:5} {where}: {msg}")
        print(f"{sum(1 for i in issues if i[0] == 'FAIL')} FAIL, {sum(1 for i in issues if i[0] == 'STALE')} STALE, "
              f"{sum(1 for i in issues if i[0] == 'WARN')} WARN")
        return 1 if any(i[0] == "FAIL" for i in issues) else 0
    if a.command == "render":
        diffs = pending(rec)
        for rel in outputs(rec):
            print(f"{'differs' if rel in diffs else 'same   '} {rel}")
        return 0
    if a.command == "regen":
        crew = Path(__file__).resolve().parents[3]
        for line in regen(rec, crew, pdf=a.pdf) or ["nothing to regenerate"]:
            print(line)
        return 0
    if a.command == "stamp":
        print("stamped: " + ", ".join(stamp(rec, a.ids, a.all)))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
