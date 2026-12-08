"""The Correspondent's matching: file mail from employers and hiring systems against the application log.

Usage: uv run --project <crew> python -m employmentcrew.tools.inbox <command> --ws <path> [--table]

  query [--since YYYY-MM-DD | --all]
                   the Gmail searches for mail about open applications, one per line (senders and
                   names in separate groups of at most 15 terms), job-alert senders left out. They
                   start two days before the newest mail the log has filed (the last run), or the
                   day before the oldest open application when the log has none; --since sets the
                   day, --all goes back to the oldest open application (2026-11-04: from 2026-04-09,
                   the company names matched seven months of mail and the run overflowed its context)
  match [--apply]  messages as JSON lines on stdin (the Gmail connector's search_threads threads, or
                   messages with id, date, sender, subject, snippet, to); prints each message filed
                   against its application with its kind and next step. A message carrying "kind"
                   (set by the Lead after reading the thread) keeps it instead of the keyword guess. --apply writes the log:
                   `emails`, `confirmed`, and the status a reply moves the application to. Senders
                   under workspace.yaml's `inbox: ignore_senders:` (the owner's spam ruling) are skipped.
  unconfirmed      applications sent more than a day ago with no mail about them
  archive          mail the log has filed but not yet archived, one JSON line each with its Gmail
                   message id: auto-responses (receipts, security codes) by default, or the kinds
                   workspace.yaml's `inbox: archive:` lists (e.g. rejections and notices too)
  archived <id>..  marks those messages archived in the log, once the session has removed INBOX

Gmail itself is read by the session through its connector; this module never touches the network.
Every message matched is saved to <ws>/evidence/<date>/inbox.jsonl, security codes removed.
"""
import html
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path


from crewkit.workspace.mail import LIMIT, search
from crewkit.workspace.workspace import read_yaml

from employmentcrew.tools import tracker, workspace

# Senders that speak for a hiring system rather than one company; the company comes from the text.
ATS = ["greenhouse-mail.io", "greenhouse.io", "lever.co", "hire.lever.co", "ashbyhq.com", "myworkday.com",
       "myworkdayjobs.com", "smartrecruiters.com", "workablemail.com", "workable.com", "icims.com",
       "oraclecloud.com", "amazon.jobs", "jobvite.com", "bamboohr.com", "rippling.com", "gem.com", "comeet-notifications.com", "comeet.co"]
# First match wins, so the strongest signal is checked first.
KINDS = [
    ("offer", r"\b(?:offer letter|pleased to (?:extend|offer)|extend(?:ing)? (?:you )?an offer|verbal offer)\b"),
    ("rejection", r"\b(?:unfortunately|not (?:to )?(?:move|moving|proceed|proceeding) forward|decided to (?:pursue|move forward with) other|"
                  r"(?:position|role) has been filled|no longer (?:considering|under consideration)|will not be (?:moving|proceeding)|"
                  r"not selected|other candidates whose|not (?:the|a) (?:right|good) (?:fit|match))\b"),
    ("code", r"\bsecurity code\b"),
    # Before assessment and interview: a receipt often promises "next steps" or an interview "if selected".
    ("confirmation", r"(?:\bthank(?:s| you)(?: so much)? for (?:applying|your application|submitting)|"
                     r"\bthank(?:s| you) for [^.!?]{0,60}\bby applying\b|"
                     r"\b(?:application|resume) (?:has been |was )?(?:successfully )?(?:received|submitted)|"
                     r"\bwe(?:'ve| have)(?: successfully)? received your|\bofficially applied|got your application)"),
    ("assessment", r"\b(?:assessment|coding (?:challenge|exercise)|take[- ]home|hackerrank|codesignal|codility|karat)\b"),
    ("interview", r"\b(?:schedul\w*|availability|calendly|goodtime|interview\w*|phone screen|recruiter (?:call|screen)|"
                  r"(?:chat|speak|talk|connect) with you)\b"),
]
STATUS = {"rejection": "rejected", "assessment": "assessment", "interview": "interviewing", "offer": "offer"}
NEXT = {"offer": "the owner reviews the offer", "rejection": "none",
        "assessment": "read the thread; the owner does the assessment",
        "interview": "read the thread; draft a reply once the owner gives times",
        "code": "enter the code in the open application form", "confirmation": "-",
        "message": "read the thread; draft a reply if it asks for one", "notice": "none"}
CODE = re.compile(r"(security code[^:]{0,60}:\s*)\S+", re.I)  # never kept in evidence
AUTO = ("confirmation", "code")  # auto-responses: archived once the log holds them
KNOWN = {k for k, _ in KINDS} | {"message", "notice"}  # notice: read by the Lead, asks nothing of the owner
OPEN = re.compile(r"^(?:applied|assessment|interviewing|offer)\b")
SUFFIX = re.compile(r"\b(?:inc|corp|corporation|co|llc|ltd|gmbh|industries|computing|technologies|technology|software|"
                    r"security|networks|labs?|ai|hq)\b\.?", re.I)


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def names(company: str) -> list:
    """Ways a company shows up in mail: "Acme Industries" -> ["acme industries", "acme"]."""
    full = norm(company)
    short = norm(SUFFIX.sub(" ", company or "")) or full
    return list(dict.fromkeys(n for n in (full, short) if len(n) >= 3))


def messages(rows) -> list:
    """Flat messages from search_threads threads or plain message objects, oldest first."""
    out = []
    for r in rows:
        for m in r.get("messages") or [r]:
            out.append({"id": m.get("id", ""), "date": str(m.get("date", ""))[:10], "sender": m.get("sender", ""),
                        "subject": html.unescape(m.get("subject", "")), "snippet": CODE.sub(r"\1[code]", html.unescape(m.get("snippet", ""))),
                        "to": m.get("toRecipients") or m.get("to") or [], "kind": r.get("kind") or m.get("kind")})
    return sorted({m["id"]: m for m in out}.values(), key=lambda m: m["date"])


def kind(m: dict) -> str:
    if m.get("kind") in KNOWN:
        return m["kind"]
    text = f"{m['subject']} {m['snippet']}".lower()
    return next((k for k, pattern in KINDS if re.search(pattern, text)), "message")


def sent(a: dict) -> str:
    return str(a.get("applied") or a.get("date") or "")[:10]


def match(m: dict, log: list):
    """(index into the log, ambiguous) for the open application a message is about, or (None, False).

    Mail the log already files stays with its application, open or closed: a rejection filed and
    archived on an earlier run came back "?" once the rejection had closed the application (2026-11-10)."""
    for i, a in enumerate(log):
        if any(e.get("id") == m["id"] for e in a.get("emails", [])):
            return i, False
    text = norm(f"{m['sender']} {m['subject']} {m['snippet']}")
    domain = (m["sender"].rsplit("@", 1)[-1] if "@" in m["sender"] else "").lower()
    hits = []
    for i, a in enumerate(log):
        if not OPEN.match(str(a.get("status", ""))) or (sent(a) and m["date"] and sent(a) > m["date"]):
            continue
        if any(re.search(rf"\b{re.escape(n)}\b", text) or n.replace(" ", "") in domain for n in names(a.get("company"))):
            hits.append(i)
    role = set(norm(f"{m['subject']} {m['snippet']}").split())
    if not hits:  # a board under another name (a parent or a new brand) still names the exact role
        hits = [i for i, a in enumerate(log) if OPEN.match(str(a.get("status", ""))) and norm(a.get("role"))
                and len(norm(a.get("role"))) > 12 and re.search(rf"\b{re.escape(norm(a.get('role')))}\b", text)]
        longest = max((len(norm(log[i].get("role"))) for i in hits), default=0)
        hits = [i for i in hits if len(norm(log[i].get("role"))) == longest]  # "Regional Director, X" over "Director, X"
        return (hits[0], True) if len(hits) == 1 else (None, False)
    best = max(hits, key=lambda i: (len(role & set(norm(log[i].get("role")).split())), sent(log[i])))
    tied = [i for i in hits if len(role & set(norm(log[i].get("role")).split())) == len(role & set(norm(log[best].get("role")).split()))]
    return best, len(tied) > 1


def from_hiring(m: dict) -> bool:
    return any(d in m["sender"].lower() for d in ATS)


def file(rows, log: list, owner_email: str = "", ignore=()) -> list:
    """One record per message about an open application or already filed in the log, oldest first. Mail from a hiring system that
    matches no application comes back with index None: an application the log is missing, for the Lead.
    Mail from a sender in `ignore` (workspace.yaml `inbox: ignore_senders:`, an owner's ruling) is skipped."""
    out = []
    for m in messages(rows):
        if any(s.lower() in m["sender"].lower() for s in ignore if s):
            continue
        i, ambiguous = match(m, log)
        if i is None:
            if from_hiring(m) and kind(m) != "message":
                out.append({"id": m["id"], "date": m["date"], "kind": kind(m), "index": None, "company": None,
                            "role": None, "ambiguous": False, "subject": m["subject"], "next": "not in the log; find the application",
                            "to_owner": not owner_email or any(owner_email.lower() in str(t).lower() for t in m["to"])})
            continue
        k = kind(m)
        if m.get("kind") not in KNOWN:  # no kind from the Lead: a kind already filed beats a keyword guess
            k = next((e["kind"] for e in log[i].get("emails", []) if e.get("id") == m["id"] and e.get("kind")), k)
        if k == "message" and not from_hiring(m) and not re.search(r"\b(?:role|position|application|candidate)\b", m["snippet"].lower()):
            continue  # a company newsletter or receipt, not about the application
        out.append({"id": m["id"], "date": m["date"], "kind": k, "index": i, "company": log[i].get("company"),
                    "role": log[i].get("role"), "ambiguous": ambiguous, "subject": m["subject"], "next": NEXT[k],
                    "lead_kind": m.get("kind") in KNOWN,
                    "to_owner": not owner_email or any(owner_email.lower() in str(t).lower() for t in m["to"])})
    return out


def apply(filed: list, log: list) -> list:
    """Write each filed message into its application: `emails`, `confirmed`, and the status it moves to."""
    for f in filed:
        if f["index"] is None or f["ambiguous"]:
            continue  # the Lead files these by hand
        a = log[f["index"]]
        seen = {e["id"]: e for e in a.get("emails", [])}
        if f["id"] in seen:
            if not f.get("lead_kind") or seen[f["id"]]["kind"] == f["kind"]:
                continue  # a keyword guess never overwrites a kind already filed
            seen[f["id"]]["kind"] = f["kind"]  # the Lead corrected it after reading the thread
        else:
            a.setdefault("emails", []).append({k: f[k] for k in ("id", "date", "kind", "subject")})
        if f["kind"] in ("confirmation", "code") or f["kind"] in STATUS:
            a.setdefault("confirmed", f["date"])
        if f["kind"] in STATUS:
            a["status"] = f"{STATUS[f['kind']]} {f['date']}"
    return log


def to_archive(log: list, kinds=AUTO) -> list:
    """Mail of the given kinds already filed in an application's `emails` and still in the inbox."""
    return [{"id": e["id"], "date": e.get("date"), "company": a.get("company"), "role": a.get("role"),
             "kind": e["kind"], "subject": e.get("subject")}
            for a in log for e in a.get("emails", []) if e.get("kind") in kinds and not e.get("archived")]


def mark_archived(log: list, ids, when: str | None = None) -> int:
    ids, n = set(ids), 0
    for a in log:
        for e in a.get("emails", []):
            if e["id"] in ids and not e.get("archived"):
                e["archived"], n = when or f"{date.today():%Y-%m-%d}", n + 1
    return n


def unconfirmed(log: list, today: date | None = None) -> list:
    today = today or date.today()
    def old(a):  # a partial date ("2026-10-1x") is from a past session, so it counts as old
        s = sent(a)
        return not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s) or datetime.strptime(s, "%Y-%m-%d").date() < today - timedelta(days=1)
    return [a for a in log if OPEN.match(str(a.get("status", ""))) and not a.get("confirmed") and not a.get("emails") and old(a)]


GROUP = 15  # terms per OR group: the Gmail connector drops the date, or the from: terms, from a longer or mixed group


# Job-alert mail is the scout's (flows/scout.md), never an employer's reply, and it is most of the volume.
ALERTS = ("jobalerts-noreply@linkedin.com", "noreply@glassdoor.com", "info@glassdoor.com", "match.indeed.com",
          "engage.indeed.com")


def query(log: list, since: str | None = None, full: bool = False) -> list:
    """Gmail searches for mail about open applications, since the oldest was sent: one per OR group.

    Senders and company names never share a group, and no group holds more than GROUP terms. The Gmail
    connector silently drops the after: date from a group of 38 names, and the from: terms from a group
    that mixes them with quoted names (2026-10-26), so one long query returns every thread back to the
    first application. Run each query and merge the threads by id."""
    open_ = [a for a in log if OPEN.match(str(a.get("status", "")))]
    days = sorted(s for s in map(sent, open_) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s))
    floor = datetime.strptime(days[0], "%Y-%m-%d") - timedelta(days=1) if days else None
    filed = sorted(str(e.get("date", ""))[:10] for a in log for e in a.get("emails", []))
    filed = [d for d in filed if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)]
    if since:
        start = datetime.strptime(since, "%Y-%m-%d")
    elif filed and not full:
        start = datetime.strptime(filed[-1], "%Y-%m-%d") - timedelta(days=2)
        start = max(start, floor) if floor else start
    else:
        start = floor
    since = start.strftime("%Y/%m/%d") if start else None
    firms = sorted({names(a.get("company"))[-1] for a in open_ if names(a.get("company"))})
    head = f"after:{since} " if since else ""
    out = []
    for terms in ([f"from:{d}" for d in ATS], [f'"{n}"' for n in firms]):
        for i in range(0, len(terms), GROUP):
            out.append(head + "{" + " ".join(terms[i:i + GROUP]) + "} -in:sent -in:drafts " +
                       " ".join(f"-from:{a}" for a in ALERTS))
    return out


# `employmentcrew mail pull|check`: the layout's `mail.commands` add these to crewkit.workspace.mail, each
# (add_arguments, run(m, ws, args)); they run this module's searches and filing over the owner's mailbox.
def mail_pull(m, log: list, since: str | None = None, full: bool = False, limit: int = LIMIT) -> list[dict]:
    """Every message `inbox query`'s searches find, merged by id, oldest first."""
    rows: dict[str, dict] = {}
    for q in query(log, since=since, full=full):
        for r in search(m, q, limit):
            rows[r["id"]] = r
    return sorted(rows.values(), key=lambda r: r["date"])


def mail_check(m, log: list, since: str | None = None, full: bool = False, owner: str = "", ignore=(),
          limit: int = LIMIT) -> tuple[int, list]:
    """(messages read, what `inbox match` would file) for `inbox query`'s searches; writes nothing."""
    rows = mail_pull(m, log, since, full, limit)
    return len(rows), file(rows, log, owner, ignore)


def _log(ws: Path) -> list:
    raw = json.loads((ws / workspace.LOG).read_text())
    return raw if isinstance(raw, list) else raw["applications"]


def _mail_window(p) -> None:
    p.add_argument("--since")
    p.add_argument("--all", action="store_true")
    p.add_argument("--limit", type=int, default=LIMIT)


def _mail_pull(m, ws: Path, a) -> int:
    for r in mail_pull(m, _log(ws), a.since, a.all, a.limit):
        print(json.dumps(r, ensure_ascii=False))
    return 0


def _mail_check(m, ws: Path, a) -> int:
    bank = read_yaml(ws / workspace.FACTS) or {}
    rules = (read_yaml(ws / workspace.SETTINGS) or {}).get("inbox") or {}
    n, filed = mail_check(m, _log(ws), a.since, a.all, ((bank.get("person") or {}).get("email") or ""),
                     tuple(rules.get("ignore_senders") or ()), a.limit)
    for f in filed:
        print(json.dumps(f, ensure_ascii=False))
    print(f"mail: {n} messages read, {len(filed)} an inbox run would file; nothing written", file=sys.stderr)
    return 0


MAIL_PULL = (_mail_window, _mail_pull)
MAIL_CHECK = (_mail_window, _mail_check)


def main(argv) -> None:
    table = "--table" in argv
    do = "--apply" in argv
    argv = [a for a in argv if a not in ("--table", "--apply")]
    ws_arg = None
    if "--ws" in argv:
        i = argv.index("--ws")
        ws_arg, argv = argv[i + 1], argv[:i] + argv[i + 2:]
    if not argv:
        raise SystemExit(__doc__)
    ws = workspace.root_of(ws_arg)
    log_path = ws / workspace.LOG
    raw = json.loads(log_path.read_text())
    log = raw if isinstance(raw, list) else raw["applications"]
    try:
        import yaml
        email = ((yaml.safe_load((ws / workspace.FACTS).read_text()) or {}).get("person") or {}).get("email", "")
    except (OSError, ImportError):
        email = ""
    try:
        import yaml
        cfg = (yaml.safe_load((ws / workspace.SETTINGS).read_text()) or {}).get("inbox") or {}
        archive_kinds, ignore = tuple(cfg.get("archive") or AUTO), tuple(cfg.get("ignore_senders") or ())
    except (OSError, ImportError):
        archive_kinds, ignore = AUTO, ()

    if argv[0] == "query":
        since = argv[argv.index("--since") + 1] if "--since" in argv else None
        print("\n".join(query(log, since=since, full="--all" in argv)))
    elif argv[0] == "archive":
        for e in to_archive(log, archive_kinds):
            print(json.dumps(e, ensure_ascii=False))
    elif argv[0] == "archived":
        # say why a 0 is a 0: ids already marked, or ids the log never filed (2026-11-04: "0 marked"
        # for five ids an earlier run had marked read as a failure)
        ids = set(argv[1:])
        filed = {e["id"]: e.get("archived") for a in log for e in a.get("emails", []) if e.get("id") in ids}
        already = sorted(i for i, when in filed.items() if when)
        n = mark_archived(log, ids)
        log_path.write_text(json.dumps(raw, indent=2) + "\n")
        unknown = sorted(ids - filed.keys())
        print(f"inbox: {n} messages marked archived"
              + (f"; {len(already)} already marked" if already else "")
              + (f"; {len(unknown)} not in the log ({', '.join(unknown)})" if unknown else ""), file=sys.stderr)
    elif argv[0] == "unconfirmed":
        for a in unconfirmed(log):
            print(json.dumps({k: a.get(k) for k in ("company", "role", "date", "applied", "status", "url")}))
    elif argv[0] == "match":
        rows = [json.loads(l) for l in sys.stdin if l.strip()]
        rows = [x for r in rows for x in (r.get("threads") if isinstance(r, dict) and "threads" in r else [r])]
        filed = file(rows, log, email, ignore)
        evidence = workspace.evidence(ws) / "inbox.jsonl"
        evidence.parent.mkdir(parents=True, exist_ok=True)
        kept = {json.loads(l)["id"]: l for l in evidence.read_text().splitlines()} if evidence.exists() else {}
        kept.update({m["id"]: json.dumps(m, ensure_ascii=False) for m in messages(rows)
                     if m["id"] in {f["id"] for f in filed}})
        evidence.write_text("".join(l + "\n" for l in kept.values()))
        for f in filed:
            if table:
                print(" | ".join([f["date"], f["company"] or "?", (f["role"] or "")[:40], f["kind"],
                                  "check" if f["ambiguous"] else "-", f["subject"][:60], f["next"]]))
            else:
                print(json.dumps(f, ensure_ascii=False))
        if not all(f["to_owner"] for f in filed):
            print(f"warning: some messages are not addressed to {email}; is the connector on the owner's account?",
                  file=sys.stderr)
        if do:
            apply(filed, log)
            log_path.write_text(json.dumps(raw, indent=2) + "\n")
            tracker.write(ws, log)
        print(f"inbox: {len(rows)} threads read, {len(filed)} messages filed"
              + ("; log written" if do else "") + f"; evidence {evidence}", file=sys.stderr)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
