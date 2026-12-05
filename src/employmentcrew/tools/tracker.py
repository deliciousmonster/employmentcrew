"""The application tracker: every position the owner applied for, with its date and status.

Usage: uv run --project <crew> python -m employmentcrew.tools.tracker --ws <path>

Writes <ws>/applications/status.md from <ws>/applications/log.json. The log is the record; the file
is rebuilt from it whenever the log changes (Apply, Inbox), so it is never edited by hand.
"""
import json
import re
import sys
from datetime import date
from pathlib import Path


from employmentcrew.tools import workspace

# Never applied: scouted and turned down. Everything else is a position the crew applied for or is preparing.
SKIP = ("declined", "skipped")
ORDER = ["offer", "interviewing", "assessment", "applied", "tailored", "held", "rejected", "withdrawn"]


def rows(log: list) -> list:
    out = []
    for a in log:
        status = str(a.get("status") or "")
        word = status.split(" ")[0]
        if not status or word in SKIP:
            continue
        m = re.search(r"\d{4}-\d{2}-[\dx]{2}", status)
        out.append({"applied": a.get("applied") or ("" if word in ("tailored", "held") else a.get("date") or ""),
                    "company": a.get("company") or "", "role": a.get("role") or "", "status": word,
                    "since": m.group(0) if m else "", "url": a.get("url") or ""})
    return sorted(out, key=lambda r: (r["applied"] or "9999").replace("x", "0"), reverse=True)  # "2026-10-1x" sorts as the 10th


def as_of(log: list) -> date | None:
    """The log's newest day: the date status.md is dated, so the same log always renders the same file."""
    days = re.findall(r"\d{4}-\d{2}-\d{2}", json.dumps(log))
    return date.fromisoformat(max(days)) if days else None


def render(log: list, today: date | None = None) -> str:
    rs = rows(log)
    today = today or as_of(log)
    counts = {}
    for r in rs:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    summary = ", ".join(f"{counts[s]} {s}" for s in sorted(counts, key=lambda s: ORDER.index(s) if s in ORDER else 99))
    cell = lambda s: s.replace("|", "\\|")
    lines = [f"# Applications", "",
             (f"Updated {today:%Y-%m-%d} from" if today else "Built from") + " `log.json`; rebuilt by the crew, "
             "so edit the log, not this file.", "", summary, "",
             "| Applied | Company | Role | Status | Since |", "|---|---|---|---|---|"]
    for r in rs:
        role = f"[{cell(r['role'])}]({r['url']})" if r["url"] else cell(r["role"])
        lines.append(f"| {r['applied'] or '-'} | {cell(r['company'])} | {role} | {r['status']} | {r['since'] or '-'} |")
    return "\n".join(lines) + "\n"


def write(ws: Path, log: list) -> Path:
    path = ws / workspace.STATUS
    path.write_text(render(log))
    return path


def main(argv) -> None:
    ws_arg = argv[argv.index("--ws") + 1] if "--ws" in argv else None
    ws = workspace.root_of(ws_arg)
    raw = json.loads((ws / workspace.LOG).read_text())
    print(write(ws, raw if isinstance(raw, list) else raw["applications"]))


if __name__ == "__main__":
    main(sys.argv[1:])
