# Claude Code's PreToolUse hook for /employ, in any permission mode, from the .claude/roles.json `employmentcrew
# render` writes: the never-list from inside a workspace, a role's reach to its capabilities, no resume PDF
# uploaded until ats_check has passed on that file, and the alerts reader archiving only the job-alert mail
# `scouts filter` read. Imports only crewkit.hooks.hook and crewkit.workspace.upload.
import datetime
import hashlib
import json
import sys
from pathlib import Path

from crewkit.hooks import hook

from crewkit.workspace import upload


def cache_dir() -> Path:
    """Where `employmentcrew upload stage` copies a file (crewkit.workspace.upload); the guard's records sit beside it."""
    return upload.cache_dir("employmentcrew")

ROLES = Path(__file__).resolve().parents[3] / ".claude" / "roles.json"
UPLOAD = "mcp__claude-in-chrome__file_upload"
ARCHIVE = ("mcp__claude_ai_Gmail__unlabel_message", "mcp__claude_ai_Gmail__unlabel_thread")


def passes() -> Path:
    return cache_dir().parent / "ats-pass"


def alerts_read() -> Path:
    return cache_dir().parent / "alerts-read"


def record_alerts(ids) -> None:
    """Called by `scouts filter` for each job-alert message it read from an alert sender; the guard lets a role
    whose policy says `archive: alerts` archive those message ids and no others."""
    ids = [i for i in ids if i]
    if ids:
        alerts_read().mkdir(parents=True, exist_ok=True)
    for i in ids:
        if i and "/" not in i and i not in (".", ".."):
            (alerts_read() / i).touch()


def archive_denial(event: dict) -> str | None:
    """Why an alerts-only role may not make this archive call: a thread, a label other than INBOX, or a
    message `scouts filter` never read as alert mail."""
    if event.get("tool_name") != ARCHIVE[0]:
        return ("The alerts reader archives one message at a time with `unlabel_message`, after `scouts filter` has "
                "read it; return the thread to the Lead instead.")
    args = event.get("tool_input") or {}
    if list(args.get("labelIds") or []) != ["INBOX"]:
        return "Archiving removes `INBOX` and nothing else (`labelIds: [\"INBOX\"]`)."
    mid = str(args.get("messageId") or "")
    if not mid or "/" in mid or not (alerts_read() / mid).is_file():
        return (f"Message {mid or '?'} is not job-alert mail `scouts filter` has read (LinkedIn, Indeed or Glassdoor, "
                f"saved with its `sender`). Run the filter on it first; anything else is the Correspondent's.")
    return None


def digest(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def record_pass(pdf, source) -> None:
    """Called by ats_check when every gate passes; keyed by the PDF's bytes, so a staged copy matches."""
    passes().mkdir(parents=True, exist_ok=True)
    (passes() / digest(pdf)).write_text(json.dumps({"pdf": str(Path(pdf).resolve()), "source": str(source),
                                                    "at": datetime.datetime.now().isoformat(timespec="seconds")}))


def is_resume(path: str) -> bool:
    return path.lower().endswith(".pdf") and "resume" in Path(path).name.lower()


def archive_check(event: dict, policy: dict) -> str | None:
    """An alerts-only role archives only the alert mail `scouts filter` read."""
    agent = policy["agents"].get(event.get("agent_type") or "") or {}
    if agent.get("archive") == "alerts" and event.get("tool_name") in ARCHIVE:
        return archive_denial(event)
    return None


def upload_check(event: dict, policy: dict) -> str | None:
    """No resume PDF is uploaded until ats_check has passed on that very file."""
    if event.get("tool_name") != UPLOAD:
        return None
    for path in filter(is_resume, (event.get("tool_input") or {}).get("paths") or []):
        if not Path(path).is_file() or not (passes() / digest(path)).is_file():
            return (f"{Path(path).name} has no passing ats_check: run `ats_check.py <resume.pdf> <resume.md>` on the "
                    f"PDF you will send, fix what fails, then stage and upload that same file.")
    return None


CHECKS = (archive_check, upload_check)


def pre(event: dict, policy: dict) -> str | None:
    """The reason to deny this call, or None: crewkit's guard (crewkit.hooks.hook.pre), then this crew's checks."""
    return hook.pre(event, policy, CHECKS)


def main(argv=None) -> int:
    """PreToolUse is the only event this crew hooks, so every call is a `pre`."""
    return hook.main(ROLES, ["pre"], checks=CHECKS)


if __name__ == "__main__":
    sys.exit(main())
