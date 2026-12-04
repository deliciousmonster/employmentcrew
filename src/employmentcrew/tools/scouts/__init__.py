"""The scouts: one normalized posting, one filter, and an adapter per source (sources.py).

Every source, whether a public jobs API, a company's careers page (company.py) or cards the browser
read, becomes a list of Posting; `screen` applies targets.yaml and the application log to it.
"""
import html
import json
import re
import urllib.request
from dataclasses import asdict, dataclass, field, fields
from datetime import date
from pathlib import Path

UA = "employmentcrew-scout/0.1 (+https://github.com/deliciousmonster/employmentcrew)"
SALARY = re.compile(r"[$€£]\s?\d[\d,.]*\s?[kK]?(?:\s?(?:-|–|—|to)\s?[$€£]?\s?\d[\d,.]*\s?[kK]?)?")
STATES = ("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ "
          "NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC").split()
US = re.compile(r"\b(?:US|USA|U\.S\.?|United States|North America|AMER|Americas|Anywhere|"
                + "|".join(STATES) + r")\b|\b(?:Alabama|Alaska|Arizona|Arkansas|California|Colorado|"
                r"Connecticut|Delaware|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|"
                r"Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|"
                r"Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|"
                r"North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|"
                r"South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|"
                r"West Virginia|Wisconsin|Wyoming)\b")


@dataclass
class Posting:
    title: str
    company: str
    url: str
    source: str
    id: str = ""
    locations: list = field(default_factory=list)
    remote: bool = False
    salary: str = ""
    posted: str = ""
    summary: str = ""                    # what an alert mail says of the job, for the scorer
    drop: str = ""                       # why the filter dropped it; empty when kept
    flags: list = field(default_factory=list)  # shown to the owner, never a reason to drop

    @classmethod
    def of(cls, d: dict, source: str) -> "Posting":
        names = {f.name for f in fields(cls)}
        p = cls(**{"company": "", "url": "", "source": source, **{k: v for k, v in d.items() if k in names}})
        p.remote = p.remote or "remote" in " ".join(p.locations).lower()
        return p


def fetch(url: str, body: dict | None = None, raw: bool = False):
    """GET (or POST `body` as JSON) with the crew's User-Agent; JSON unless raw."""
    headers = {"User-Agent": UA, "Accept": "text/html,*/*" if raw else "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, json.dumps(body).encode() if body is not None else None, headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        text = r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")
    return text if raw else json.loads(text)


def text_of(markup: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(markup or "")))).strip()


def salary_in(text: str) -> str:
    m = SALARY.search(text or "")
    return m.group(0).strip() if m else ""


def words(terms) -> re.Pattern | None:
    """Case-insensitive whole words: `cto` passes "Field CTO" and not "Director"."""
    terms = [t for t in terms or [] if str(t).strip()]
    if not terms:
        return None
    alts = "|".join(r"\s+".join(map(re.escape, str(t).split())) for t in terms)
    return re.compile(rf"(?<!\w)(?:{alts})(?!\w)", re.I)


def accepted(p: Posting, accept) -> bool:
    """location.accept: `remote`, `remote-us`, or a place matched as words in the locations."""
    where = " ".join(p.locations)
    for rule in accept or []:
        rule = str(rule).lower()
        if rule == "remote" and p.remote:
            return True
        if rule == "remote-us" and p.remote and (US.search(where) or not re.sub(r"(?i)remote|[^a-z]", "", where)):
            return True
        if rule not in ("remote", "remote-us") and words([rule.replace("-", " ")]).search(where):
            return True
    return not accept


NUM = r"(\d(?:[\d,]*\d)?(?:\.\d+)?)\s*([kKmM])?(?!\w)"
MONEY = re.compile(rf"(?:\$|\bUSD\b)\s*{NUM}(?:\s*(?:-|–|—|to)\s*(?:\$|\bUSD\b)?\s*{NUM})?")
FOREIGN = re.compile(r"[€£¥₹]|\b[A-Z]{1,2}\$|\b(?:EUR|GBP|INR|CAD|AUD|NZD|SGD|HKD|JPY|CNY|CHF|SEK|NOK|DKK|"
                     r"PLN|CZK|BRL|MXN|ILS|ZAR|AED|KRW)\b", re.I)
HOURLY = re.compile(r"(?i)/\s*h(?:ou)?r?\b|\bhourly\b|\bper\s+hour\b|\ban\s+hour\b")


def salary_top(text: str) -> int | None:
    """The top of a USD annual salary range, or None when it is hourly, foreign, ambiguous or unreadable."""
    text = text or ""
    if not text.strip() or HOURLY.search(text) or FOREIGN.search(text):
        return None
    m = MONEY.search(text)
    if not m:
        return None
    nums = [(float(n.replace(",", "")), (u or "").lower()) for n, u in (m.group(1, 2), m.group(3, 4)) if n]
    unit = next((u for _, u in nums if u), "")
    vals = []
    for v, u in nums:
        u = u or (unit if v < 1000 else "")
        if not u and v < 1000:
            return None  # "$257": thousands or a typo, so never a reason to drop
        vals.append(v * {"k": 1_000, "m": 1_000_000}.get(u, 1))
    return int(max(vals))


AGO = re.compile(r"(?i)posted\s+(\d+)\+?\s+days?\s+ago")


def stale(posted: str, today: date, limit: int) -> bool:
    """An ISO `posted` (YYYY-MM-DD...) more than `limit` days back, or Workday's "Posted N+ Days Ago" with N >= limit."""
    posted = (posted or "").strip()
    if m := re.match(r"(\d{4})-(\d{2})-(\d{2})", posted):
        try:
            return (today - date(*map(int, m.groups()))).days > limit
        except ValueError:
            return False
    return bool((m := AGO.search(posted)) and int(m.group(1)) >= limit)


def _key(*parts) -> str:
    return "|".join(re.sub(r"[^a-z0-9]+", "", str(x).lower()) for x in parts)


# Title words an aggregator spells out and an ATS abbreviates (HiringCafe's "Vice President, AMER
# Solutions Engineering" was an ATS's "VP AMER Solutions Engineering", applied the day before)
TITLE_ABBR = [(r"\bsenior vice president\b", "svp"), (r"\bexecutive vice president\b", "evp"),
              (r"\bvice president\b", "vp"), (r"\bchief technology officer\b", "cto"),
              (r"\bsenior\b", "sr"), (r"\bsr\.", "sr")]
# An employer's requisition id (Workday `JR-164139`, `R0123456`, `REQ-12345`), in a URL, title or summary
REQ = re.compile(r"(?<![a-z0-9])(jr|req|r)[-_]?(\d{5,})(?![0-9])", re.I)


def _role_key(company, title) -> str:
    t = str(title or "").lower()
    for pat, rep in TITLE_ABBR:
        t = re.sub(pat, rep, t)
    return _key(company, t)


# A company named two ways on two boards: LinkedIn's "Acme Life Group" was the log's "Acme Life
# Insurance Company", declined that morning, and came back as new (2026-11-10). Corporate words drop,
# then one name may extend the other, for the same title only.
CORP = re.compile(r"\b(?:inc|incorporated|llc|ltd|limited|corp|corporation|co|company|group|holdings|plc|gmbh)\b\.?")


def _co(company) -> str:
    return re.sub(r"[^a-z0-9]+", "", CORP.sub(" ", str(company or "").lower()))


def _same_company(a: str, b: str) -> bool:
    short, longer = sorted((a, b), key=len)
    return len(short) >= 6 and longer.startswith(short)


def _reqs(*texts) -> set:
    return {(m.group(1).lower() + m.group(2)) for t in texts for m in REQ.finditer(str(t or ""))}


def _url(u: str) -> str:
    return re.sub(r"^https?://(www\.)?|#.*$|/+$", "", (u or "").lower())


def screen(postings: list, targets: dict, log: list, expand=None, today: date | None = None) -> list:
    """Mark each posting's `drop` (blocked, title, excluded, level, in log, duplicate, salary) and `flags`
    (location, stale, company). `expand(p)` fills in a kept posting's hidden places before its location is judged."""
    include, exclude = words(targets.get("title_include")), words(targets.get("title_exclude"))
    # `company_exclude: [vandelay]`: companies the owner never wants to see, matched as words in the company
    blocked = words(targets.get("company_exclude"))
    accept = (targets.get("location") or {}).get("accept")
    # `levels: [vp, director]`: the seniority a title must also name, apart from the role it names;
    # `level_implied: [cto]` are titles that carry their own level
    levels, implied = words(targets.get("levels")), words(targets.get("level_implied"))
    # `levels_by_company: {acme: [director, principal, senior]}`: a lower (or, empty, no) gate at a
    # company named as words in the posting's company; the first that matches wins
    by_company = [(words([c]), words(l)) for c, l in (targets.get("levels_by_company") or {}).items()]
    # `title_require: {amazon: [principal, director]}`: a source's titles must also hold one of these
    require = {s: words(t) for s, t in (targets.get("title_require") or {}).items()}
    urls = {_url(e.get("url")) for e in log}
    tokens = {t for e in log for t in re.split(r"[/?=&#_.]", e.get("url") or "") if len(t) >= 6}
    pairs = {_role_key(e.get("company"), e.get("role") or e.get("title")) for e in log}
    by_title = {}  # the title's key -> the companies the log holds it at, corporate words dropped
    for e in log:
        by_title.setdefault(_role_key("", e.get("role") or e.get("title")), set()).add(_co(e.get("company")))
    reqs = set().union(*(_reqs(e.get("url"), e.get("requisition")) for e in log)) if log else set()
    # `min_salary: <USD annual base>`: drop only a readable USD range whose top falls below it
    floor = targets.get("min_salary")
    # `max_posting_age_days: <days>`: older postings are flagged `stale`, never dropped
    max_age = targets.get("max_posting_age_days")
    today = today or date.today()
    # a company already applied to (or tailored for) is flagged, so one company is not applied to across levels
    active = {_key(e.get("company")) for e in log if e.get("company") and (
        lambda s: s == "applied" or s.startswith(("applied", "tailored")))(str(e.get("status") or "").strip().lower())}
    seen = set()
    for p in postings:
        pair = _role_key(p.company, p.title)
        if p.drop:
            pass
        elif blocked and blocked.search(p.company or ""):
            p.drop = "blocked"
        elif include and not include.search(p.title):
            p.drop = "title"
        elif exclude and exclude.search(p.title):
            p.drop = "excluded"
        elif (gate := next((l for c, l in by_company if c and c.search(p.company)), levels)) and not gate.search(p.title) \
                and not (implied and implied.search(p.title)):
            p.drop = "level"
        elif require.get(p.source) and not require[p.source].search(p.title):
            p.drop = "title"
        elif _url(p.url) in urls or (len(p.id) >= 6 and p.id in tokens) or pair in pairs \
                or _reqs(p.url, p.id, p.title, p.summary) & reqs \
                or any(_same_company(_co(p.company), c) for c in by_title.get(_role_key("", p.title), ())):
            p.drop = "in log"
        elif pair in seen or _url(p.url) in seen:
            p.drop = "duplicate"
        elif floor and (top := salary_top(p.salary)) is not None and top < int(floor):
            p.drop = "salary"
        seen |= {pair, _url(p.url)}
        if not p.drop and expand:
            try:
                expand(p)
            except Exception:  # the detail endpoint failed; judge the place list as listed
                pass
        if not p.drop and not accepted(p, accept):
            p.flags.append("location")
        if not p.drop and max_age is not None and stale(p.posted, today, int(max_age)):
            p.flags.append("stale")
        if not p.drop and _key(p.company) in active:
            p.flags.append("company")
    return postings


def _kept_before(ws: Path, today: date, days: int, source: str | None = None) -> tuple:
    """What earlier runs kept, from the last `days` of evidence: ({url or role key: first day} for
    earlier days, {evidence key: pass} for today's earlier passes). `source` reads only that source's
    files (`<source>.jsonl`, `<source>-<slug>.jsonl`)."""
    first, passes = {}, {}
    for d in sorted((Path(ws) / "evidence").glob("????-??-??")):
        try:
            age = (today - date.fromisoformat(d.name)).days
        except ValueError:
            continue
        if not 0 <= age <= days:
            continue
        files = [f for f in d.glob("*.jsonl") if not f.name.endswith("-mail.jsonl")
                 and (source is None or f.stem == source or f.stem.startswith(source + "-"))]
        for f in files:
            for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
                if '"drop": ""' not in line:
                    continue
                try:
                    r = json.loads(line)
                    url = _url(r.get("url"))
                except (ValueError, AttributeError):
                    continue
                role = "role:" + _role_key(r.get("company"), r.get("title"))
                if age:
                    for k in filter(None, (url and "url:" + url, role)):
                        first.setdefault(k, d.name)
                else:
                    n = r.get("pass") if isinstance(r.get("pass"), int) else 1
                    passes.setdefault(_evidence_key(r), n)
                    if url:
                        passes.setdefault("url:" + url, n)
                    passes.setdefault(role, n)
    return first, passes


def seen_before(ws: Path, postings: list, today: date | None = None, days: int = 30,
                rescore: bool = False) -> list:
    """Drop what an earlier run already kept, so a run prints only new cards (2026-11-04, the owner:
    "only loads new cards"). A posting an earlier pass today kept is `seen pass <n>`; one an earlier
    day in the last `days` kept, matched by URL or by company and title (the same role on another
    source), is `seen <date>`, the first day that kept it. `rescore` keeps both, the earlier day as
    a `seen <date>` flag, for a deliberate re-score."""
    first, passes = _kept_before(ws, today or date.today(), days)
    for p in postings:
        if p.drop:
            continue
        r = asdict(p)
        role = "role:" + _role_key(p.company, p.title)
        n = passes.get(_evidence_key(r)) or (passes.get("url:" + _url(p.url)) if p.url else None) or passes.get(role)
        when = (first.get("url:" + _url(p.url)) if p.url else None) or first.get(role)
        if n and not rescore:
            p.drop = f"seen pass {n}"
        elif when and not rescore:
            p.drop = f"seen {when}"
        elif when:
            p.flags.append(f"seen {when}")
    return postings


def seen_hashes(ws: Path, source: str, today: date | None = None, days: int = 30) -> list:
    """The role keys this source kept in earlier runs (earlier days and today's earlier passes), as
    32-bit FNV-1a hashes in base 36, for `scouts gate` to drop in the page: a Chrome board's cards
    reach the conversation only through get_page_text, so the seen ones should never leave it."""
    first, passes = _kept_before(ws, today or date.today(), days, source)
    keys = {k[5:] for k in (*first, *passes) if k.startswith("role:")}
    return sorted({_b36(fnv1a(k)) for k in keys})


def fnv1a(s: str) -> int:
    h = 0x811C9DC5
    for c in s.encode("utf-8"):
        h = ((h ^ c) * 0x01000193) & 0xFFFFFFFF
    return h


def _b36(n: int) -> str:
    out = ""
    while True:
        n, r = divmod(n, 36)
        out = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + out
        if not n:
            return out


RUNS = Path("state/scout-runs.yaml")


def record_run(ws: Path, name: str, postings: list, mail: list | None = None, now=None, rotation: dict | None = None,
               gated: dict | None = None) -> dict:
    """Write this source's last run to <ws>/state/scout-runs.yaml: when, how many cards it read, kept
    and newly printed, and for a mail source the newest message it read, so the next run starts there.
    A source read in rotation keeps `rotation:` (where the slice started, how many queries it read, of how
    many, and `next`, the query the next run starts from); a full read leaves the last one in place.
    `gated` is what a Chrome board's gate dropped in the page (`filter --gated`): those cards were read
    too, so they count, and its `seen` drops count as seen (HiringCafe, 2026-11-10: 686 cards read
    were recorded as the 41 that reached the filter)."""
    import yaml
    from datetime import datetime
    path = Path(ws) / RUNS
    runs = (yaml.safe_load(path.read_text()) if path.exists() else None) or {}
    now = now or datetime.now().astimezone()
    kept = [p for p in postings if not p.drop]
    seen = sum(1 for p in postings if p.drop.startswith("seen "))
    gated = gated or {}
    seen += sum(v for k, v in gated.items() if str(k).startswith("seen"))
    entry = {"last_run": now.isoformat(timespec="seconds"), "read": len(postings) + sum(gated.values()),
             "new": len(kept), "seen": seen}
    dates = sorted(str(m.get("date")) for m in mail or [] if m.get("date"))
    newest = dates[-1] if dates else (runs.get(name) or {}).get("mail_newest")
    if mail is not None and newest:
        entry["mail_newest"] = newest
    rotation = rotation or (runs.get(name) or {}).get("rotation")
    if rotation:
        entry["rotation"] = dict(rotation)
    runs[name] = entry
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Written by `employmentcrew scouts` after each source it reads; `scouts last` prints it.\n"
                    + yaml.safe_dump(dict(sorted(runs.items())), sort_keys=False), encoding="utf-8")
    return entry


def last_runs(ws: Path, names: list | None = None) -> dict:
    """Each source's last run, with `gmail_after` (epoch seconds, for a Gmail `after:` term) on the mail
    sources: an hour before the newest message the last run read, else an hour before that run."""
    import yaml
    from datetime import datetime, timedelta
    path = Path(ws) / RUNS
    runs = (yaml.safe_load(path.read_text()) if path.exists() else None) or {}
    out = {}
    for name, e in runs.items():
        if names and name not in names:
            continue
        e = dict(e or {})
        stamp = e.get("mail_newest") or (e.get("last_run") if name in MAIL_SOURCES else None)
        if stamp:
            try:
                t = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
                e["gmail_after"] = int((t - timedelta(hours=1)).timestamp())
            except ValueError:
                pass
        out[name] = e
    # a mail source with no run on file yet starts from the newest message its evidence holds
    for name in sorted(MAIL_SOURCES - set(out)) if not names else [n for n in names if n in MAIL_SOURCES and n not in out]:
        dates = []
        for f in sorted((Path(ws) / "evidence").glob(f"????-??-??/{name}-mail.jsonl"))[-3:]:
            for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    dates.append(str(json.loads(line).get("date") or ""))
                except (ValueError, AttributeError):
                    pass
        if newest := max(filter(None, dates), default=""):
            t = datetime.fromisoformat(newest.replace("Z", "+00:00"))
            out[name] = {"last_run": None, "mail_newest": newest, "gmail_after": int((t - timedelta(hours=1)).timestamp()),
                         "from": "evidence"}
    for name in names or []:
        out.setdefault(name, {"last_run": None})
    return out


MAIL_SOURCES = {"linkedin", "indeed", "glassdoor-alerts"}
# the Chrome boards, by the name their filter files them under (MyGreenhouse is `greenhouse` in sources:)
CHROME = {"greenhouse": "mygreenhouse", "google": "google", "meta": "meta", "hiringcafe": "hiringcafe",
          "glassdoor": "glassdoor"}


def mark(ws: Path, name: str, now=None) -> dict:
    """Record a run that read no cards (the inbox leg, a quiet mail check) in scout-runs.yaml. A Chrome
    board is filed under the name its filter writes and `due` reads (`greenhouse` is `mygreenhouse`), so
    a mark by the `sources:` name never leaves a stray key that nothing reads (2026-11-11)."""
    from datetime import datetime
    import yaml
    name = CHROME.get(name, name)
    path = Path(ws) / RUNS
    runs = (yaml.safe_load(path.read_text()) if path.exists() else None) or {}
    runs[name] = {**(runs.get(name) or {}), "last_run": (now or datetime.now().astimezone()).isoformat(timespec="seconds")}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Written by `employmentcrew scouts` after each source it reads; `scouts last` prints it.\n"
                    + yaml.safe_dump(dict(sorted(runs.items())), sort_keys=False), encoding="utf-8")
    return runs[name]


def _evidence_time(ws: Path, name: str):
    """When a source last wrote evidence, for a source scout-runs.yaml has no run for yet."""
    from datetime import datetime
    files = sorted((Path(ws) / "evidence").glob(f"????-??-??/{name}.jsonl"))
    return datetime.fromtimestamp(files[-1].stat().st_mtime).astimezone() if files else None


def due(ws: Path, targets: dict, hours: float = 20, now=None) -> dict:
    """What a run should start (2026-11-04, the owner: a fresh run after a full one should find nothing
    and use very little context). `chrome`: the Chrome boards in `sources:` not read in the last
    `hours`, each with when it last was; `skipped`: the rest. `inbox_after`: the epoch for the Lead's
    one Gmail check, an hour before the last inbox run (else the newest alert read, else two days);
    `inbox_query` finds the mail since then and every job alert still in the inbox."""
    from datetime import datetime, timedelta
    now = now or datetime.now().astimezone()
    runs = last_runs(ws)
    out = {"chrome": [], "skipped": []}
    for src in targets.get("sources") or []:
        name = CHROME.get(str(src))
        if not name:
            continue
        t = None
        if (runs.get(name) or {}).get("last_run"):
            t = datetime.fromisoformat(str(runs[name]["last_run"]))
        t = t or _evidence_time(ws, name)
        row = {"source": str(src), "last_run": t.isoformat(timespec="minutes") if t else None}
        (out["skipped"] if t and now - t < timedelta(hours=hours) else out["chrome"]).append(row)
    inbox = (runs.get("inbox") or {}).get("last_run")
    if inbox:
        after = int((datetime.fromisoformat(str(inbox)) - timedelta(hours=1)).timestamp())
    else:
        after = max((e["gmail_after"] for e in runs.values() if e.get("gmail_after")),
                    default=int((now - timedelta(days=2)).timestamp()))
    out["inbox_after"] = after
    # Job alerts still in the inbox are due whatever their date: `/employ inbox` moves the mark but
    # reads no alerts, so a date-only query left six LinkedIn digests behind it (2026-11-10). One
    # group of at most 15 terms keeps the date (tools/inbox.py, GROUP).
    from employmentcrew.tools.inbox import ALERTS
    out["inbox_query"] = ("in:inbox {after:%d %s} -in:sent -in:drafts"
                          % (after, " ".join(f"from:{a}" for a in ALERTS)))
    return out


def _evidence_key(r: dict) -> str:
    """What makes two evidence rows the same posting: its id on its source, else its URL, else its
    company and title."""
    if r.get("id"):
        return f"id:{r.get('source', '')}:{r['id']}"
    if r.get("url"):
        return "url:" + _url(r["url"])
    return "ct:" + _key(r.get("company", ""), r.get("title", ""))


def save_mail(ws: Path, name: str, messages: list) -> Path:
    """The alert mail a filter read, as JSON lines {"id", "date", "subject", "body", "html"} in
    <ws>/evidence/<run day>/<name>-mail.jsonl, merged by message id. The filter files it, not the
    scout by hand, so a run's mail lands in the run's day whatever file it was read from (2026-10-30:
    that day's mail was appended to 2026-10-29's file). A message without an id is kept by its body."""
    out = Path(ws) / "evidence" / f"{date.today():%Y-%m-%d}" / (re.sub(r"[^\w.-]+", "-", name).strip("-") + "-mail.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    lines, seen = [], set()
    key = lambda m: m.get("id") or m.get("body", "")
    if out.exists():
        for line in out.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            lines.append(line)
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict):
                seen.add(key(r))
    for m in messages:
        if key(m) and key(m) not in seen:
            seen.add(key(m))
            lines.append(json.dumps({k: v for k, v in m.items() if v or k not in ("html", "sender")}, ensure_ascii=False))
    out.write_text("".join(l + "\n" for l in lines), encoding="utf-8")
    record_alert_ids(messages)
    return out


def record_alert_ids(messages: list) -> list:
    """Each message from a job-alert sender (inbox.ALERTS) whose id the filter read, for the guard: the
    alerts reader may archive these and no other mail. A message saved without its `sender` is not one."""
    from employmentcrew.tools.guard import record_alerts
    from employmentcrew.tools.inbox import ALERTS
    ids = [str(m["id"]) for m in messages if m.get("id") and any(a in str(m.get("sender") or "").lower() for a in ALERTS)]
    record_alerts(ids)
    return ids


def save_evidence(ws: Path, name: str, postings: list, append: bool = True) -> Path:
    """Every posting read, kept or dropped, as JSON lines in <ws>/evidence/<date>/<name>.jsonl. A
    second run on the same day (more alert mail, a --queries rerun) adds to the day's file rather than
    replacing it: each row carries `pass`, the day's run that first read it (1, 2, ...), and a posting
    an earlier pass already holds keeps its first record and is not written again, unless this pass
    prints it and no earlier one did. `append=False` starts the day's file over."""
    out = Path(ws) / "evidence" / f"{date.today():%Y-%m-%d}" / (re.sub(r"[^\w.-]+", "-", name).strip("-") + ".jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    lines, seen, printed, last = [], set(), set(), 0
    if append and out.exists():
        for line in out.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            lines.append(line)
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict):
                seen.add(_evidence_key(r))
                if not r.get("drop"):
                    printed.add(_evidence_key(r))
                last = max(last, r.get("pass") if isinstance(r.get("pass"), int) else 1)
    for p in postings:  # rows within this pass are all kept, a `duplicate` drop among them
        r = {**asdict(p), "pass": last + 1}
        # a posting held is written again only when this pass printed it and no earlier one did
        # (dropped then, kept now), so the file shows the pass that first printed it
        if _evidence_key(r) not in seen or (not p.drop and _evidence_key(r) not in printed):
            lines.append(json.dumps(r, ensure_ascii=False))
    out.write_text("".join(l + "\n" for l in lines), encoding="utf-8")
    return out
