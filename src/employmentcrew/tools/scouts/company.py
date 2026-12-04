"""Find a company's careers page from any URL it has, and the ATS board behind it.

`find(url)` tries the URL itself, then the links on each page it reads whose text or href looks like
careers (careers, jobs, join, work with us), then <origin>/careers and /jobs, and stops at the first
page whose HTML names a known board. A page that loads its board by script names none; then a board
named after the domain is tried on Greenhouse, Lever and Ashby. With no board, `board` is None and
the browser has to read the careers page.
"""
import re
from urllib.parse import urldefrag, urljoin, urlsplit

from employmentcrew.tools.scouts import fetch

ATS = [
    ("greenhouse", r"greenhouse\.io/embed/job_board(?:/js)?\?(?:[^\"'\s<>]*?&(?:amp;)?)?for=([\w-]+)"),
    ("greenhouse", r"(?:job-)?boards(?:\.eu)?\.greenhouse\.io/([\w-]+)"),
    ("greenhouse", r"boards-api\.greenhouse\.io/v1/boards/([\w-]+)"),
    ("lever", r"jobs(?:\.eu)?\.lever\.co/([\w.-]+)"),
    ("lever", r"api\.lever\.co/v0/postings/([\w.-]+)"),
    ("ashby", r"jobs\.ashbyhq\.com/([\w.%-]+)"),
    ("ashby", r"api\.ashbyhq\.com/posting-api/job-board/([\w.%-]+)"),
    ("workday", r"([\w-]+\.wd\d+)\.myworkdayjobs\.com/(?:[a-z]{2}-[A-Z]{2}/)?([\w-]+)"),
    ("smartrecruiters", r"(?:jobs|careers)\.smartrecruiters\.com/([\w-]+)"),
    ("workable", r"apply\.workable\.com/([\w-]+)"),
    ("oracle", r"([\w-]+\.fa\.[\w-]+)\.oraclecloud\.com/hcmUI/CandidateExperience/[a-z]{2}(?:-[A-Z]{2})?/sites/([\w-]+)"),
]
NOT_SLUG = {"embed", "api", "j", "v0", "v1", "static", "assets", "wday", "js", "css"}
CAREERS = re.compile(r"(?i)career|\bjobs?\b|join[-\s]?(?:us|the[-\s]team|our[-\s]team)|work[-\s]?(?:with|for)[-\s]?us|open[-\s](?:roles|positions)|hiring")
NEVER = re.compile(r"(?i)linkedin\.com|glassdoor\.|indeed\.|facebook\.com|twitter\.com|x\.com/|mailto:")
LINK = re.compile(r"<a\b[^>]*?href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", re.I | re.S)
MAX_PAGES = 8


def detect(markup: str):
    """(source, slug) for the first board the HTML or URL names, or None."""
    for source, pattern in ATS:
        for m in re.finditer(pattern, markup):
            if not NOT_SLUG & set(m.groups()):
                return source, "/".join(m.groups())
    return None


def careers_links(markup: str, base: str) -> list:
    return [urldefrag(urljoin(base, href))[0] for href, text in LINK.findall(markup)
            if (CAREERS.search(href) or CAREERS.search(re.sub(r"<[^>]+>", " ", text))) and not NEVER.search(href)
            and urljoin(base, href).startswith("http")]


JOBLIKE = re.compile(r"(?i)jobs|open|position|role|opening|search")
PROBES = [("greenhouse", "https://boards-api.greenhouse.io/v1/boards/{}"),
          ("lever", "https://api.lever.co/v0/postings/{}?mode=json&limit=1"),
          ("ashby", "https://api.ashbyhq.com/posting-api/job-board/{}")]


def guess(url: str, get=fetch):
    """A board named after the domain (cribl.io -> greenhouse:cribl), for pages that load it by script."""
    name = re.sub(r"^(?:www|careers|jobs)\.", "", urlsplit(url).netloc).split(".")[0]
    for source, probe in PROBES:
        try:
            get(probe.format(name))
            return source, name
        except Exception:  # 404: no board by that name on this ATS
            continue
    return None


def find(url: str, get=lambda u: fetch(u, raw=True), probe=fetch) -> dict:
    """{careers_url, board ("source:slug" or None), found ("url", "page" or "name")}."""
    if "://" not in url:
        url = "https://" + url
    if hit := detect(url):
        return {"careers_url": url, "board": ":".join(hit), "found": "url"}
    origin = "{0.scheme}://{0.netloc}".format(urlsplit(url))
    queue, seen, careers = [url], set(), None
    while queue and len(seen) < MAX_PAGES:
        page = next((u for u in queue if JOBLIKE.search(u)), queue[0])  # job-like links first
        queue.remove(page)
        if page.rstrip("/") in seen:
            continue
        seen.add(page.rstrip("/"))
        try:
            markup = get(page)
        except Exception:  # a dead link or a refusal; try the next candidate
            continue
        if CAREERS.search(page) and (careers is None or ("career" in page) > ("career" in careers)):
            careers = page
        if hit := detect(markup):
            return {"careers_url": page, "board": ":".join(hit), "found": "page"}
        queue += careers_links(markup, page)
        if page == url:
            queue += [origin] * (url.rstrip("/") != origin) + [origin + "/careers", origin + "/jobs"]
    hit = guess(url, probe)
    return {"careers_url": careers or url, "board": ":".join(hit) if hit else None, "found": "name" if hit else None}
