"""Indeed, read from the owner's Indeed mail (donotreply@match.indeed.com), never from indeed.com.

Indeed sends two templates, and a message is read by the one it matches:

- **Job match**: one job ("<Title> @ <Company>" in the subject). The plain text gives the title,
  company, place and "Salary: ..." between a "Hi <NAME>" note and "View job: <link>", followed by
  "Apply now" and "Do you want more jobs like this? No / Maybe / Yes" links; the HTML part adds a
  "Job description preview" paragraph the plain text drops, so the scout saves `html` for these.
  The links go through cts.indeed.com, whose path is gzipped JSON naming the real target
  (www.indeed.com/rc/clk?jk=<job key>); the job key gives the posting's own URL,
  https://www.indeed.com/viewjob?jk=<key>.
- **Digest**: "<Title> at <Company> in <Place> and N more new jobs". Each job is a block, then its
  link on a line of its own: title, "Company - Place", pay, markers ("Easily apply", "Responsive
  employer"), and a one-line snippet ending in "…". The links are sponsored-ad redirects
  (indeed.com/pagead/clk) that carry no job key, so the link is kept whole.

Every posting is a lead: Tailor traces it to the employer's own posting before anyone applies.
"""
import hashlib
import re
from datetime import date

from employmentcrew.tools.scouts import Posting, mail, salary_in

LINK = re.compile(r"https?://\S*indeed\.com/\S+")
MARKER = re.compile(r"(?i)^(?:easily apply|responsive employer|urgently hiring|hiring multiple candidates|new|"
                    r"actively hiring|employer active.*|posted .*|just posted|today)$")
END = re.compile(r"(?i)^(?:salaries estimated|¹|¹|©|do you want to get more jobs|keep your indeed profile)")


def alerts(messages, today: date | None = None) -> list:
    out, seen = [], set()
    for m in messages:
        body = m["body"] if isinstance(m, dict) else m
        page = m.get("html", "") if isinstance(m, dict) else ""
        subject = m.get("subject", "") if isinstance(m, dict) else ""
        found = _match(body, page, subject, today) if re.search(r"(?m)^View job:\s*https?://", body) \
            else _digest(body, today)
        for p in found:
            if p.id not in seen:
                seen.add(p.id)
                out.append(p)
    return out


def _target(link: str) -> tuple:
    """(url, id) for a job link: the viewjob URL when a job key can be found, else the link itself."""
    real = mail.cts_target(link) or link
    jk = mail.query(real, "jk") or mail.query(real, "vjk")
    if jk:
        return f"https://www.indeed.com/viewjob?jk={jk}", jk
    return link, "indeed-" + (mail.query(link, "jrtk").rsplit("-", 1)[-1] or hashlib.sha1(link.encode()).hexdigest()[:12])


def _place_bits(places: list) -> tuple:
    return places, any("remote" in p.lower() for p in places)


def _match(body: str, page: str, subject: str, today) -> list:
    lines = [l.strip() for l in body.splitlines()]
    view = next(i for i, l in enumerate(lines) if re.match(r"View job:\s*https?://", l))
    link = lines[view].split(":", 1)[1].strip()
    # the paragraphs before the link: the "Hi <NAME>" note, the job (title, company, place,
    # "Salary: ..."), then "Benefits:" and its list
    paras, cur = [], []
    for l in lines[:view] + [""]:
        if l:
            cur.append(l)
        elif cur:
            paras.append(cur)
            cur = []
    paras = [p for p in paras if not p[0].lower().startswith("benefits")]
    job = next((p for p in paras if any(l.lower().startswith("salary") for l in p)),
               paras[-1] if len(paras) > 1 else [])
    note = " ".join(l for p in paras if p is not job for l in p)
    # the pay as the mail writes it, "a year" or "an hour" and all, so the filter can tell them apart
    pay = next((re.sub(r"(?i)^salary:?\s*", "", l) for l in job if l.lower().startswith("salary")), "")
    fields = [l for l in job if not l.lower().startswith("salary")]
    if len(fields) < 2 and " @ " in subject:
        fields = subject.split(" @ ", 1)
    if not fields:
        return []
    title, company = fields[0], fields[1] if len(fields) > 1 else ""
    places, remote = _place_bits(fields[2:3])
    url, jid = _target(link)
    summary = _preview(page) or _preview(body) or note
    return [Posting(title=title, company=company, url=url, source="indeed", id=jid, locations=places, remote=remote,
                    salary=pay, posted=f"{today or date.today():%Y-%m-%d}", summary=summary)]


def _preview(text: str) -> str:
    """The "Job description preview" paragraph, from the HTML part or text already converted."""
    lines = (mail.html_text(text) if "<" in text else text).splitlines()
    try:
        i = next(i for i, l in enumerate(lines) if l.strip().lower() == "job description preview")
    except StopIteration:
        return ""
    keep = []
    for l in lines[i + 1:]:
        if re.match(r"(?i)^learn more\b", l.strip()):
            break
        keep.append(l.strip())
    return " ".join(keep).strip()


def _digest(body: str, today) -> list:
    out, block = [], []
    for raw in body.splitlines():
        line = raw.strip()
        if END.match(line):
            break
        if LINK.fullmatch(line):
            if (p := _block(block, line, today)) is not None:
                out.append(p)
            block = []
        elif line:
            block.append(line)
    return out


def _block(block: list, link: str, today) -> Posting | None:
    # read from the end: the snippet, then markers and pay, then "Company - Place", then the title;
    # a greeting or the "Jobs are based on ..." line can lead the first block
    at = len(block) - 1
    if at >= 0 and (block[at].endswith(("…", "...")) or len(block[at]) > 100):
        at -= 1
    while at >= 0 and (MARKER.match(block[at]) or salary_in(block[at])):
        at -= 1
    if at < 1 or " - " not in block[at]:
        return None
    title = block[at - 1]
    company, _, place = block[at].rpartition(" - ")
    after = block[at + 1:]
    pay = next((l for l in after if salary_in(l)), "")
    easy = any(re.match(r"(?i)^easily apply$", l) for l in after)
    summary = " ".join(l for l in after if not MARKER.match(l) and not salary_in(l))
    url, jid = _target(link)
    places, remote = _place_bits([place.strip()] if place.strip() else [])
    p = Posting(title=title, company=company.strip(), url=url, source="indeed", id=jid, locations=places,
                remote=remote, salary=pay, posted=f"{today or date.today():%Y-%m-%d}", summary=summary)
    if easy:
        p.flags.append("easy-apply")
    return p
