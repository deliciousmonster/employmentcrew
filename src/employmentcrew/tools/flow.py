"""Print a flow, or only the sections of it a step needs, so an agent never reads a whole flow file.

Usage: employmentcrew flow <name> [<section> ...]

With no section: the flow's head (its **Reads:** and **Tools:** lines and the steps before the first
`## ` heading) and a list of its sections with their sizes. With sections: each `## ` section whose
heading holds those words (case-insensitive), e.g. `employmentcrew flow scout chrome` or
`employmentcrew flow inbox "in a scout run"`. scout.md is about 40,000 characters; one section is
usually under 3,000 (2026-11-04: a quiet inbox leg spent about 30,000 characters reading flow files).
`employmentcrew flow rules` prints the Lead's rules (skills/employ/rules.md) whole, as SKILL.md says to read them.
"""
import re
import sys
from pathlib import Path

FLOWS = Path(__file__).resolve().parents[3] / "skills" / "employ" / "flows"


def sections(text: str) -> tuple:
    """Split at `## ` headings outside fenced code blocks: a template inside ``` keeps its own
    `## Email` lines (2026-11-13: `flow outreach Write` stopped at the draft template's heading)."""
    cuts, fenced, pos = [], False, 0
    for line in text.splitlines(keepends=True):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced and line.startswith("## "):
            cuts.append(pos)
        pos += len(line)
    bounds = cuts + [len(text)]
    parts = [text[:bounds[0]]] + [text[a:b] for a, b in zip(bounds, bounds[1:])]
    return parts[0], [(p.splitlines()[0][3:].strip(), p) for p in parts[1:]]


def show(name: str, wanted: list) -> str:
    path = FLOWS.parent / "rules.md" if name == "rules" else FLOWS / f"{name}.md"
    if not path.exists():
        raise SystemExit(f"no flow {name}: " + ", ".join(sorted(f.stem for f in FLOWS.glob('*.md'))))
    text = path.read_text(encoding="utf-8")
    if name == "rules" and not wanted:
        return text
    head, secs = sections(text)
    if not wanted:
        listing = "\n".join(f"- {h} ({len(body):,} chars)" for h, body in secs)
        return head.rstrip() + (f"\n\nSections (`employmentcrew flow {name} <words>` prints one):\n{listing}\n" if secs else "\n")
    out = [body.rstrip() for h, body in secs if any(w.lower() in h.lower() for w in wanted)]
    if not out:
        raise SystemExit(f"no section of {name} matches {wanted}; sections: " + "; ".join(h for h, _ in secs))
    return "\n\n".join(out) + "\n"


def main(argv=None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or {"-h", "--help"} & set(argv):
        raise SystemExit(__doc__)
    print(show(argv[0], argv[1:]), end="")


if __name__ == "__main__":
    main()
