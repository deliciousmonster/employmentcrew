"""Read the owner's job mail over IMAP, read-only: crewkit.mail (the account, the Keychain, search), and the two
commands that run the inbox matcher over what it finds.

Usage: employmentcrew mail <command> --ws <path>

  setup --address A [--host H] | setup --stdin, test, search QUERY, status, disconnect, forget
                     crewkit.mail's: `employmentcrew mail --help` lists them. The owner types the app password into a
                     macOS dialog or the console's Connect email form; it never reaches an argument, a file, this
                     program's output or the agent's session, and the Keychain keeps it as `employmentcrew-mail`.
  pull [--since YYYY-MM-DD | --all] [--limit N]
                     run `inbox query`'s searches here and print every message they find, merged, one JSON line
                     each: pipe it to `employmentcrew inbox match`
  check [--since YYYY-MM-DD | --all] [--limit N]
                     run `inbox query`'s searches here and `inbox match`'s filing on what they find, and print what an
                     inbox run would file. Writes nothing: no log, no evidence, no flag on any message
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from crewkit import mail as ck
from crewkit.mail import *  # noqa: F401,F403  settings, search, connect, MailError, ...: the account and the mailbox
from crewkit.mail import LIMIT, MailError, search
from crewkit.workspace import read_yaml

from employmentcrew.tools import inbox, workspace

ck.configure("employmentcrew", workspace.SETTINGS)


def pull(m, log: list, since: str | None = None, full: bool = False, limit: int = LIMIT) -> list[dict]:
    """Every message `inbox query`'s searches find, merged by id, oldest first."""
    rows: dict[str, dict] = {}
    for q in inbox.query(log, since=since, full=full):
        for r in search(m, q, limit):
            rows[r["id"]] = r
    return sorted(rows.values(), key=lambda r: r["date"])


def check(m, log: list, since: str | None = None, full: bool = False, owner: str = "", ignore=(),
          limit: int = LIMIT) -> tuple[int, list]:
    """(messages read, what `inbox match` would file) for `inbox query`'s searches; writes nothing."""
    rows = pull(m, log, since, full, limit)
    return len(rows), inbox.file(rows, log, owner, ignore)


def _log(ws: Path) -> list:
    raw = json.loads((ws / workspace.LOG).read_text())
    return raw if isinstance(raw, list) else raw["applications"]


def _window(p) -> None:
    p.add_argument("--since")
    p.add_argument("--all", action="store_true")
    p.add_argument("--limit", type=int, default=LIMIT)


def _pull(m, ws: Path, a) -> int:
    for r in pull(m, _log(ws), a.since, a.all, a.limit):
        print(json.dumps(r, ensure_ascii=False))
    return 0


def _check(m, ws: Path, a) -> int:
    bank = read_yaml(ws / workspace.FACTS) or {}
    rules = (read_yaml(ws / workspace.SETTINGS) or {}).get("inbox") or {}
    n, filed = check(m, _log(ws), a.since, a.all, ((bank.get("person") or {}).get("email") or ""),
                     tuple(rules.get("ignore_senders") or ()), a.limit)
    for f in filed:
        print(json.dumps(f, ensure_ascii=False))
    print(f"mail: {n} messages read, {len(filed)} an inbox run would file; nothing written", file=sys.stderr)
    return 0


def main(argv: list | None = None) -> int:
    return ck.main(argv, workspace.root_of, {"pull": (_window, _pull), "check": (_window, _check)},
                   prog="employmentcrew mail")


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except MailError as e:
        sys.exit(f"mail: {e}")
