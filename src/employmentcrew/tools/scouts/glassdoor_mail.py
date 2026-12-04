"""Glassdoor, read from the owner's Glassdoor mail (noreply@ and info@glassdoor.com) as well as in Chrome.

Gmail turns Glassdoor's HTML into a plain text where each job card is one markdown link whose
label is the card's table cells: `[| || Company || Title || Place || Pay || 84% || Excellent ... |](url)`,
the url carrying `jobListingId=<id>`. The posting's own Glassdoor page is
https://www.glassdoor.com/job-listing/j?jl=<id>. Two templates have been seen (2026-10-29):

- **Job matches** ("Now hiring: <Title> at <Company>"): one card, the best match, and a
  "Review N new matches" link to the rest, which the mail does not list ("You matched with new
  roles at A, B, C and 4 more"). The rest are a lead to read in Chrome on Glassdoor's matches page:
  `more()` returns that link, the count and the companies the mail names.
- **Job activity** ("<Company> and <Company>: Apply Now"): the jobs the owner recently viewed,
  each card's company cell ending in its rating ("Springfield Schools 3.9 ★"). Kept postings are
  flagged `viewed`; community posts in the same mail have no jobListingId and are skipped. Some
  cards (2026-11-03) put the title first and "Company - Place" second: `| Title |Initrode
  Credit - Capital City, CA| $249K - $361K |`, read by `TITLE_FIRST`.

Since 2026-11 a third template, **Jobs for you** ("<Title> role at <Company>: you would be a great
fit!"), arrives as plain text with no markdown: each card is one line `<label>: <url>`, the label's
cells run together with no separator, `Company 3.7 ★TitleBellevue, WA$264K - $380K (Employer est.)Easy
Apply5d`. `line_cards()` splits it from the edges: trailing badges and age, then pay, then the place
(Remote, or "City, ST" starting at a lower-to-upper join), then the company, cut at its rating, at
a name the mail's intro lists ("See the latest roles at A, B and more"), or at the first join.

Since 2026-11 a fourth, **superMatch** (info@glassdoor.com, "<NAME>, your top job matches are in" or
"You're an 84% match for <Company>"), is plain text with one cell per line: the company, the title,
the place, the pay, then the match score, its word, "Job match", the rating and "Company rating",
and the card's link in angle brackets, `<https://www.glassdoor.com/recruiter/link/matches?...jobListingId=<id>>`,
followed by "Review N new matches". `block_cards()` reads it; `more()` reports the rest.

The older cards carry no posting age; a Jobs-for-you card's "5d" sets `posted`. Every posting is a lead: Tailor traces it to the employer's own
posting before anyone applies.
"""
import re
from datetime import date, timedelta

from employmentcrew.tools.scouts import Posting, mail, salary_in

CARD = re.compile(r"\[((?:[^\[\]]|\[[^\]]*\])*)\]\((https?://[^)\s]*glassdoor\.com/[^)\s]*jobListingId=(\d+)[^)\s]*)\)")
NOT_CELL = re.compile(r"(?i)^(?:\d{1,3}%|excellent|great|good|fair|job match|company rating|\d(?:\.\d)?\s*★|"
                      r"easy apply|new|\d+[dh]|hot)$")
RATING = re.compile(r"\s+\d(?:\.\d)?\s*★$")
MORE = re.compile(r"Review (\d+) new matches?\s*\[\]\((https?://[^)\s]+)\)")
LINE = re.compile(r"^(.*\S): (https?://\S*glassdoor\.com/\S*?[?&]jobListingId=(\d+)\S*)$", re.M)
BADGE = re.compile(r"(?:Easy Apply|Best Place to Work|Top Company|Hot|New|Actively hiring|Responsive employer)$")
AGE = re.compile(r"(\d{1,3})([dh])$|(\d{2,3})\+?d$")
PAY = re.compile(r"\$[\d.,]+[KkMm]?(?:\s?(?:-|–)\s?\$[\d.,]+[KkMm]?)?(?:\s?(?:/yr|/hr|Per Hour|Per Year))?"
                 r"(?:\s?\((?:Employer|Glassdoor) est\.\))?$")
REMOTE = re.compile(r"(?:Remote|United States|Hybrid)$")
CITY = re.compile(r"[A-Z][A-Za-z.'\- ]*, [A-Z]{2}$")
JOIN = re.compile(r"(?<=[a-z0-9)\]!?.])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")  # "TechnologySouth", "MSDGreenwood"
RATED = re.compile(r"^(.+?)\s\d(?:\.\d)?\s?★\s*(.+)$")  # "Globex\xa03.7 ★Senior ..."
INTRO = re.compile(r"See the latest roles at (.+?)(?:,? and more)?\.")
NAMED = re.compile(r"new roles\s*(?:\[\]\([^)]*\)\s*)?at (.+?)(?: and (\d+) more)?\.")
TITLE_FIRST = re.compile(r"^(.+?) - ((?:[A-Z][A-Za-z.'\- ]*, [A-Z]{2})|Remote|United States|Hybrid)$")
BLOCK = re.compile(r"<(https?://[^>\s]*glassdoor\.com/[^>\s]*[?&]jobListingId=(\d+)[^>\s]*)>")
BLOCK_MORE = re.compile(r">\s*Review (\d+) new matches?")
NOISE = re.compile(r"(?i)^(?:\d{1,3}%|excellent|great|good|fair|job match|company|rating|company rating|"
                   r"\d(?:\.\d)?\s*★?)$")


def alerts(messages, today: date | None = None) -> list:
    out, seen = [], set()
    for m in messages:
        body = m["body"] if isinstance(m, dict) else m
        viewed = bool(re.search(r"(?i)recently viewed jobs", body))
        for label, url, jl in CARD.findall(body):
            if jl in seen:
                continue
            cells = [c.strip() for c in label.split("|")]
            cells = [c for c in cells if c and not NOT_CELL.match(c)]
            if len(cells) < 2:
                continue
            seen.add(jl)
            company, title = RATING.sub("", cells[0]).strip(), cells[1]
            rest = cells[2:]
            if at := TITLE_FIRST.match(cells[1]):  # "| Title |Company - Place| Pay |" (2026-11-03)
                title, company, rest = cells[0], at[1], [at[2]] + rest
            pay = next((c for c in rest if salary_in(c)), "")  # "$210K – $290K/yr (Employer est.)"
            places = [c for c in rest if not salary_in(c)][:1]
            p = Posting(title=title, company=company, url=f"https://www.glassdoor.com/job-listing/j?jl={jl}",
                        source="glassdoor-alerts", id=jl, locations=places,
                        remote=any("remote" in c.lower() for c in places), salary=pay,
                        posted=f"{today or date.today():%Y-%m-%d}")
            if viewed:
                p.flags.append("viewed")
            out.append(p)
        for p in line_cards(m, today) + block_cards(m, today):
            if p.id not in seen:
                seen.add(p.id)
                out.append(p)
    return out


def _split_card(label: str, known: list) -> dict | None:
    """One Jobs-for-you label, its cells run together, peeled from the right then cut on the left."""
    rest, age = label.strip(), None
    while True:
        b, a = BADGE.search(rest), AGE.search(rest)
        if a and (a.start() == 0 or not rest[a.start() - 1].isdigit()):
            age = age or (int(a[1]) if a[2] == "d" else 0 if a[2] else int(a[3]))
            rest = rest[:a.start()].rstrip()
        elif b:
            rest = rest[:b.start()].rstrip()
        else:
            break
    pay = ""
    if (m := PAY.search(rest)) and salary_in(m[0]):
        pay, rest = m[0], rest[:m.start()].rstrip()
    place = ""
    if m := REMOTE.search(rest):
        place, rest = m[0], rest[:m.start()]
    else:
        for j in reversed([j.start() for j in JOIN.finditer(rest)]):
            if CITY.fullmatch(rest[j:]):
                j -= 2 if rest[max(0, j - 2):j] == "Mc" else 0
                place, rest = rest[j:], rest[:j]
                break
    company = title = ""
    if m := RATED.match(rest):
        company, title = m[1], m[2]
    else:
        name = next((k for k in sorted(known, key=len, reverse=True) if rest.startswith(k) and len(rest) > len(k)), "")
        cut = len(name) if name else next((j.start() for j in JOIN.finditer(rest)), 0)
        company, title = rest[:cut], rest[cut:]
    company, title = company.strip(), title.strip()
    if not company or not title:
        return None
    return {"company": company, "title": title, "place": place, "pay": pay, "age": age}


def line_cards(m, today: date | None = None) -> list:
    """The Jobs-for-you template's cards, one `<label>: <url>` line each (module docstring)."""
    body = m["body"] if isinstance(m, dict) else m
    sent = (m.get("date") or "")[:10] if isinstance(m, dict) else ""
    day = today or (date.fromisoformat(sent) if re.fullmatch(r"\d{4}-\d\d-\d\d", sent) else date.today())
    intro = INTRO.search(body)
    known = [c.strip() for c in re.split(r",\s*", intro[1])] if intro else []
    out = []
    for label, url, jl in LINE.findall(body):
        card = _split_card(label, known)
        if not card:
            continue
        posted = day - timedelta(days=card["age"]) if card["age"] is not None else day
        out.append(Posting(title=card["title"], company=card["company"],
                           url=f"https://www.glassdoor.com/job-listing/j?jl={jl}", source="glassdoor-alerts", id=jl,
                           locations=[card["place"]] if card["place"] else [],
                           remote="remote" in card["place"].lower(), salary=card["pay"], posted=f"{posted:%Y-%m-%d}"))
    return out


def block_cards(m, today: date | None = None) -> list:
    """The superMatch template's cards: one cell a line above each `<url>` (module docstring)."""
    body = m["body"] if isinstance(m, dict) else m
    out, start = [], 0
    for hit in BLOCK.finditer(body):
        lines = [l.strip() for l in body[start:hit.start()].splitlines()]
        start = hit.end()
        cells = [l for l in lines if l and not NOISE.match(l)]
        # the card's cells follow the last sentence ("... is a strong fit for your ... expertise.")
        last = max((i for i, c in enumerate(cells) if c.endswith(".")), default=-1)
        cells = cells[last + 1:]
        if len(cells) < 2:
            continue
        company, title, rest = cells[0], cells[1], cells[2:]
        pay = next((c for c in rest if salary_in(c)), "")
        places = [c for c in rest if not salary_in(c)][:1]
        out.append(Posting(title=title, company=company, url=f"https://www.glassdoor.com/job-listing/j?jl={hit[2]}",
                           source="glassdoor-alerts", id=hit[2], locations=places,
                           remote=any("remote" in c.lower() for c in places), salary=pay,
                           posted=f"{today or date.today():%Y-%m-%d}"))
    return out


def more(messages) -> list:
    """The match mails' "Review N new matches" links: [{"count", "listed", "companies", "url"}], the
    jobs a mail counts but does not list, to read on Glassdoor's matches page in Chrome."""
    out = []
    for m in messages:
        body = m["body"] if isinstance(m, dict) else m
        hit = MORE.search(body)
        if not hit and (b := BLOCK_MORE.search(body)):
            link = [u for u in BLOCK.finditer(body) if u.end() <= b.start() + 1][-1]
            hit = (None, b[1], link[1])
        if not hit:
            continue
        named = NAMED.search(body)
        companies = [c.strip() for c in re.split(r",\s*", named[1])] if named else []
        listed = len({jl for _, _, jl in CARD.findall(body)} | {jl for _, jl in BLOCK.findall(body)})
        url = re.sub(r"\?.*$", "", hit[2])
        out.append({"id": m.get("id", "") if isinstance(m, dict) else "", "count": int(hit[1]), "listed": listed,
                    "companies": companies, "url": url})
    return out
