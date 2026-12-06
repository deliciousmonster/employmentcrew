#!/usr/bin/env python3
"""The job search's side of a workspace: its paths and the fields `resolve` adds.

Usage: employmentcrew workspace resolve|init|files|verify|rebuild|apply|upgrade|interview|onboard|extract [<path>]

The workspace is a folder given to one owner's job search: <path>, or the current directory without one (a file, or
any folder inside a workspace, means the workspace that holds it). Everything the crew reads and writes for that
owner lives in it, in the layout config/layout.yaml declares, with AGENTS.md at its root mapping each folder. The
crew repository holds none of it.

Every command is crewkit.rebuild's over that layout. resolve prints JSON: workdir and ws (both the workspace root),
exists (it has a fact bank), the crew's release and the one that last built it, owner, target_title, vcs and
voice_directive, and from describe_extra here: file_prefix, base_resume and resumes (resume-like files at its top, for
onboarding). init copies templates/workspace/ in without overwriting anything (and, into a folder with no fact bank
yet, crewkit's SDLC deliverables), refreshes the derived files, then prints the same.
"""
import re
from datetime import date
from pathlib import Path

from crewkit import rebuild, workspace
from crewkit.sdlc import DELIVERABLES

ROOT = Path(__file__).resolve().parents[3]
TEMPLATE = ROOT / "templates" / "workspace"
# config/layout.yaml over crewkit's base (crewkit.layout.BASE), as `employmentcrew workspace rebuild` reads it; its map
# is the layout's rows, then crewkit's SDLC deliverables (brief.md, interview.md, requirements.md, design/, development.md)
LAYOUT_FILE = rebuild.crew_spec(ROOT, "employmentcrew").layout
LAYOUT = LAYOUT_FILE.data
RESUME_TYPES = {".pdf", ".docx", ".doc", ".md", ".txt", ".rtf"}
NOT_RESUMES = {"AGENTS.md", "CLAUDE.md", "README.md", *DELIVERABLES}  # the SDLC deliverables sit at the root too

# The layout's paths, relative to the workspace root, by the names layout.yaml gives them.
PATHS = {k: Path(v) for k, v in LAYOUT["paths"].items()}
AGENTS, FACTS, TARGETS, STATE, SETTINGS, VOICE = (PATHS[k] for k in ("map", "facts", "targets", "state", "settings", "voice"))
LOG, STATUS, SCOUT, APPLICATIONS = (PATHS[k] for k in ("log", "status", "scout", "applications"))
EVIDENCE, BASE, ARCHIVE = PATHS["evidence"], PATHS["base"], PATHS["archive"]
MAP_OPEN, MAP_CLOSE = LAYOUT_FILE.map_open, "<!-- /map -->"
render_map, write_map = LAYOUT_FILE.render_map, LAYOUT_FILE.write_map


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
    """The workspace root a path names: the nearest folder at or above it in the layout, or the folder itself."""
    p = Path(path).expanduser().resolve() if path else Path.cwd()
    p = p.parent if p.is_file() else p
    for d in [p, *p.parents]:
        if is_root(d):
            return d
    if not p.is_dir():
        raise NotADirectoryError(p)
    return p


def resumes(ws: Path) -> list[str]:
    """The resume-like files at the top of a workspace, for onboarding."""
    return sorted(p.name for p in Path(ws).iterdir() if p.is_file() and p.suffix.lower() in RESUME_TYPES
                  and not p.name.startswith(".") and p.name not in NOT_RESUMES)


def describe_extra(ws: Path, info: dict) -> dict:
    """What `workspace resolve` adds to crewkit's fields (layout `workspace.describe`): the file prefix and the base
    resume the owner's name and target title make, and the resumes at the top."""
    ws = Path(ws)
    name, title = info.get("owner"), info.get("target_title")
    return {"file_prefix": name.replace(" ", "_") if name else None,
            "base_resume": str(ws / BASE / f"{slug(title)}.md") if title else None,
            "resumes": resumes(ws), "voice_directive": voice_directive(ws)}


def describe(ws: Path) -> dict:
    """`workspace resolve`'s JSON: crewkit.rebuild's description over the layout, with describe_extra's fields."""
    return rebuild.describe(Path(ws), spec())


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
    """crewkit.rebuild's init: the template and, in a folder with no bank yet, the SDLC deliverables, then the
    derived files a rebuild makes (the map, the status table, the base resumes, state/build.yaml)."""
    return rebuild.init(Path(ws), spec())


def spec():
    return rebuild.crew_spec(ROOT, "employmentcrew")


def needs_bank(ctx) -> bool:
    """The onboarding interview's resume questions ask only in a workspace whose bank holds no roles yet: an existing
    bank is the owner's, and a resume folds into it through **Record**, never by redrafting."""
    bank = workspace.read_yaml(ctx.folder.parent / FACTS) or {}
    return not bank.get("roles")


def title_slug(ctx) -> str:
    """The onboarding interview's base resume name: the target title's slug (resumes/base/<slug>.md)."""
    from crewkit.onboard import get
    return slug(str(get(ctx.doc, "target.title") or "base"))
