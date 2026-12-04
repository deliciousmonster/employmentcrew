#!/usr/bin/env python3
"""Find, start or migrate the folder a run of /employ works in.

Usage: uv run --project <crew> python <crew>/src/employmentcrew/tools/workspace.py resolve|init|migrate [<path>] [--apply]

The workspace is a folder given to one owner's job search: <path>, or the current directory
without one (a file, or any folder inside a workspace, means the workspace that holds it).
Everything the crew reads and writes for that owner lives in it, in the layout config/layout.yaml
declares, with AGENTS.md at its root mapping each folder. The crew repository holds none of it.

resolve prints JSON: workdir and ws (both the workspace root), exists (it has a fact bank), legacy
(it is still in the older agents/employ/ layout), owner, file_prefix, target_title, base_resume,
vcs (workspace.yaml's kind, commit and push), voice_directive (workspace.yaml's path to the owner's
own voice directive, or None), and resumes (resume-like files at its top, for
onboarding). init copies templates/workspace/ in without overwriting anything (and, into a folder with
no fact bank yet, crewkit's SDLC deliverables), renders the map into AGENTS.md, then prints the same. migrate prints the moves that bring an agents/employ/ workspace
(and the dated application folders beside it) into the layout; with --apply it makes them, rewrites
the log's folder and pdf paths, and writes the moves to archive/migration-<date>.json so they can be
undone.
"""
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

import yaml
from crewkit import workspace
from crewkit.sdlc import DELIVERABLES, SDLC_MAP

ROOT = Path(__file__).resolve().parents[3]
TEMPLATE = ROOT / "templates" / "workspace"
LAYOUT = yaml.safe_load((Path(__file__).resolve().parents[1] / "config" / "layout.yaml").read_text())
RESUME_TYPES = {".pdf", ".docx", ".doc", ".md", ".txt", ".rtf"}
NOT_RESUMES = {"AGENTS.md", "CLAUDE.md", "README.md", *DELIVERABLES}  # the SDLC deliverables sit at the root too

# The layout's paths, relative to the workspace root, by the names layout.yaml gives them.
PATHS = {k: Path(v) for k, v in LAYOUT["paths"].items()}
AGENTS, FACTS, TARGETS, STATE, SETTINGS, VOICE = (PATHS[k] for k in ("agents", "facts", "targets", "state", "settings", "voice"))
LOG, STATUS, SCOUT, APPLICATIONS = (PATHS[k] for k in ("log", "status", "scout", "applications"))
EVIDENCE, BASE, ARCHIVE = PATHS["evidence"], PATHS["base"], PATHS["archive"]
LEGACY = Path(LAYOUT["legacy"]["root"])
MAP_OPEN, MAP_CLOSE = "<!-- map: the crew's config/layout.yaml; rewritten by workspace.py -->", "<!-- /map -->"
# the layout's rows, then crewkit's SDLC deliverables (brief.md, interview.md, requirements.md, design/, development.md)
MAP = LAYOUT["map"] + [{"path": p, "holds": h} for p, h in SDLC_MAP.items()]


def render_map() -> str:
    rows = [f"| `{r['path']}` | {r['holds']} |" for r in MAP]
    return "\n".join([MAP_OPEN, "| Path | What it holds |", "|---|---|", *rows, MAP_CLOSE])


def write_map(ws: Path) -> bool:
    """Rewrite the map between the markers in ws/AGENTS.md; True when it changed."""
    f = Path(ws) / AGENTS
    if not f.exists():
        return False
    text = f.read_text()
    m = re.search(re.escape(MAP_OPEN.split(":")[0]) + r".*?" + re.escape(MAP_CLOSE), text, re.S)
    if not m:
        return False
    new = text[:m.start()] + render_map() + text[m.end():]
    if new != text:
        f.write_text(new)
    return new != text


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def evidence(ws: Path, day: date | None = None) -> Path:
    return Path(ws) / EVIDENCE / f"{day or date.today():%Y-%m-%d}"


def folder_name(day: str, company: str, role: str) -> str:
    """An application folder's name: "<date> <Company> - <Role>", as the posting writes them."""
    return re.sub(r"\s+", " ", f"{day} {company} - {role}".replace("/", "-").replace(":", "")).strip()


def is_root(d: Path) -> bool:
    return (d / FACTS).is_file() or (d / AGENTS).is_file() and "employmentcrew" in (d / AGENTS).read_text(errors="ignore")


def root_of(path=None) -> Path:
    """The workspace root a path names: the nearest folder at or above it in the standard layout,
    the folder above a legacy agents/employ, or the folder itself."""
    p = Path(path).expanduser().resolve() if path else Path.cwd()
    p = p.parent if p.is_file() else p
    for d in [p, *p.parents]:
        if d.name == LEGACY.name and d.parent.name == LEGACY.parent.name:
            return d.parent.parent
        if is_root(d):
            return d
    if not p.is_dir():
        raise NotADirectoryError(p)
    return p


def describe(ws: Path) -> dict:
    ws = Path(ws)
    facts = ws / FACTS
    legacy = (ws / LEGACY / "facts.yaml").is_file()
    info = {"workdir": str(ws), "ws": str(ws), "exists": facts.exists(), "legacy": legacy and not facts.exists(),
            "owner": None, "file_prefix": None, "target_title": None, "base_resume": None,
            "resumes": sorted(p.name for p in ws.iterdir()
                              if p.is_file() and p.suffix.lower() in RESUME_TYPES and not p.name.startswith(".")
                              and p.name not in NOT_RESUMES)}
    info["vcs"] = workspace.policy(ws, ws / SETTINGS.parent)
    info["voice_directive"] = voice_directive(ws)
    if facts.exists():
        bank = workspace.read_yaml(facts)
        name = (bank.get("person") or {}).get("name")
        title = (bank.get("target") or {}).get("title")
        info.update(owner=name, target_title=title,
                    file_prefix=name.replace(" ", "_") if name else None,
                    base_resume=str(ws / BASE / f"{slug(title)}.md") if title else None)
    return info


def limit_terms(bank: dict) -> dict:
    """The fact bank's `limit_terms: {<person key>: [word, ...]}` as a pattern a key, each word whole and
    case as written: what outreach's `limits` gate refuses once `person.<key>` is false."""
    terms = {str(k): [re.escape(str(w).strip()) for w in ([v] if isinstance(v, str) else v or []) if str(w).strip()]
             for k, v in (bank.get("limit_terms") or {}).items()}
    return {k: re.compile(r"\b(" + "|".join(w) + r")\b") for k, w in terms.items() if w}


def voice_directive(ws: Path) -> str | None:
    """workspace.yaml's `voice_directive:`, the owner's own voice directive (a path, `~` kept), or None."""
    value = workspace.read_yaml(Path(ws) / SETTINGS).get("voice_directive")
    return str(value).strip() or None if value else None


def init(ws: Path) -> dict:
    """A new folder gets the template and the SDLC deliverables; an existing one only what the template adds and
    its map, since its deliverables come from `employmentcrew sdlc init`."""
    workspace.init(ws, ws, TEMPLATE, sdlc=not (ws / FACTS).is_file())
    write_map(ws)
    return describe(ws)


# migrate: agents/employ/<name> -> its place in the layout; anything not named goes to archive/.
MOVES = {old: PATHS.get(new, Path(new)) for old, new in LAYOUT["legacy"]["moves"].items()}
DATED = re.compile(r"^(\d{4}-\d{2}-\d{2}) (.+)$")


def plan(ws: Path) -> list:
    """[(src, dst)] relative to ws, in the order they run. Directories that merge are listed file by file."""
    ws, old, moves = Path(ws), Path(ws) / LEGACY, []
    if not old.is_dir():
        return moves
    log = json.loads((old / "applications/log.json").read_text()) if (old / "applications/log.json").exists() else []
    # each working folder's readable name, from the log entry that names it and the PDF it sent
    named, entry = {}, {}
    sent = {p.name for p in ws.iterdir() if p.is_dir() and DATED.match(p.name)}
    for e in log:  # first the sent folder the log's pdf names
        f = str(e.get("folder") or "").removeprefix("applications/").strip("/")
        if not f:
            continue
        entry.setdefault(f, e)
        pdf_dir = str(e.get("pdf") or "").split("/")[0]
        if pdf_dir in sent and pdf_dir not in named.values():
            named.setdefault(f, pdf_dir)
    words = lambda t: set(re.findall(r"[a-z0-9]+", t.lower()))
    work = sorted(q.name for q in (old / "applications").iterdir() if q.is_dir() and q.name != "_scout") \
        if (old / "applications").is_dir() else []
    for f in work:  # then a sent folder of the same date whose name shares most of the slug's words
        if f in named:
            continue
        mine = words(f[11:])
        best = max(((len(mine & words(n[11:])) / max(len(mine), 1), n) for n in sent
                    if n[:10] == f[:10] and n not in named.values()), default=(0, ""))
        if best[0] >= 0.5:
            named[f] = best[1]
        elif f in entry:  # else the name the log gives it
            e = entry[f]
            named[f] = folder_name(str(e.get("date") or f[:10]), e.get("company", ""), e.get("role", ""))

    def walk(src: Path, dst: Path):
        for p in sorted(src.rglob("*")):
            if p.is_file() and p.name != ".DS_Store":
                moves.append((p.relative_to(ws), dst / p.relative_to(src)))

    for p in sorted(old.iterdir()):
        name = p.name
        if name == ".DS_Store":
            continue
        if m := re.match(r"evidence-(\d{4}-\d{2}-\d{2})$", name):
            walk(p, EVIDENCE / m[1])
        elif name == "applications":
            for q in sorted(p.iterdir()):
                if q.name == ".DS_Store":
                    continue
                if q.name == "_scout":
                    walk(q, SCOUT)
                elif q.is_dir():
                    walk(q, APPLICATIONS / named.get(q.name, q.name))
                else:
                    moves.append((q.relative_to(ws), APPLICATIONS / q.name))
        elif name in ("record", "resumes"):
            for q in sorted(p.iterdir()):
                if q.name == ".DS_Store":
                    continue
                dst = ARCHIVE / f"{name}-{q.name}" if q.name.startswith("retired-") else Path(name) / q.name
                walk(q, dst) if q.is_dir() else moves.append((q.relative_to(ws), dst))
        elif name == "Base":
            walk(p, ARCHIVE / "agents-employ-Base")
        elif name == "README.md":
            moves.append((p.relative_to(ws), ARCHIVE / "agents-employ-README.md"))
        elif name in MOVES:
            walk(p, MOVES[name]) if p.is_dir() else moves.append((p.relative_to(ws), MOVES[name]))
        else:  # a draft or copy the layout has no place for
            walk(p, ARCHIVE / name) if p.is_dir() else moves.append((p.relative_to(ws), ARCHIVE / name))
    # the dated folders of sent PDFs at the root join their working folders
    for p in sorted(ws.iterdir()):
        if p.is_dir() and DATED.match(p.name):
            walk(p, APPLICATIONS / p.name)
    if (ws / "Base").is_dir():
        walk(ws / "Base", BASE)
    if (ws / "agents/status.md").exists():
        moves.append((Path("agents/status.md"), STATUS))
    # a later move to the same place wins; the earlier file is kept in the archive
    seen, out = {}, []
    for src, dst in moves:
        if dst in seen or (ws / dst).exists():
            dst = ARCHIVE / "collisions" / dst
        seen[dst] = src
        out.append((src, dst))
    # Base PDFs inside agents/employ were the older build: keep the root Base/ copy as the base
    return out


def migrate(ws: Path, apply: bool = False) -> dict:
    ws = Path(ws)
    moves = plan(ws)
    old_log = ws / LEGACY / "applications/log.json"
    renames = {}
    for src, dst in moves:
        parts = src.parts
        if parts[:3] == ("agents", "employ", "applications") and len(parts) > 4:
            renames[parts[3]] = dst.parts[1]
        elif DATED.match(parts[0]) and len(parts) > 1:
            renames[parts[0]] = dst.parts[1]
    if not apply:
        return {"moves": len(moves), "folders": renames, "sample": [[str(s), str(d)] for s, d in moves[:40]]}
    log = json.loads(old_log.read_text()) if old_log.exists() else []
    for src, dst in moves:
        (ws / dst).parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(ws / src), str(ws / dst))
    for e in log:  # the log names folders and PDFs by their new paths, relative to the root
        f = str(e.get("folder") or "").removeprefix("applications/").strip("/")
        if f in renames:
            e["folder"] = str(APPLICATIONS / renames[f])
        pdf = str(e.get("pdf") or "").removeprefix(str(ws) + "/")
        if pdf and pdf.split("/")[0] in renames:
            e["pdf"] = str(APPLICATIONS / renames[pdf.split("/")[0]] / "/".join(pdf.split("/")[1:]))
    if log:
        (ws / LOG).write_text(json.dumps(log, indent=2, ensure_ascii=False) + "\n")
    empty = {p for p in ws.iterdir() if p.is_dir() and DATED.match(p.name)}
    for d in sorted({ws / s.parent for s, _ in moves} | {ws / "agents", ws / "Base"} | empty, key=lambda d: -len(d.parts)):
        for sub in sorted(d.rglob("*"), key=lambda x: -len(x.parts)) if d.is_dir() else []:
            if sub.name == ".DS_Store":
                sub.unlink()
            elif sub.is_dir() and not any(sub.iterdir()):
                sub.rmdir()
        if d.is_dir() and d != ws and not any(p.name != ".DS_Store" for p in d.iterdir()):
            shutil.rmtree(d)
    written = workspace.init(ws, ws, TEMPLATE)  # AGENTS.md, CLAUDE.md and any folder's README the old layout lacked
    write_map(ws)
    manifest = ws / ARCHIVE / f"migration-{date.today():%Y-%m-%d}.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps({"moves": [[str(s), str(d)] for s, d in moves], "folders": renames,
                                    "template_files": written}, indent=1, ensure_ascii=False) + "\n")
    return {"moved": len(moves), "folders": len(renames), "manifest": str(manifest), "template_files": written}


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args or args[0] not in ("resolve", "init", "migrate"):
        raise SystemExit(__doc__)
    wd = root_of(args[1] if len(args) > 1 else None)
    if args[0] == "migrate":
        print(json.dumps(migrate(wd, "--apply" in sys.argv), indent=1, ensure_ascii=False))
    else:
        print(json.dumps(init(wd) if args[0] == "init" else describe(wd), indent=2))
