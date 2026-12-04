"""One adapter per source, each a public, unauthenticated JSON endpoint read with urllib.

`SOURCES[name](slug, queries, get)` returns a list of Posting. Board sources take a company's slug
on that ATS; cross-company sources (hn, himalayas, apple) take none, and amazon (a business category) and
oracle (an Oracle Recruiting Cloud site) default to AWS and Oracle's own careers site. eightfold reads a
company's Eightfold site. `get` is `fetch` unless a test hands it a fixture. MyGreenhouse search needs the owner's session, so its cards come from the browser and
`cards` turns them into postings.
"""
import inspect
import json
import re
import time
import urllib.error
from datetime import datetime, timezone
from urllib.parse import quote

from employmentcrew.tools.scouts import US, Posting, fetch, salary_in, text_of

PAGES = 5  # pages per query on a paged search (Workday, Himalayas)
PAUSE = 1.0  # seconds between calls to a site that throttles (Eightfold)


def _day(ts) -> str:
    if isinstance(ts, (int, float)):
        return datetime.fromtimestamp(ts / 1000 if ts > 1e11 else ts, timezone.utc).strftime("%Y-%m-%d")
    return str(ts or "")[:10]


def _date(text) -> str:
    """"October 16, 2026" -> 2026-10-16; anything else as given."""
    try:
        return datetime.strptime(" ".join(str(text).split()), "%B %d, %Y").strftime("%Y-%m-%d")
    except ValueError:
        return str(text or "")


def _money(lo, hi, cur="USD") -> str:
    return f"{cur} {lo:,}-{hi:,}" if lo and hi else ""


def _gh_places(j: dict) -> list:
    """A Greenhouse location name can be only "Hybrid" or "Distributed"; the offices carry the places."""
    return list(dict.fromkeys(filter(None, [(j.get("location") or {}).get("name", "")]
                                     + [o.get("name", "") for o in j.get("offices") or []])))


def greenhouse(board, queries=(), get=fetch):
    data = get(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true")
    return [Posting(title=j["title"].strip(), company=j.get("company_name") or board, source="greenhouse",
                    id=str(j["id"]), url=f"https://job-boards.greenhouse.io/{board}/jobs/{j['id']}",
                    locations=_gh_places(j),
                    remote="remote" in (j.get("location") or {}).get("name", "").lower(),
                    salary=salary_in(text_of(j.get("content"))),
                    posted=_day(j.get("first_published") or j.get("updated_at")))
            for j in data.get("jobs", [])]


def lever(company, queries=(), get=fetch):
    return [Posting(title=j["text"].strip(), company=company.title(), source="lever", id=j["id"],
                    url=j["hostedUrl"], remote=j.get("workplaceType") == "remote",
                    locations=(j.get("categories") or {}).get("allLocations")
                    or [(j.get("categories") or {}).get("location", "")],
                    salary=_money((j.get("salaryRange") or {}).get("min"), (j.get("salaryRange") or {}).get("max"),
                                  (j.get("salaryRange") or {}).get("currency", "USD")),
                    posted=_day(j.get("createdAt")))
            for j in get(f"https://api.lever.co/v0/postings/{company}?mode=json")]


def ashby(org, queries=(), get=fetch):
    data = get(f"https://api.ashbyhq.com/posting-api/job-board/{org}?includeCompensation=true")
    def places(j):
        return [j.get("location", "")] + [s["location"] for s in j.get("secondaryLocations") or []]

    def remote(j):  # isRemote is also set on hybrid roles; trust the type, or a place that says remote
        if not j.get("workplaceType"):
            return bool(j.get("isRemote"))
        return j["workplaceType"] == "Remote" or any("remote" in x.lower() for x in places(j))

    return [Posting(title=j["title"].strip(), company=org.title(), source="ashby", id=j["id"], url=j["jobUrl"],
                    locations=places(j), remote=remote(j), posted=_day(j.get("publishedAt")),
                    salary=(j.get("compensation") or {}).get("scrapeableCompensationSalarySummary") or "")
            for j in data.get("jobs", []) if j.get("isListed", True)]


def smartrecruiters(company, queries=(), get=fetch):
    out, offset = [], 0
    while True:
        data = get(f"https://api.smartrecruiters.com/v1/companies/{company}/postings?limit=100&offset={offset}")
        for j in data.get("content", []):
            loc = j.get("location") or {}
            out.append(Posting(title=j["name"].strip(), company=(j.get("company") or {}).get("name", company),
                               source="smartrecruiters", id=j["id"], remote=bool(loc.get("remote")),
                               url=f"https://jobs.smartrecruiters.com/{company}/{j['id']}",
                               locations=[loc.get("fullLocation") or ", ".join(filter(None, (loc.get("city"), loc.get("country"))))],
                               posted=_day(j.get("releasedDate"))))
        offset += 100
        if offset >= min(data.get("totalFound", 0), 100 * PAGES * 4):
            return out


def workable(account, queries=(), get=fetch):
    data = get(f"https://apply.workable.com/api/v1/widget/accounts/{account}")
    return [Posting(title=j["title"].strip(), company=data.get("name") or account, source="workable",
                    id=j["shortcode"], url=j["url"], remote=bool(j.get("telecommuting")),
                    locations=[", ".join(filter(None, (l.get("city"), l.get("region"), l.get("country"))))
                               for l in j.get("locations") or [j]],
                    posted=_day(j.get("published_on") or j.get("created_at")))
            for j in data.get("jobs", [])]


def workday(slug, queries=(), get=fetch):
    """slug is <tenant>.wd<N>/<site>, from https://<tenant>.wd<N>.myworkdayjobs.com/<site>."""
    host, site = slug.split("/", 1)
    tenant, base = host.split(".")[0], f"https://{host}.myworkdayjobs.com"
    out = []
    for q in list(queries) or [""]:
        for page in range(PAGES):
            data = get(f"{base}/wday/cxs/{tenant}/{site}/jobs",
                       {"appliedFacets": {}, "limit": 20, "offset": 20 * page, "searchText": q})
            jobs = data.get("jobPostings", [])
            out += [Posting(title=j["title"].strip(), company=tenant.title(), source="workday",
                            id=(j.get("bulletFields") or [j["externalPath"].rsplit("_", 1)[-1]])[0],
                            url=f"{base}/{site}{j['externalPath']}", locations=[j.get("locationsText", "")],
                            remote="remote" in j.get("locationsText", "").lower(), posted=j.get("postedOn", ""))
                    for j in jobs if j.get("externalPath")]
            if len(jobs) < 20 or 20 * (page + 1) >= data.get("total", 0):
                break
    return out


def himalayas(slug=None, queries=(), get=fetch):
    out = []
    for q in list(queries) or [""]:
        data = get(f"https://himalayas.app/jobs/api/search?q={quote(q)}&page=1")
        out += [Posting(title=j["title"].strip(), company=j.get("companyName", ""), source="himalayas",
                        id=j["guid"].rsplit("/", 1)[-1], url=j["guid"], remote=True,
                        locations=["Remote, " + ", ".join(j.get("locationRestrictions") or ["Anywhere"])],
                        salary=_money(j.get("minSalary"), j.get("maxSalary"), j.get("currency") or "USD"),
                        posted=_day(j.get("pubDate")))
                for j in data.get("jobs", [])]
    return out


def amazon(category="amazon-web-services", queries=(), get=fetch):
    """amazon.jobs search; the slug is a business category (amazon-web-services by default)."""
    out = []
    for q in list(queries) or [""]:
        for page in range(PAGES):
            data = get(f"https://www.amazon.jobs/en/search.json?base_query={quote(q)}&result_limit=100"
                       f"&offset={100 * page}&business_category%5B%5D={quote(category or 'amazon-web-services')}")
            jobs = data.get("jobs", [])
            out += [Posting(title=j["title"].strip(), company=j.get("company_name") or "Amazon", source="amazon",
                            id=str(j.get("id_icims") or j["id"]), url=f"https://www.amazon.jobs{j['job_path']}",
                            locations=[j.get("normalized_location") or j.get("location", "")],
                            remote="virtual" in (j.get("location") or "").lower(),
                            posted=_date(j.get("posted_date")))
                    for j in jobs]
            if len(jobs) < 100 or 100 * (page + 1) >= int(data.get("hits") or 0):
                break
    return out


def oracle(slug="eeho.fa.us2/CX_45001", queries=(), get=fetch):
    """Oracle Recruiting Cloud; slug is <host>/<site>[/<company>], from https://<host>.oraclecloud.com/
    hcmUI/CandidateExperience/<lang>/sites/<site>. Oracle's own careers site is the default. Name the
    company when the host doesn't (a customer's board on a shared host, e.g. Acme's)."""
    host, site, *named = (slug or "eeho.fa.us2/CX_45001").split("/", 2)
    base = f"https://{host}.oraclecloud.com"
    name = named[0] if named else "Oracle" if host.startswith("eeho.") else host.split(".")[0].title()
    out = []
    for q in list(queries) or [""]:
        for page in range(PAGES):
            finder = f"findReqs;siteNumber={site},limit=25,offset={25 * page}" + (f',keyword="{q}"' if q else "")
            data = get(f"{base}/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true"
                       f"&expand=requisitionList.secondaryLocations&finder={quote(finder, safe='=;,')}")
            item = (data.get("items") or [{}])[0]
            jobs = item.get("requisitionList") or []
            out += [Posting(title=j["Title"].strip(), company=name, source="oracle", id=str(j["Id"]),
                            url=f"{base}/hcmUI/CandidateExperience/en/sites/{site}/job/{j['Id']}",
                            locations=list(dict.fromkeys([j.get("PrimaryLocation") or ""]
                                                         + [s["Name"] for s in j.get("secondaryLocations") or []])),
                            remote=j.get("WorkplaceTypeCode") == "ORA_REMOTE" or "remote" in j["Title"].lower(),
                            posted=_day(j.get("PostedDate")))
                    for j in jobs]
            if len(jobs) < 25 or 25 * (page + 1) >= int(item.get("TotalJobsCount") or 0):
                break
    return out


TRIES = 6


class Read(list):
    """A reader's postings, with what it could not finish: `unread`, the queries it did not read in full
    (a time budget ran out, or 429s outlasted the tries), and `notes`, one line each, for the run's report.
    A rotated read (`rotation`) also carries `rotation`: where it started, how many queries it read, of
    how many, and the query the next run starts from."""

    def __init__(self, items=(), unread=(), notes=()):
        super().__init__(items)
        self.unread, self.notes, self.rotation = list(unread), list(notes), None


def rotation(reader, slug, queries, start=0, budget=150.0, clock=time.monotonic, **kw):
    """Read `queries` one at a time, starting at index `start` and wrapping, until `budget` seconds have
    passed or a query can't be read in full (one Eightfold board hit its 300 s budget on
    every run, 24 of 36 queries unread, and pushed `scouts run` past 10 minutes). The next run starts at
    the first query this one didn't finish, so every query is read over successive runs. A reader that
    takes `deadline` (eightfold) also keeps its 429 backoff inside the budget; any other reader is
    called per query and can overrun by one query's time."""
    queries = list(queries)
    n = len(queries)
    start = start % n if n else 0
    order = queries[start:] + queries[:start]
    deadline = clock() + budget
    takes = "deadline" in inspect.signature(reader).parameters
    out, done = Read(), 0
    for q in order:
        if clock() >= deadline:
            break
        got = reader(slug, [q], **kw, **({"deadline": deadline, "clock": clock} if takes else {}))
        out += got
        out.notes += [x for x in getattr(got, "notes", []) if "budget" not in x]
        if getattr(got, "unread", None):
            break
        done += 1
    out.unread = order[done:]
    out.rotation = {"from": order[0] if order else "", "read": done, "of": n,
                    "next": queries[(start + done) % n] if n else ""}
    return out


def _retry_after(err, attempt: int) -> float:
    """Seconds to wait after a 429: the server's Retry-After when it gives one in seconds, else 5, 10, 15, 20, 25."""
    try:
        return min(float(err.headers.get("Retry-After")), 120.0)
    except (TypeError, ValueError, AttributeError):
        return float(min(5 * (attempt + 1), 25))


def eightfold(slug, queries=(), get=fetch, where="United States", budget=None, clock=time.monotonic,
              deadline=None, sleep=None):
    """An Eightfold careers site; slug is <host>/<domain>[/pcsx], from https://<host>/careers (the domain
    is the company's, e.g. careers.acme.com/acme.com). Ten postings a page whatever `num`
    says. One large tenant's instance refuses the v2 jobs API ("Not authorized for PCSX") and answers on
    /api/pcsx/search, whose positions sit under `data`: name that with the third segment. One call a
    second. That tenant's 429s are erratic rather than a fixed rate (refused about one call
    in three even at one call per 10 s, recovering in 5-20 s), so a 429 waits as long as its
    Retry-After says, or 5, 10, 15, 20 then 25 s; a query still refused after that is skipped, not
    the whole board. With `budget` (seconds) or `deadline` (a `clock` time) the read stops there with
    what it has, and never sleeps past it; a 429 wait that would is a query left unread. What it left
    is in the result's `unread` and `notes`, so a partial read is never mistaken for a full one.
    Without either it reads every query (`scouts eightfold <slug>`, on demand); `scouts run` reads a
    board the catalog gives a `budget` in rotation (`rotation` above)."""
    sleep = sleep or time.sleep
    host, domain, *api = slug.split("/", 2)
    path = "/api/pcsx/search" if api and api[0] == "pcsx" else "/api/apply/v2/jobs"
    name = domain.split(".")[0].title()
    if budget is not None:
        deadline = min(deadline if deadline is not None else float("inf"), clock() + budget)
    late = lambda wait=0.0: deadline is not None and clock() + wait >= deadline
    out, skipped = Read(), []
    todo = list(queries) or [""]
    for qi, q in enumerate(todo):
        if late():
            out.unread += todo[qi:]
            out.notes.append(f"eightfold {slug}: stopped at its time budget; not read: {', '.join(todo[qi:])}")
            break
        for page in range(PAGES):
            if page and late():
                out.unread.append(q)
                break
            url = f"https://{host}{path}?domain={domain}&query={quote(q)}&start={10 * page}&num=10&location={quote(where)}"
            data = None
            for attempt in range(TRIES):
                try:
                    data = get(url)
                    break
                except urllib.error.HTTPError as e:
                    if e.code != 429:
                        raise
                    wait = _retry_after(e, attempt)
                    if attempt == TRIES - 1 or late(wait):
                        break
                    sleep(wait)
            sleep(PAUSE)
            if data is None:
                skipped.append(q if not page else f"{q} (page {page + 1})")
                out.unread.append(q)
                break
            data = data.get("data") or data
            jobs = data.get("positions") or []
            for j in jobs:
                places = [re.sub(r",(?=\S)", ", ", x) for x in (j.get("locations") or [j.get("location") or ""]) if x]
                mode = (j.get("work_location_option") or j.get("workLocationOption") or "").lower()
                out.append(Posting(title=(j.get("name") or "").strip(), company=name, source="eightfold", id=str(j["id"]),
                                   url=j.get("canonicalPositionUrl") or f"https://{host}{j.get('positionUrl', '')}",
                                   locations=places, remote=mode == "remote" or "remote" in " ".join(places).lower(),
                                   posted=_day(j.get("t_create") or j.get("postedTs") or j.get("creationTs"))))
            if len(jobs) < 10 or 10 * (page + 1) >= int(data.get("count") or 0):
                break
    if skipped:
        out.notes.append(f"eightfold {slug}: 429 past its tries or budget, skipped: {', '.join(skipped)}")
    return out


APPLE = re.compile(r'__staticRouterHydrationData\s*=\s*JSON\.parse\((".*?")\);', re.S)


def apple(slug=None, queries=(), get=fetch):
    """jobs.apple.com search; the results page embeds the search response as React Router hydration
    data (the JSON API behind it wants a session cookie and a CSRF token). slug is the location
    filter, united-states-USA by default; twenty postings a page."""
    where = slug or "united-states-USA"
    out = []
    for q in list(queries) or [""]:
        for page in range(1, PAGES + 1):
            markup = get(f"https://jobs.apple.com/en-us/search?search={quote(q)}&location={where}&page={page}", raw=True)
            m = APPLE.search(markup)
            data = (json.loads(json.loads(m[1])).get("loaderData") or {}).get("search") or {} if m else {}
            jobs = data.get("searchResults") or []
            for j in jobs:
                places = [f"{l.get('name') or l.get('city') or ''}, "
                          + ("USA" if l.get("countryID") == "iso-country-USA" else l.get("countryName") or "")
                          for l in j.get("locations") or []]
                out.append(Posting(title=j["postingTitle"].strip(), company="Apple", source="apple", id=str(j["positionId"]),
                                   url=f"https://jobs.apple.com/en-us/details/{j['positionId']}/{j.get('transformedPostingTitle', '')}",
                                   locations=[p.strip(", ") for p in places], remote=bool(j.get("homeOffice")),
                                   posted=str(j.get("postDateInGMT") or "")[:10]))
            if len(jobs) < 20 or 20 * page >= int(data.get("totalRecords") or 0):
                break
    return out


HIDDEN = re.compile(r"(?i)^\s*(?:\d+\s+locations|\+\s?\d+\s+more)\s*$")


def hidden(p: Posting) -> bool:
    return any(HIDDEN.match(l) for l in p.locations)


def expand(p: Posting, get=fetch) -> Posting:
    """Replace a hidden place list ("2 Locations" on Workday, "+ 5 more" on MyGreenhouse) with the
    posting's own, read from its detail endpoint. Other sources list every place already."""
    if not hidden(p):
        return p
    if m := re.match(r"(https://([\w-]+)\.wd\d+\.myworkdayjobs\.com)/([\w-]+)(/job/.+)$", p.url):
        info = get(f"{m[1]}/wday/cxs/{m[2]}/{m[3]}{m[4]}").get("jobPostingInfo") or {}
        places = [info.get("location", "")] + list(info.get("additionalLocations") or [])
        p.remote = p.remote or info.get("remoteType") == "Remote"
    elif m := re.search(r"greenhouse\.io/([\w-]+)/jobs/(\d+)", p.url):
        places = _gh_places(get(f"https://boards-api.greenhouse.io/v1/boards/{m[1]}/jobs/{m[2]}"))
    else:
        return p
    p.locations = list(dict.fromkeys(filter(None, [l for l in p.locations if not HIDDEN.match(l)] + places)))
    p.remote = p.remote or any("remote" in l.lower() for l in p.locations)
    return p


ROLE = re.compile(r"(?i)\b(?:engineer|developer|manager|director|head|lead|architect|scientist|designer|cto|vp|"
                  r"chief|officer|analyst|consultant|sales|founding|roles?|positions?|staff|principal|swe|sre|"
                  r"devops|product|marketing|recruiter|specialist|researcher|counsel)s?\b")
PLACE = re.compile(r"(?i)remote|hybrid|on-?site|in[- ]office|anywhere|,")
LINE = re.compile(r"(?i)<p>|<br\s*/?>|<li>|\n")
MAX_ROLES = 10


def _body_roles(markup: str) -> list:
    """Role lines in a comment's body: short, not a sentence, a link or an address."""
    out = []
    for line in LINE.split(markup or ""):
        t = re.sub(r"^[\s*\-\u2022\u00b7\u2013\u2014\d.)]+", "", text_of(line)).strip()
        if 3 <= len(t) <= 90 and ROLE.search(t) and not re.search(r"https?://|@|[.:?!]$", t):
            out.append(t)
    return out


def hn(slug=None, queries=(), get=fetch):
    """The newest "Ask HN: Who is hiring?" thread; one posting per top-level comment, read from its
    first line (`Company | Role | Location | ...`)."""
    hits = get("https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=10")["hits"]
    story = slug or next(h["objectID"] for h in hits if h["title"].startswith("Ask HN: Who is hiring"))
    out = []
    for c in get(f"https://hn.algolia.com/api/v1/items/{story}").get("children", []):
        first, _, body = (c.get("text") or "").partition("<p>")
        head = text_of(first)
        parts = [x for x in re.split(r"\s*\|\s*|\s+[\u2014\u2013]\s+", head) if x]
        if len(parts) < 2:
            continue
        rest = [x for x in parts[1:] if not re.match(r"https?://|[$€£]", x)]
        rest += re.findall(r"\(([^)]*)\)", parts[0])  # "Acme (Remote US)"
        roles = [x for x in rest if ROLE.search(x)]
        places = [x for x in rest if x not in roles and (PLACE.search(x) or US.search(x))]
        roles = list(dict.fromkeys(roles + _body_roles(body)))[:MAX_ROLES]
        out.append(Posting(title=" | ".join(roles) or head, source="hn", id=str(c["id"]),
                           company=re.sub(r"\s*\(.*|\s+https?://\S+", "", parts[0]).strip(),
                           url=f"https://news.ycombinator.com/item?id={c['id']}",
                           locations=places, salary=salary_in(head), posted=_day(c.get("created_at"))))
        out[-1].remote = "remote" in " ".join(out[-1].locations).lower()
    return out


def cards(rows, source="mygreenhouse"):
    """Postings from what the browser read: MyGreenhouse cards ({href, text}: the card's innerText,
    title, company, work type and places, salary, then "Posted · 2 weeks ago • Applied · Last week"),
    or posting-shaped objects ({title, url, company, locations, ...}) read from a careers page."""
    out = []
    for r in rows:
        if "title" in r:
            out.append(Posting.of(r, source))
            continue
        m = re.search(r"/jobs/([\w-]+)/(\d+)", r.get("href", ""))
        text = r.get("text") or ""
        lines = [l.strip() for l in (text.splitlines() if "\n" in text else text.split(" | ")) if l.strip()]
        if lines and re.fullmatch(r"[A-Z]", lines[0]):  # the company's initial, shown where a logo is missing
            lines.pop(0)
        if not m or len(lines) < 2:
            continue
        status = next((l for l in lines if l.startswith("Posted")), "")
        places = [l for l in lines[2:] if l != status and not salary_in(l)]
        out.append(Posting(title=lines[0], company=lines[1], source=source, id=m[2],
                           url=f"https://job-boards.greenhouse.io/{m[1]}/jobs/{m[2]}", locations=places,
                           remote="Remote" in places, salary=next(filter(None, map(salary_in, lines)), ""),
                           posted=re.sub(r"^Posted\s*·\s*|\s*•.*", "", status),
                           drop="applied" if re.search(r"\bApplied\b", status) else ""))
    return out


SOURCES = {"greenhouse": greenhouse, "lever": lever, "ashby": ashby, "smartrecruiters": smartrecruiters,
           "workable": workable, "workday": workday, "amazon": amazon, "oracle": oracle,
           "eightfold": eightfold, "apple": apple, "hn": hn, "himalayas": himalayas}
CROSS = {"hn", "himalayas", "amazon", "oracle", "apple"}  # need no slug (amazon, oracle and apple have defaults)
