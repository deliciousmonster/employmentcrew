"""LinkedIn Jobs, read from the owner's job-alert mail, never from linkedin.com.

LinkedIn restricts accounts for automated job search, so the crew never searches it. The owner saves
searches with daily email alerts; the scout reads that mail from Gmail (flows/scout.md, "LinkedIn job
alerts") and pipes it to `filter linkedin`. `alerts(bodies)` turns the mail into postings, and
`elsewhere(ws, postings)` marks the ones no other source lists: `linkedin-only`, or `also <source>`.

Every alert links each job to /jobs/view/<id>, and that link is the anchor: the lines between one job
link and the one before it are the job's title, company and place, with markers such as "Easy Apply"
and a pay range among them. The layout around the link changes; the link has not.
"""
import json
import re
from datetime import date
from pathlib import Path

from employmentcrew.tools.scouts import SALARY, Posting, _key, mail, salary_in

JOB = re.compile(r"linkedin\.com/(?:comm/)?jobs/view/(?:[\w-]*?-)?(\d{6,})")
SEPARATOR = re.compile(r"^[-_=*\s]{3,}$")  # a markdown rule ("---") too: never a title
MARKDOWN = re.compile(r"\[([^\]]*)\]\((https?://[^)\s]+)\)")
# lines that describe the job's listing rather than the job: dropped before title, company and place
NOISE = re.compile(r"(?i)^(?:easy apply|promoted|actively recruiting|be an early applicant|view job:?|apply now|"
                   r"new|viewed|fast growing|apply with resume (?:&|and) profile|in your network|"
                   r"\d+ (?:connections?|alumni|applicants?|school alumni).*|"
                   r"(?:this company is )?actively hiring|.*\bconnections? work here|"
                   r"(?:posted |reposted )?\d+ (?:minute|hour|day|week|month)s? ago|top applicant|"
                   r"your job alert for .*|.*new jobs? (?:match|for) .*|top job picks.*|jobs you may be interested in.*)$")
# pay the alert writes into the title line: "Forward Deployed Engineer (up to $260k)"
PAY_SUFFIX = re.compile(r"(?i)\s*(?:[(\[]\s*|[:\-–—]\s+)((?:(?:up to|starting at|from)\s+)?" + SALARY.pattern
                        + r"(?:\s*/\s*(?:yr|year|hr|hour))?)\s*[)\]]?\s*$")
PLACE = re.compile(r"(?i)\b(?:remote|hybrid|on-site|united states|area|[A-Z][a-z]+,\s*[A-Z]{2})\b|,")


def bodies_of(src) -> list:
    """The alert bodies in a file the scout saved: JSON lines of messages ({"body"} or Gmail's
    {"plaintext_body"}), a Gmail get_message result Claude Code persisted to a .json file, or the
    plain text of one message (mail.messages_of)."""
    return [m["body"] for m in mail.messages_of(src)]


def alerts(bodies, today: date | None = None) -> list:
    """Postings from LinkedIn job-alert mail, one per job id, flagged `easy-apply` where the alert says so.
    A plain-text alert ends each job with its link ("View job: <url>"), so the lines before it are the
    job; a converted HTML alert links the title itself ("[Title](<url>)"), so the lines after it are."""
    out, seen = [], set()

    def flush(job, lines):
        if job and job not in seen and (p := _posting(job, lines, today)):
            seen.add(job)
            out.append(p)

    for body in bodies:
        block, after = [], None  # after: (job, lines) of a linked title still collecting its lines
        for raw in body.splitlines():
            line = raw.strip().strip("*").strip()
            m = JOB.search(line)
            if not m:
                if SEPARATOR.match(line):
                    if after:
                        flush(*after)
                    block, after = [], None
                elif line and after:
                    after[1].append(line)
                elif line:
                    block.append(line)
                continue
            if after:
                flush(*after)
                after = None
            link = MARKDOWN.search(line)
            if link and link[1].strip() and not JOB.search(link[1]):
                after, block = (m[1], [link[1].strip()]), []
                continue
            flush(m[1], block)
            block = []
        if after:
            flush(*after)
    return out


def _posting(job: str, lines: list, today) -> Posting | None:
    easy = any(re.search(r"(?i)\beasy apply\b", l) for l in lines)
    pay, kept = "", []
    for l in lines:  # a title carrying its pay keeps the title and gives up the pay
        if (m := PAY_SUFFIX.search(l)) and l[:m.start()].strip():
            pay, l = pay or m[1].strip(), l[:m.start()].strip()
        kept.append(l)
    lines = kept
    pay = pay or next(filter(None, map(salary_in, lines)), "")
    rest = [l for l in lines if not NOISE.match(l) and not salary_in(l) and "://" not in l
            and re.search(r"\w", l)]  # a line with no word in it is a separator, not a title
    # a "Company · Place" line, as some alerts write it
    rest = [part.strip() for l in rest for part in re.split(r"\s+[·•|]\s+", l) if part.strip()]
    if not rest:
        return None
    title = rest[0]
    company = rest[1] if len(rest) > 1 else ""
    places = [l for l in rest[2:] if PLACE.search(l)][:3]
    p = Posting(title=title, company=company, url=f"https://www.linkedin.com/jobs/view/{job}/", source="linkedin",
                id=job, locations=places, remote=any("remote" in l.lower() for l in places), salary=pay,
                posted=f"{today or date.today():%Y-%m-%d}")
    if easy:
        p.flags.append("easy-apply")
    return p


def _same(a: Posting | dict, company: str, title: str) -> bool:
    get = (lambda k: a.get(k, "")) if isinstance(a, dict) else (lambda k: getattr(a, k))
    if _key(get("company")) != _key(company):
        return False
    t1, t2 = _key(get("title")), _key(title)
    return bool(t1 and t2) and (t1 == t2 or t1 in t2 or t2 in t1)


def elsewhere(ws: Path, postings: list, catalog: dict | None = None, read_board=None, days: int = 30) -> list:
    """Flag each kept LinkedIn posting `also <source>` when another source's evidence from the last
    `days` lists the same company and title (kept or dropped), else `linkedin-only`. A company the
    evidence never mentions is looked up on its own board when `read_board(company)` is given (the
    catalog's board, or one named after the company on Greenhouse, Lever or Ashby): (source, postings)
    or None."""
    today = date.today()
    rows = []
    for d in sorted((Path(ws) / "evidence").glob("????-??-??")):
        try:
            if not 0 <= (today - date.fromisoformat(d.name)).days <= days:
                continue
        except ValueError:
            continue
        for f in d.glob("*.jsonl"):
            if f.stem.startswith("linkedin"):
                continue
            for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r, dict) and r.get("title"):
                    rows.append({**r, "source": r.get("source") or f.stem})
    companies = {_key(r.get("company")) for r in rows}
    for p in postings:
        if p.drop:
            continue
        hit = next((r for r in rows if _same(r, p.company, p.title)), None)
        if hit is None and read_board and _key(p.company) not in companies:
            try:
                found = read_board(p.company)
            except Exception:  # a board that fails to answer leaves the posting LinkedIn's alone
                found = None
            if found:
                source, listed = found
                if (m := next((q for q in listed if _same(q, p.company, p.title)), None)) is not None:
                    hit = {"source": source, "url": getattr(m, "url", "")}
        p.flags.append(f"also {hit['source']}" if hit else "linkedin-only")
    return postings


def board_reader(catalog: dict, queries, sources: dict, probe):
    """read_board for `elsewhere`: the catalog's board for a company it names, else a board named after
    the company on Greenhouse, Lever or Ashby (`probe(name)` -> (source, slug) or None)."""
    by_name = {_key(c.get("name") or k): c.get("board") for k, c in (catalog.get("companies") or {}).items()}

    def read(company: str):
        board = by_name.get(_key(company))
        if board:
            source, _, slug = board.partition(":")
        else:
            slug_guess = re.sub(r"(?i)[,.]?\s+(?:inc|llc|ltd|corp|corporation|co|gmbh|labs?)\.?$", "", company)
            hit = probe(re.sub(r"[^a-z0-9]+", "", slug_guess.lower()))
            if not hit:
                return None
            source, slug = hit
        if source not in sources:
            return None
        return source, sources[source](slug, queries)

    return read
