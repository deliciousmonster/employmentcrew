"""The crew's catalog of sources (knowledge/catalog.yaml): how each ATS and cross-company source is read,
apart from what any owner chooses to read. The companies an owner reads, each with its board, are the
owner's, in <ws>/state/companies.yaml; `load(ws=...)` joins the two. An owner's targets.yaml names
entries of either; this module resolves those names to boards, lists the choices for the start-of-run
survey, writes a choice back to targets.yaml without disturbing the rest of the file, and turns a
Chrome recipe into browser_batch actions.
"""
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import quote

import yaml

from employmentcrew.tools import workspace

CREW = Path(__file__).resolve().parents[4]
PATH = CREW / "knowledge" / "catalog.yaml"
BROWSER = CREW / "skills" / "employ" / "flows" / "browser"


def load(path: Path = PATH, ws: Path | None = None) -> dict:
    """The crew's boards and sources, with the companies from <ws>/state/companies.yaml when a workspace
    is given (an entry there wins over one of the same name in the crew's file)."""
    data = yaml.safe_load(path.read_text()) or {}
    cat = {k: data.get(k) or {} for k in ("boards", "sources", "companies")}
    own = Path(ws) / workspace.PATHS["companies"] if ws else None
    if own and own.is_file():
        cat["companies"] = {**cat["companies"], **((yaml.safe_load(own.read_text()) or {}).get("companies") or {})}
    return cat


def resolve(entry: str, cat: dict | None = None) -> str:
    """A companies: entry as `scouts run` reads it: a catalog name becomes its board; an
    <ats>:<slug>, a URL or an unknown word is passed through."""
    cat = cat or load()
    return (cat["companies"].get(str(entry).strip().lower()) or {}).get("board") or str(entry)


def budget_of(entry: str, cat: dict | None = None) -> float | None:
    """The seconds a `scouts run` gives one entry before it reads that entry's queries in rotation, a slice a
    run (sources.rotation): `budget:` on its company, on its cross-company source, or on its ATS under boards:.
    None reads every query every run."""
    cat = cat or load()
    e = str(entry).strip().lower()
    for spec in [*(c for c in cat["companies"].values() if str(c.get("board", "")).lower() == e),
                 cat["sources"].get(e) or {}, cat["boards"].get(e.split(":", 1)[0]) or {} if ":" in e else {}]:
        if isinstance(spec, dict) and spec.get("budget"):
            return float(spec["budget"])
    return None


def name_of(entry: str, cat: dict | None = None) -> str | None:
    """The catalog name for a companies: entry written either way, or None when the crew has none."""
    cat = cat or load()
    e = str(entry).strip().lower()
    if e in cat["companies"]:
        return e
    return next((n for n, c in cat["companies"].items() if str(c.get("board", "")).lower() == e), None)


def choices(targets: dict, cat: dict | None = None) -> dict:
    """The survey's view: every source and company, grouped by tag, each marked chosen or not. A
    companies: entry the catalog doesn't hold is listed under `unknown`, to be added to the crew."""
    cat = cat or load()
    chosen_src = {str(s).lower() for s in targets.get("sources") or []}
    chosen_co = {name_of(c, cat) or str(c) for c in targets.get("companies") or []}
    out = {"sources": [{"name": n, "label": s.get("name", n), "kind": s.get("kind"), "chosen": n in chosen_src}
                       for n, s in cat["sources"].items()],
           "groups": {}, "unknown": sorted(c for c in chosen_co if c not in cat["companies"]),
           "decided": str(targets.get("sources_decided") or "")}
    for n, c in sorted(cat["companies"].items()):
        for tag in c.get("tags") or ["other"]:
            out["groups"].setdefault(tag, []).append({"name": n, "label": c.get("name", n), "chosen": n in chosen_co})
    return out


def _span(lines: list, key: str) -> tuple:
    """(start, end) of a top-level `key:` and its value, end exclusive; (None, None) when absent."""
    start = next((i for i, l in enumerate(lines) if re.match(rf"{re.escape(key)}\s*:", l)), None)
    if start is None:
        return None, None
    end = start + 1
    while end < len(lines) and (not lines[end].strip() or lines[end][:1] in " \t]" or lines[end].startswith("- ")):
        end += 1
    while end > start + 1 and not lines[end - 1].strip():
        end -= 1
    return start, end


def write_key(path: Path, key: str, values: list, note: str = "") -> None:
    """Replace one top-level list in targets.yaml with `values` as a block list, keeping every other
    line, and keeping the comments that sat inside the old value just above the key."""
    lines = path.read_text().splitlines()
    start, end = _span(lines, key)
    block = ([f"# {note}"] if note else []) + [f"{key}:"] + [f"  - {v}" for v in values]
    if start is None:
        lines += [""] + block
    else:
        kept = [l.strip() for l in lines[start + 1:end] if l.strip().startswith("#")]
        lines[start:end] = kept + block
    path.write_text("\n".join(lines) + "\n")


def write_scalar(path: Path, key: str, value: str) -> None:
    lines = path.read_text().splitlines()
    start, end = _span(lines, key)
    if start is None:
        lines.append(f"{key}: {value}")
    else:
        lines[start:end] = [f"{key}: {value}"]
    path.write_text("\n".join(lines) + "\n")


def select(path: Path, add=(), remove=(), cat: dict | None = None, today: date | None = None) -> dict:
    """Apply the owner's survey answer to targets.yaml: each name goes to sources: when it is a
    source, to companies: otherwise. Companies are written by catalog name where the crew has one.
    Stamps sources_decided. Returns the new lists."""
    cat = cat or load()
    targets = yaml.safe_load(path.read_text()) or {}
    srcs = [str(s) for s in targets.get("sources") or []]
    cos = [name_of(c, cat) or str(c) for c in targets.get("companies") or []]
    drop = {str(r).strip().lower() for r in remove}
    srcs = [s for s in srcs if s.lower() not in drop]
    cos = [c for c in cos if c.lower() not in drop and resolve(c, cat).lower() not in drop]
    for a in add:
        a = str(a).strip()
        if a.lower() in cat["sources"]:
            srcs += [a.lower()] if a.lower() not in srcs else []
        else:
            a = name_of(a, cat) or a
            cos += [a] if a not in cos else []
    today = today or date.today()
    write_key(path, "sources", srcs)
    write_key(path, "companies", cos)
    write_scalar(path, "sources_decided", today.isoformat())
    return {"sources": srcs, "companies": cos, "sources_decided": today.isoformat()}


def batch(name: str, queries: list, tab: int, start: int = 0, per: int | None = None,
          cat: dict | None = None, fresh: bool = False) -> dict:
    """browser_batch input for the next `per` queries of a Chrome source, from query `start`:
    navigate, wait, then the source's collect script, for each. `fresh` clears sessionStorage.__cards
    in the first step (the first batch of a run). The result also says where the next batch starts."""
    cat = cat or load()
    src = cat["sources"].get(name)
    if not src or src.get("kind") != "chrome":
        raise SystemExit(f"{name} is not a Chrome source in the catalog")
    r = src["recipe"]
    per = per or int(r.get("per_batch", 2))
    script = (BROWSER / r["script"]).read_text()
    actions = []
    for i, q in enumerate(queries[start:start + per]):
        text = ("sessionStorage.removeItem('__cards');\n" if fresh and i == 0 else "") + script
        actions += [{"name": "navigate", "input": {"url": r["url"].format(q=quote(str(q))), "tabId": tab}},
                    {"name": "computer", "input": {"action": "wait", "duration": int(r.get("wait", 4)), "tabId": tab}},
                    {"name": "javascript_tool", "input": {"action": "javascript_exec", "tabId": tab, "text": text}}]
    nxt = start + per
    return {"actions": actions, "next": nxt if nxt < len(queries) else None, "filter": r.get("filter", name)}


if __name__ == "__main__":
    print(json.dumps(load(), indent=1, default=str))
