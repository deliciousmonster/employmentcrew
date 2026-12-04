"""Read job postings from public sources and filter them against a workspace's state/targets.yaml.

Usage: uv run --project <crew> python -m employmentcrew.tools.scouts <command> [args] [--ws <path>] [--table] [--rescore]

  run [<entry>...]     every source in targets.yaml `sources:` and every entry in `companies:` (a
                       company by its catalog name, an <ats>:<slug> or a URL); with entries named,
                       only those (`run apple amazon`), each read the same way
  catalog              the sources the crew can read (catalog.yaml) and the owner's companies
                       (<ws>/state/companies.yaml), grouped by tag and marked chosen as the owner's targets.yaml has them: the start-of-run survey
  select [--add a,b] [--remove c]
                       write the owner's answer to that survey into targets.yaml (`sources:`,
                       `companies:`, `sources_decided:`), leaving the rest of the file alone
  quiet                the Lead's quiet check in one call: `due` and every API source as `run --quiet`
                       reads them, then a summary of about a dozen lines (Chrome boards due and skipped,
                       the inbox_query, each kept posting on a line, the totals, the queries read in
                       rotation, each source's error on a line). Its sources read in rotation, so it
                       finishes inside a foreground call
  due [--hours 20]     what a run should start: the Chrome boards in sources: not read in the last
                       20 hours (the rest `skipped`), and `inbox_query`, the Lead's one Gmail check
                       since the last inbox run
  mark <name>          record a run that read no cards (`mark inbox` after an inbox leg or a quiet check)
  last [<source>...]   each source's last run from <ws>/state/scout-runs.yaml (when, read, new,
                       seen, and for alert mail `gmail_after`, the epoch for the next Gmail
                       `after:` search)
  gate <source>        a page script (javascript_tool) that keeps the collected cards passing the
                       owner's title rules in sessionStorage.__gated and returns the counts it
                       dropped (cards this source kept in an earlier run drop there as `seen`;
                       --rescore leaves them); dump those with dump.js KEY '__gated' and pass the counts to
                       `filter <source> <file> --gated '<counts>'` (flows/scout.md, Chrome step 2)
  batch <source> --tab <id> [--from N] [--per M] [--fresh]
                       browser_batch input for the next queries of a Chrome source (greenhouse,
                       google, meta), from the catalog's recipe; `next` says where the following
                       batch starts, `--fresh` clears the page's collected cards first
  company <url>        find the company's careers page and its board, then read and filter it
  <source> [<slug>]    one source: greenhouse, lever, ashby, smartrecruiters, workable, workday or
                       eightfold with the company's slug on it (workday: <tenant>.wd<N>/<site>;
                       eightfold: <host>/<domain>[/pcsx]); hn; himalayas; amazon [<business category>]
                       (AWS by default); oracle [<host>/<site>] (Oracle's own careers site by
                       default); apple [<location slug>] (united-states-USA by default); google, meta,
                       hiringcafe, glassdoor and greenhouse alone run in Chrome
  filter <name> [<file>...]
                       filter postings the browser read: MyGreenhouse cards ({"href", "text"}) or
                       postings ({"title", "url", "company", "locations"}), as from Google Careers
                       or a careers page. JSON lines on stdin, or in the files named: a .jsonl, or
                       the JSON file Claude Code saves a large tool result to, holding the page
                       dump between <NAME>DUMP and <NAME>END markers (flows/scout.md)
  filter linkedin [<file>...]
                       LinkedIn job-alert mail the scout read from Gmail: JSON lines of messages
                       ({"id", "date", "subject", "body"}), a persisted get_message result, or plain
                       text. Each kept posting is flagged `also <source>` when another source's
                       evidence or the company's own board lists it, else `linkedin-only`; and
                       `easy-apply` where the alert says so
  filter indeed [<file>...]
                       Indeed mail (donotreply@match.indeed.com), saved the same way: a single-job
                       match (save its `html` too, which holds the description preview) or a digest;
                       each posting's `summary` is what the mail says of the job
  filter glassdoor-alerts [<file>...]
                       Glassdoor mail (noreply@ and info@glassdoor.com): match, activity, jobs-for-you
                       and superMatch cards;
                       a match mail's "Review N new matches" link is printed as a note to read in Chrome

A source the catalog gives a `budget:` (seconds; a large Eightfold tenant) is read in rotation by `run` and
`quiet`: a slice of the queries a run, as many as fit the budget, from the cursor `rotation:` in
<ws>/state/scout-runs.yaml, so every query is read over successive runs and the run never stalls on
it. `--full`, or the one-source form (`eightfold <slug>`), reads every query (slow: run it in the
background).
--quiet prints only the kept postings and one total line (`N sources: R read, K new, S seen before`).
--queries "a,b" reads only those queries this run, in place of targets.yaml's (the ones a budget
left unread, say). --ws is the workspace root or any path in it (default: the current directory). Kept postings
go to stdout as JSON lines (--table for a short table); a summary per source goes to stderr. Every
posting read, kept or dropped with its reason, is saved to <ws>/evidence/<date>/<source>[-<slug>].jsonl;
a second run that day adds to the file, each row's `pass` naming the run that first read it, and
drops as `seen pass <n>` what an earlier pass that day already kept, and as `seen <date>` what an
earlier day in the last 30 kept (by URL, or company and title from any source), so only new cards
print; --rescore prints those again, flagged, for a deliberate re-score. Each source's run (when, read,
new, seen, newest mail) is written to <ws>/state/scout-runs.yaml; `last` prints it. The mail filters also file the messages they
read in <ws>/evidence/<run day>/<source>-mail.jsonl, merged by message id, whatever file they came from.
"""
import json
import re
from datetime import date
import sys
import time
from collections import Counter
from dataclasses import asdict
from pathlib import Path

import yaml

from employmentcrew.tools import workspace
from employmentcrew.tools.scouts import (catalog, company, due, gate, glassdoor_mail, indeed, last_runs, linkedin, mail, mark,
                                         record_run, save_evidence, save_mail, screen, seen_before, seen_hashes)
from employmentcrew.tools.scouts.sources import CROSS, SOURCES, cards, expand, rotation

# Sources read in Chrome: MyGreenhouse needs the owner's session, and Google's and Meta's robots.txt
# disallow their job search to programs. Each pipes what the page shows to `filter <name>`.
BROWSER = {"greenhouse": "MyGreenhouse search runs in Chrome (flows/scout.md); pipe its cards to `filter mygreenhouse`",
           "mygreenhouse": "MyGreenhouse search runs in Chrome (flows/scout.md); pipe its cards to `filter mygreenhouse`",
           "google": "Google Careers runs in Chrome (flows/scout.md, Google); pipe its postings to `filter google`",
           "meta": "Meta Careers runs in Chrome (flows/scout.md, Meta); pipe its postings to `filter meta`",
           "hiringcafe": "HiringCafe runs in Chrome, signed in (flows/scout.md, HiringCafe); pipe its postings to `filter hiringcafe`",
           "glassdoor": "Glassdoor runs in Chrome (flows/scout.md, Glassdoor); pipe its postings to `filter glassdoor`",
           "linkedin": "LinkedIn is read from the owner's job-alert mail, never linkedin.com (flows/scout.md, "
                       "LinkedIn job alerts); save the mail and run `filter linkedin <file>`",
           "indeed": "Indeed is read from the owner's Indeed mail (flows/scout.md, Indeed mail); save the mail "
                     "and run `filter indeed <file>`",
           "glassdoor-alerts": "Glassdoor mail is read from Gmail (flows/scout.md, Glassdoor mail); save the mail and "
                             "run `filter glassdoor-alerts <file>`"}


def run_name(entry: str) -> str:
    """The name an `ats:slug` or cross-company entry is filed under (evidence, scout-runs.yaml)."""
    source, _, slug = str(entry).partition(":")
    return f"{source}-{slug}" if slug else source


def read(entry: str, queries, rotate: dict | None = None) -> tuple:
    """(evidence name, postings, note) for one source, `ats:slug` entry or company URL. `rotate`
    ({"budget": seconds, "next": the query to start from}) reads the queries in rotation."""
    if "://" in entry or (":" not in entry and "." in entry):
        found = company.find(entry)
        if not found["board"]:
            host = found["careers_url"].split("//")[-1].split("/")[0]
            return f"careers-{host}", [], {**found, "next": "no known board: read the careers page in Chrome "
                                                             f"and pipe its postings to `filter careers-{host}`"}
        source, slug = found["board"].split(":", 1)
        return found["board"].replace(":", "-"), SOURCES[source](slug, queries), found
    source, _, slug = entry.partition(":")
    if source in BROWSER and not slug:
        return source, [], {"source": source, "next": BROWSER[source]}
    if source not in SOURCES or (source not in CROSS and not slug):
        raise SystemExit(f"unknown source or missing slug: {entry}\n\n{__doc__}")
    if rotate and len(queries) > 1:
        start = queries.index(rotate["next"]) if rotate.get("next") in queries else 0
        return run_name(entry), rotation(SOURCES[source], slug or None, queries, start, rotate["budget"]), None
    return run_name(entry), SOURCES[source](slug or None, queries), None


def read_dump(src) -> list:
    """Postings as the browser dumped them: JSON lines, or whitespace-run objects (a page dump read
    back through get_page_text, which folds newlines), inside a tool result Claude Code persisted to
    a .json file or not, with or without the <NAME>DUMP ... <NAME>END markers around them."""
    if isinstance(src, list):
        return [r for p in src for r in read_dump(p.read_text())]
    text = src
    try:  # a persisted tool result: [{"type": "text", "text": ...}, ...]
        parts = json.loads(src)
        if isinstance(parts, list) and parts and isinstance(parts[0], dict) and "text" in parts[0]:
            text = "\n".join(x.get("text", "") for x in parts if isinstance(x, dict))
    except ValueError:
        pass
    # CARDSDUMP ... CARDSEND; a file can hold several slices, and every one is read (2026-11-04: a
    # two-slice dump gave only the first slice's cards)
    slices = [m[2] for m in re.finditer(r"\b(\w*)DUMP\b(.*?)(?:\b\1END\b|$)", text, re.S)]
    if slices:
        text = "\n".join(slices)
    out, dec, i = [], json.JSONDecoder(), 0
    while True:
        j = text.find("{", i)
        if j < 0:
            return out
        try:
            obj, i = dec.raw_decode(text, j)
            out.append(obj)
        except ValueError:
            i = j + 1


def quiet_summary(due_: dict, sources: int, totals: Counter, rotated: dict, errors: list, seconds: float) -> str:
    """`scouts quiet`'s report: about a dozen lines, so a run that finds nothing costs the Lead little."""
    when = lambda r: f"{r['source']} ({r['last_run'][5:16].replace('T', ' ') if r.get('last_run') else 'never'})"
    lines = [f"chrome due: {', '.join(map(when, due_['chrome'])) or 'none'}",
             f"chrome skipped: {', '.join(map(when, due_['skipped'])) or 'none'}",
             f"inbox_query: {due_['inbox_query']}"]
    kept = due_.get("kept") or []
    lines.append(f"api: {sources} sources, {totals['read']} read, {totals['kept']} new, {totals['seen']} seen before, "
                 f"{seconds:.0f} s")
    lines += [" | ".join(["kept", p.source, p.company[:24], p.title[:60], "; ".join(p.locations)[:40] or "-",
                          p.salary or "-", ",".join(p.flags) or "-", p.url]) for p in kept]
    for name, r in rotated.items():
        lines.append(f"rotation: {name}: {r['read']} of {r['of']} queries from \"{r['from']}\", next \"{r['next']}\"")
    lines += [f"error: {e}" for e in errors]
    lines.append(f"evidence: evidence/{date.today():%Y-%m-%d}/")
    return "\n".join(lines)


def main(argv) -> None:
    table, rescore, quiet, full = "--table" in argv, "--rescore" in argv, "--quiet" in argv, "--full" in argv
    argv = [a for a in argv if a not in ("--table", "--rescore", "--quiet", "--full")]
    gated = Counter()  # `--gated '<counts>'`: what `scouts gate` dropped in the page, for the summary line
    if "--gated" in argv:
        i = argv.index("--gated")
        gated.update({k: int(v) for k, v in json.loads(argv[i + 1]).get("dropped", json.loads(argv[i + 1])).items()})
        argv = argv[:i] + argv[i + 2:]
    ws_arg = argv[argv.index("--ws") + 1] if "--ws" in argv else None
    if ws_arg:
        i = argv.index("--ws")
        argv = argv[:i] + argv[i + 2:]
    if not argv or {"-h", "--help"} & set(argv):
        raise SystemExit(__doc__)
    ws = workspace.root_of(ws_arg)
    targets = yaml.safe_load((ws / workspace.TARGETS).read_text()) or {}
    log_path = ws / workspace.LOG
    log = json.loads(log_path.read_text()) if log_path.exists() else []
    queries = targets.get("queries") or []
    rerun = "--queries" in argv
    if rerun:  # this run only, e.g. the queries a budget left unread: --queries "cto,vector database"
        i = argv.index("--queries")
        queries, argv = [q.strip() for q in argv[i + 1].split(",") if q.strip()], argv[:i] + argv[i + 2:]

    cmd, args = argv[0], argv[1:]
    summary = None  # `quiet`: what the run is due, for its summary
    if cmd == "quiet":
        cmd, args, quiet, summary, began = "run", [], True, due(ws, targets), time.monotonic()
    failed = []  # entries a run could not read, named in the --quiet total
    errors = []  # one line per source error or partial read, for the summary
    rotated = {}  # evidence name -> where its rotation read this run
    mails = {}  # the mail each mail filter read, for the newest message in scout-runs.yaml
    opt = lambda k, d=None: args[args.index(k) + 1] if k in args and args.index(k) + 1 < len(args) else d
    if cmd == "catalog":
        print(json.dumps(catalog.choices(targets, catalog.load(ws=ws)), indent=1, ensure_ascii=False))
        return
    if cmd == "select":
        split, cat = (lambda v: [x for x in (v or "").split(",") if x.strip()]), catalog.load(ws=ws)
        print(json.dumps(catalog.select(ws / workspace.TARGETS, split(opt("--add")), split(opt("--remove")), cat=cat)))
        return
    if cmd == "gate":
        source = args[0] if args else ""
        # MyGreenhouse is gated as `greenhouse` and filed as `mygreenhouse` (its API boards are greenhouse-<slug>)
        filed = {"greenhouse": "mygreenhouse"}.get(source, source)
        print(gate.script(targets, source, [] if rescore or not source else seen_hashes(ws, filed)))
        return
    if cmd == "last":
        print(json.dumps(last_runs(ws, args or None), indent=1))
        return
    if cmd == "due":
        print(json.dumps(due(ws, targets, float(opt("--hours", 20))), indent=1))
        return
    if cmd == "mark":
        if not args:
            raise SystemExit("mark <name>: record a run that read no cards, e.g. `mark inbox`")
        print(json.dumps({args[0]: mark(ws, args[0])}))
        return
    if cmd == "batch":
        if not args or opt("--tab") is None:
            raise SystemExit("batch <source> --tab <id> [--from N] [--per M] [--fresh]")
        out = catalog.batch(args[0], queries, int(opt("--tab")), int(opt("--from", 0)),
                            int(opt("--per")) if opt("--per") else None, fresh="--fresh" in args)
        print(json.dumps(out, ensure_ascii=False))
        return
    if cmd == "filter" and args[:1] == ["linkedin"]:
        msgs = [m for f in args[1:] for m in mail.messages_of(Path(f))] if len(args) > 1 \
            else mail.messages_of(sys.stdin.read())
        save_mail(ws, "linkedin", msgs)
        mails["linkedin"] = msgs
        batches = [("linkedin", linkedin.alerts([m["body"] for m in msgs]), None)]
    elif cmd == "filter" and args[:1] in (["indeed"], ["glassdoor-alerts"]):
        msgs = [m for f in args[1:] for m in mail.messages_of(Path(f))] if len(args) > 1 \
            else mail.messages_of(sys.stdin.read())
        save_mail(ws, args[0], msgs)
        mails[args[0]] = msgs
        if args[0] == "indeed":
            batches = [("indeed", indeed.alerts(msgs), None)]
        else:
            more = glassdoor_mail.more(msgs)
            note = {"source": "glassdoor-alerts", "more": more,
                    "next": "the mail counts matches it does not list: open each url in Chrome, signed in, read the "
                            "cards with get_page_text and pipe them to `filter glassdoor`"} if more else None
            batches = [("glassdoor-alerts", glassdoor_mail.alerts(msgs), note)]
    elif cmd == "filter":
        rows = read_dump([Path(a) for a in args[1:]]) if len(args) > 1 else read_dump(sys.stdin.read())
        batches = [(args[0] if args else "browser", cards(rows, args[0] if args else "browser"), None)]
    elif cmd == "run":
        cat = catalog.load(ws=ws)
        # entries named on the line run alone (2026-11-03: `run apple` started all 55)
        entries = [catalog.resolve(a, cat) for a in args] or \
            (targets.get("sources") or ["greenhouse"]) + [catalog.resolve(c, cat) for c in targets.get("companies") or []]
        batches = []
        runs = last_runs(ws)
        for n, e in enumerate(entries, 1):
            t = time.monotonic()
            budget = None if full or rerun else catalog.budget_of(str(e), cat)
            rotate = {"budget": budget, "next": ((runs.get(run_name(e)) or {}).get("rotation") or {}).get("next")} \
                if budget else None
            try:
                batches.append(read(str(e), queries, rotate) if rotate else read(str(e), queries))
                # a line per entry as it lands, so a run cut short by its caller's timeout still
                # shows how far it got (2026-10-28: a silent ten minutes, then nothing)
                if not quiet:
                    print(f"[{n}/{len(entries)}] {e}: {len(batches[-1][1])} read in {time.monotonic() - t:.0f} s",
                          file=sys.stderr, flush=True)
            except SystemExit:
                raise
            except Exception as err:  # one source down does not stop the others
                failed.append(str(e))
                errors.append(f"{e}: failed: {err}")
                if not quiet:
                    print(f"[{n}/{len(entries)}] {e}: failed: {err}", file=sys.stderr, flush=True)
    elif cmd == "company":
        batches = [read(args[0], queries)]
    else:
        batches = [read(f"{cmd}:{args[0]}" if args else cmd, queries)]

    every = [p for _, ps, _ in batches for p in ps]
    screen(every, targets, log, expand=expand)
    seen_before(ws, every, rescore=rescore)
    if any(p.source == "linkedin" for p in every):
        probe = lambda name: company.guess(f"https://{name}.com")
        linkedin.elsewhere(ws, [p for p in every if p.source == "linkedin"],
                           read_board=linkedin.board_reader(catalog.load(ws=ws), queries, SOURCES, probe))
    totals = Counter()
    for name, postings, note in batches:
        for line in getattr(postings, "notes", []):
            errors.append(line)
            if not quiet:
                print(line, file=sys.stderr)
        if getattr(postings, "rotation", None):
            rotated[name] = postings.rotation
        # --quiet: the Chrome and mail sources' `next` notes are what `scouts due` and the inbox leg cover
        if note and not (quiet and note.get("source") in BROWSER and not postings):
            print(json.dumps(note), file=sys.stderr if postings else sys.stdout)
        if not postings and note:
            continue
        kept = [p for p in postings if not p.drop]
        drops = Counter(p.drop for p in postings if p.drop)
        if gated and cmd == "filter":
            drops.update({f"{k} (in page)": v for k, v in gated.items()})
        path = save_evidence(ws, name, postings)
        if not rerun and not rescore:  # a --queries or --rescore pass is not a full read of the source
            record_run(ws, name, postings, mails.get(name), rotation=rotated.get(name),
                       gated=gated if cmd == "filter" else None)
        totals.update(read=len(postings), kept=len(kept), seen=sum(v for k, v in drops.items() if k.startswith("seen")))
        if not quiet:
            print(f"{name}: {len(postings)} read, {len(kept)} kept"
                  + (f" ({', '.join(f'{k} {v}' for k, v in drops.items())} dropped)" if drops else "")
                  + f"; evidence {path}", file=sys.stderr)
        for p in kept:
            if summary is not None:
                summary.setdefault("kept", []).append(p)
            elif table:
                print(" | ".join([p.company[:24], p.title[:60], "; ".join(p.locations)[:40], p.salary,
                                  p.posted, ",".join(p.flags) or "-", p.url]))
            else:
                print(json.dumps(asdict(p), ensure_ascii=False))
    if summary is not None:
        print(quiet_summary(summary, len(batches), totals, rotated, errors, time.monotonic() - began))
        return
    if quiet:  # one line for the Lead: a run that finds nothing costs this line and no more
        print(f"{len(batches)} sources: {totals['read']} read, {totals['kept']} new, {totals['seen']} seen before"
              + (f"; failed: {', '.join(failed)}" if failed else "")
              + "; evidence under evidence/" + f"{date.today():%Y-%m-%d}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1:])
