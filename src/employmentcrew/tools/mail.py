"""Read the owner's mail over IMAP, with an app password kept in the macOS Keychain, instead of Claude's Gmail connector.

Usage: employmentcrew mail <command> --ws <path>

  setup --address A [--host H] | setup --stdin
                     record the account in workspace.yaml's `mail:`, ask for its app password in a macOS dialog and
                     keep it in the Keychain, then log in once to check it. The owner types the password into the
                     dialog; it never reaches an argument, a file, this program's output or the agent's session, so
                     the crew can run setup while it interviews the owner. With --stdin it reads
                     {"address": ..., "password": ...} as JSON from stdin instead: the console's Connect email form,
                     where the owner types both into the page and the console hands them to this command alone.
  test               log in and report how many messages the mailbox holds; reads no message
  search QUERY [--limit N]
                     Gmail search syntax (X-GM-RAW). One JSON line per message, newest last: id, thread, date,
                     sender, to, subject, snippet, the shape `inbox match` reads
  pull [--since YYYY-MM-DD | --all] [--limit N]
                     run `inbox query`'s searches here and print every message they find, merged, one JSON line
                     each: pipe it to `employmentcrew inbox match`
  check [--since YYYY-MM-DD | --all] [--limit N]
                     run `inbox query`'s searches here and `inbox match`'s filing on what they find, and print what an
                     inbox run would file. Writes nothing: no log, no evidence, no flag on any message
  status             print {"set": ..., "summary": ...}: whether this workspace reads mail directly, for the console
  disconnect         remove the password from the Keychain and the account from workspace.yaml; the crew goes back
                     to the Gmail connector (revoke the app password in the Google account too)
  forget             remove the password from the Keychain alone

No secret is ever written to a file: workspace.yaml holds the address alone, and the workspace can be committed or
synced as it is. Everything else here is read-only. The mailbox is opened with EXAMINE (read-only) and every body is fetched with
BODY.PEEK, so no message is marked read, moved or labelled. A message's `id` is its Gmail message id in hex, the id
the Gmail web app and API use (expected from Gmail's IMAP extensions; not yet compared against the connector's).

The app password is a Google account setting: 2-Step Verification on, then Security > App passwords. Remove it
there to revoke the crew's access.
"""
from __future__ import annotations

import argparse
import email
import email.policy
import email.utils
import html
import imaplib
import json
import re
import shutil
import ssl
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import yaml

from crewkit.workspace import read_yaml

from employmentcrew.tools import inbox, workspace

SERVICE = "employmentcrew-mail"  # the Keychain item's service; its account is the mail address
HOST, PORT = "imap.gmail.com", 993
LIMIT = 200  # messages one search returns at most, newest kept
PEEK = 32768  # bytes of each message read: its headers and the start of its body, enough for a snippet
SNIPPET = 240
BLOCK = re.compile(r"(?m)^mail:.*\n(?:(?:[ \t].*|[ \t]*)\n)*")
FETCHED = re.compile(rb"X-GM-MSGID (\d+)|X-GM-THRID (\d+)|INTERNALDATE \"([^\"]+)\"")


class MailError(Exception):
    """Something the owner or operator has to fix; the message says what."""


# ---- the account and its password

def settings(ws: Path) -> dict:
    """workspace.yaml's `mail:`: source, address, host, port. MailError when it names none."""
    cfg = (read_yaml(Path(ws) / workspace.SETTINGS) or {}).get("mail") or {}
    if cfg.get("source") != "imap" or not cfg.get("address"):
        raise MailError("this workspace reads no mail over IMAP; run `employmentcrew mail setup --ws <ws> --address <address>`")
    return {"address": str(cfg["address"]), "host": str(cfg.get("host") or HOST), "port": int(cfg.get("port") or PORT)}


def write_settings(ws: Path, address: str, host: str = HOST, port: int = PORT) -> None:
    """Set workspace.yaml's `mail:` block, keeping every other line of the file as it was."""
    path = Path(ws) / workspace.SETTINGS
    before = path.read_text() if path.is_file() else ""
    block = ("mail:\n  source: imap\n"
             f"  address: {address}\n  host: {host}\n  port: {port}\n")
    m = BLOCK.search(before)
    after = (before[:m.start()] + block + ("\n" if m.end() < len(before) else "") + before[m.end():] if m else
             before.rstrip("\n") + "\n\n# How the crew reads the owner's mail: over IMAP with an app password kept in the "
             "Keychain\n# (employmentcrew mail setup), instead of a Claude Gmail connector.\n" + block)
    old, new = yaml.safe_load(before) or {}, yaml.safe_load(after) or {}
    if {k: v for k, v in old.items() if k != "mail"} != {k: v for k, v in new.items() if k != "mail"}:
        raise MailError("workspace.yaml would change outside `mail:`; nothing written")
    path.write_text(after)


def clear_settings(ws: Path) -> bool:
    """Empty workspace.yaml's `mail:`, keeping every other line; whether there was an account to remove."""
    path = Path(ws) / workspace.SETTINGS
    before = path.read_text() if path.is_file() else ""
    m = BLOCK.search(before)
    if not m or not (yaml.safe_load(before) or {}).get("mail"):
        return False
    after = before[:m.start()] + "mail:\n" + ("\n" if m.end() < len(before) else "") + before[m.end():]
    old, new = yaml.safe_load(before) or {}, yaml.safe_load(after) or {}
    if {k: v for k, v in old.items() if k != "mail"} != {k: v for k, v in new.items() if k != "mail"}:
        raise MailError("workspace.yaml would change outside `mail:`; nothing written")
    path.write_text(after)
    return True


def has_password(address: str) -> bool:
    return subprocess.run([_security(), "find-generic-password", "-s", SERVICE, "-a", address],
                          capture_output=True).returncode == 0


def status(ws: Path) -> dict:
    """Whether the crew reads this workspace's mail directly: an account in workspace.yaml and its password in the
    Keychain. Logs in to nothing."""
    try:
        cfg = settings(ws)
    except MailError:
        return {"set": False, "summary": "Not connected: the crew reads mail through a Claude Gmail connector, if one is on."}
    if not has_password(cfg["address"]):
        return {"set": False, "summary": f"{cfg['address']} has no app password on this Mac; connect it again."}
    return {"set": True, "summary": f"Connected: the crew reads job mail at {cfg['address']} directly, read-only."}


def _security() -> str:
    found = shutil.which("security")
    if sys.platform != "darwin" or not found:
        raise MailError("the app password is kept in the macOS Keychain, and this isn't macOS")
    return found


def password(address: str) -> str:
    done = subprocess.run([_security(), "find-generic-password", "-s", SERVICE, "-a", address, "-w"],
                          capture_output=True, text=True)
    if done.returncode != 0:
        raise MailError(f"no app password for {address} in the Keychain; run `employmentcrew mail setup`")
    return done.stdout.rstrip("\n")


DIALOG = ('text returned of (display dialog "Paste the app password for {address}.\\n\\nMake one in your Google '
          'account: Security, then App passwords. It is kept in this Mac\'s Keychain and nowhere else." '
          'default answer "" with hidden answer with title "Job search: connect mail" '
          'buttons {{"Cancel", "Save"}} default button "Save")')


def ask_password(address: str) -> str:
    """The owner types it into a macOS dialog; it comes back to this process alone. Google shows app passwords in
    groups of four, so spaces are dropped."""
    if sys.platform != "darwin" or not shutil.which("osascript"):
        raise MailError("setup asks for the app password in a macOS dialog, and this isn't macOS")
    script = DIALOG.format(address=address.replace("\\", "").replace('"', ""))
    done = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    secret = re.sub(r"\s+", "", done.stdout)
    if done.returncode != 0 or not secret:
        raise MailError("no app password given; nothing was changed")
    return secret


def from_stdin(text: str) -> tuple[str, str]:
    """(address, password) from the console's form, as JSON. Errors never repeat what was given."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        raise MailError("setup --stdin reads a JSON object with address and password")
    address = str((data or {}).get("address") or "").strip() if isinstance(data, dict) else ""
    secret = re.sub(r"\s+", "", str(data.get("password") or "")) if isinstance(data, dict) else ""
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", address):
        raise MailError("that doesn't look like an email address")
    if not secret:
        raise MailError("the app password is empty")
    return address, secret


def _arg(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def store_password(address: str, secret: str) -> None:
    """Into the Keychain through `security -i`, which reads its command on stdin, so the password never appears
    in a process's arguments."""
    command = " ".join(["add-generic-password", "-U", "-s", _arg(SERVICE), "-a", _arg(address),
                        "-l", _arg(f"employmentcrew mail ({address})"), "-w", _arg(secret)])
    done = subprocess.run([_security(), "-i"], input=command + "\n", capture_output=True, text=True)
    if done.returncode != 0 or done.stderr.strip():
        raise MailError("the Keychain didn't store the password")


def forget(address: str) -> bool:
    return subprocess.run([_security(), "delete-generic-password", "-s", SERVICE, "-a", address],
                          capture_output=True).returncode == 0


# ---- the mailbox

def connect(cfg: dict, secret: str, imap=imaplib.IMAP4_SSL):
    try:
        m = imap(cfg["host"], cfg["port"], ssl_context=ssl.create_default_context())
    except OSError as e:
        raise MailError(f"can't reach {cfg['host']}: {e}")
    try:
        m.login(cfg["address"], secret)
    except imaplib.IMAP4.error:
        raise MailError(f"{cfg['host']} refused the login for {cfg['address']}: check the app password, "
                        "and that 2-Step Verification is on")
    return m


def all_mail(m) -> str:
    """The folder holding every message (Gmail's All Mail, whatever its name in the account's language)."""
    typ, rows = m.list()
    for row in rows or []:
        text = row.decode(errors="replace") if isinstance(row, bytes) else str(row)
        if "\\All" in text:
            name = re.search(r'"([^"]+)"\s*$|(\S+)\s*$', text)
            if name:
                return name.group(1) or name.group(2)
    return "INBOX"


def _quoted(query: str) -> str:
    return '"' + query.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _text(msg) -> str:
    plain = htm = ""
    for part in msg.walk() if msg.is_multipart() else [msg]:
        if part.get_content_maintype() != "text" or part.get_filename():
            continue
        try:
            body = part.get_content()
        except (LookupError, ValueError, AssertionError):
            payload = part.get_payload(decode=True) or b""
            body = payload.decode("utf-8", errors="replace")
        if part.get_content_subtype() == "plain" and not plain:
            plain = body
        elif part.get_content_subtype() == "html" and not htm:
            htm = re.sub(r"(?is)<(script|style).*?</\1>|<[^>]+>", " ", body)
    return re.sub(r"\s+", " ", html.unescape(plain or htm)).strip()


def _message(meta: bytes, raw: bytes) -> dict:
    found = {k: v for k, v in ((("msgid", "thrid", "date")[i], g) for m in FETCHED.finditer(meta)
                                for i, g in enumerate(m.groups()) if g)}
    msg = email.message_from_bytes(raw, policy=email.policy.default)
    when = found.get("date")
    try:
        day = datetime.strptime(when.decode(), "%d-%b-%Y %H:%M:%S %z").date().isoformat() if when else ""
    except ValueError:
        day = ""
    to = [a for _, a in email.utils.getaddresses([str(msg.get("To", "")), str(msg.get("Cc", ""))]) if a]
    return {"id": format(int(found["msgid"]), "x") if "msgid" in found else "",
            "thread": format(int(found["thrid"]), "x") if "thrid" in found else "",
            "date": day, "sender": str(msg.get("From", "")), "to": to, "subject": str(msg.get("Subject", "")),
            "snippet": _text(msg)[:SNIPPET]}


def search(m, query: str, limit: int = LIMIT) -> list[dict]:
    """The messages a Gmail search finds, newest `limit` of them, oldest first. Read-only."""
    typ, _ = m.select(f'"{all_mail(m)}"', readonly=True)
    if typ != "OK":
        raise MailError("couldn't open the mailbox read-only")
    typ, data = m.uid("SEARCH", "X-GM-RAW", _quoted(query))
    if typ != "OK":
        raise MailError(f"the search was refused: {query}")
    uids = (data[0] or b"").split()[-limit:]
    if not uids:
        return []
    typ, data = m.uid("FETCH", b",".join(uids).decode(), f"(X-GM-MSGID X-GM-THRID INTERNALDATE BODY.PEEK[]<0.{PEEK}>)")
    if typ != "OK":
        raise MailError("the messages couldn't be read")
    out = [_message(part[0], part[1]) for part in data or [] if isinstance(part, tuple) and len(part) == 2]
    return sorted(out, key=lambda r: r["date"])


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


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(prog="employmentcrew mail", description="Read the owner's mail over IMAP, read-only.")
    ap.add_argument("--ws", help="the workspace (default: found from the current folder)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("setup")
    p.add_argument("--address")
    p.add_argument("--host", default=HOST)
    p.add_argument("--stdin", action="store_true", help="read the address and password as JSON from stdin")
    sub.add_parser("test")
    p = sub.add_parser("search")
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=LIMIT)
    p = sub.add_parser("pull")
    p.add_argument("--since")
    p.add_argument("--all", action="store_true")
    p.add_argument("--limit", type=int, default=LIMIT)
    p = sub.add_parser("check")
    p.add_argument("--since")
    p.add_argument("--all", action="store_true")
    p.add_argument("--limit", type=int, default=LIMIT)
    sub.add_parser("forget")
    sub.add_parser("status")
    sub.add_parser("disconnect")
    a = ap.parse_args(argv)
    ws = workspace.root_of(a.ws)
    m = None
    try:
        if a.cmd == "setup":
            if a.stdin:
                a.address, secret = from_stdin(sys.stdin.read())
            elif not a.address:
                raise MailError("setup needs --address, or --stdin")
            else:
                secret = ask_password(a.address)
            m = connect({"address": a.address, "host": a.host, "port": PORT}, secret)  # a wrong one is never kept
            store_password(a.address, secret)
            write_settings(ws, a.address, a.host)
            print(f"mail: {a.address} logs in; workspace.yaml reads mail over IMAP from now on")
            return 0
        if a.cmd == "status":
            print(json.dumps(status(ws)))
            return 0
        if a.cmd == "disconnect":
            try:
                address = settings(ws)["address"]
            except MailError:
                print("mail: this workspace wasn't connected; nothing to do")
                return 0
            gone = forget(address)
            clear_settings(ws)
            print(f"mail: disconnected {address}; " + ("its password is gone from the Keychain. " if gone else "")
                  + "Revoke the app password in the Google account too, under Security, then App passwords.")
            return 0
        cfg = settings(ws)
        if a.cmd == "forget":
            print(f"mail: the password for {cfg['address']} " + ("is gone from the Keychain" if forget(cfg["address"])
                                                                   else "wasn't in the Keychain"))
            return 0
        m = connect(cfg, password(cfg["address"]))
        if a.cmd == "test":
            typ, data = m.select(f'"{all_mail(m)}"', readonly=True)
            print(f"mail: {cfg['address']} logs in; {int((data or [b'0'])[0] or 0)} messages, read-only")
        elif a.cmd == "pull":
            for r in pull(m, _log(ws), a.since, a.all, a.limit):
                print(json.dumps(r, ensure_ascii=False))
        elif a.cmd == "search":
            for r in search(m, a.query, a.limit):
                print(json.dumps(r, ensure_ascii=False))
        else:
            bank = read_yaml(ws / workspace.FACTS) or {}
            rules = (read_yaml(ws / workspace.SETTINGS) or {}).get("inbox") or {}
            n, filed = check(m, _log(ws), a.since, a.all, ((bank.get("person") or {}).get("email") or ""),
                             tuple(rules.get("ignore_senders") or ()), a.limit)
            for f in filed:
                print(json.dumps(f, ensure_ascii=False))
            print(f"mail: {n} messages read, {len(filed)} an inbox run would file; nothing written", file=sys.stderr)
        return 0
    except (MailError, OSError, imaplib.IMAP4.error) as e:
        print(f"mail: {e}", file=sys.stderr)
        return 1
    finally:
        if m is not None:
            try:
                m.logout()
            except (OSError, imaplib.IMAP4.error):
                pass


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
