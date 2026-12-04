"""Outreach: the people at a company the owner applied to who share some of the owner's history, what they
care about in public, a message they could send each, and the odds each replies.

Usage: employmentcrew outreach <command> --ws <path> [args]

  list [--company <name>] [--pending] [--unpicked] [--limit N] [--all]
                   open applications (applied, assessment, interviewing) grouped by company, newest
                   first, one JSON line per company: its newest folder (where outreach is written),
                   company, role, url, applied, the date of its last outreach run, the people its case
                   names, the slugs of the people the owner picked (`pick`, a list in the case's
                   order, null before they do), the folder they are in when an older one
                   (`outreach_folder`), and its other open folders under `also`. --company matches a
                   substring of the company or folder name, case ignored; --pending keeps companies
                   with no outreach yet;
                   --unpicked keeps researched companies with people and no pick, which wait on them,
                   not on Relate; --all keeps applications that were closed or rejected
  context          the owner's employers with dates, their schools, their publications, the partners and
                   customers state/outreach.yaml names under `related:`, and the LinkedIn ids cached
                   there: what "shared history" is measured against
  ids [kind:name=id ...] [unavailable:<slug> ...]
                   print the LinkedIn id cache, or set entries in it (company:Acme=1234,
                   school:"State University"=5678); a company id is read once, never again.
                   `missing` names each bank employer with no id and no `unavailable:` entry in
                   state/outreach.yaml; unavailable:<slug> records a slug LinkedIn has no page for, dated
  merge <folder> <dump>... [--approved <date>]
                   the LinkedIn dumps (flows/browser/linkedin-*.js through dump.js, KEY '__outreach')
                   folded one record per person into <folder>/outreach/linkedin.json, each with the
                   searches that found them, their profile, experience and education lines; the raw
                   records go to <ws>/evidence/<date>/linkedin-<company>.jsonl. `not_rendered` names
                   each search page with no cards that never showed "No results found";
                   `degree_conflicts` each person whose card and profile disagree on the degree (the
                   card's stands, and the scorer says so)
  emails --domain <d> [--github <org>] [--repos N] [--name "First Last"]
                   the address pattern a domain's own people publish: the commit authors on the
                   domain in the org's most recently pushed public repositories, tallied by pattern
                   (first@, first.last@, flast@...), with examples and their commit URLs. "inferred"
                   needs 5 or more examples and one pattern at 75% or more; otherwise "weak". The
                   org's own profile (blog, email, verified domain, public repos, last push) comes
                   first: `org_status` is "org unconfirmed" when none of them names the domain. --name
                   applies the pattern to one person. Reads GitHub's public API only (GITHUB_TOKEN
                   raises its rate limit); never probes, verifies or sends to an address. Saved to
                   <ws>/evidence/<date>/emails-<domain>.json
  score [<file>]   score one person record (a people/<slug>.json, or JSON on stdin) and print the
                   factors behind the estimate
  page <url> <word>...
                   fetch one public page (a speakers list, a team page, a press release), turn it into
                   lines of text and print each line holding a word, in brackets, between the line
                   before and the line after (a card's name, title and company); the whole text goes to <ws>/evidence/<date>/page-<host>-<n>.txt.
                   Reads every name on the page, where a summary samples
  relate <folder> ok|blocked [--kind linkedin|chrome|budget] [--pages search,profile,company] [--approved <date>]
                   record whether Relate ran at this company (outreach/relate.json); render and list
                   count a company done only when Relate ran. `ok` warns when map.md's recruiter
                   lead was never searched
  candidates <folder>
                   a provisional, scored record in outreach/candidates/ for every card a leaders or
                   name search returned and every first-degree card; Relate adds what it knows
                   (relevance, segment, shared) to each, reruns it, and chooses from the list. Each
                   saved experience line is matched against their employers and every `related` entry,
                   customers included, for a provisional `shared` entry with their dates
  budget <folder>  the LinkedIn pages left at the company (6 searches, 14 profile pages across every
                   run), and map.md's leads (`recruiter:` and `name:` lines) no search has reached;
                   Relate reads it first and stops at zero
  render <folder>  score every <folder>/outreach/people/*.json; write targets.json and targets.md.
                   Without a pick, targets.md is the ranked case the owner picks one person from;
                   with outreach/pick.json, it leads with `## Write to` (each pick in the case's
                   order, the introduction to one first when a contact's `intro_for` names them, and
                   with two picks or more one a week, the higher-ranked first) and lists the rest
                   under `## Others found`, research only; a pick whose record is gone or was dropped
                   by Verify is no pick. targets.json carries `picks` (slugs, in that order) and
                   `intros` ({pick: contact}), and `pick` and `intro` for the first of them. A draft
                   `pick` archived still decides its person's opener, so picking moves no estimate.
                   InMail targets past state/outreach.yaml's `linkedin: {tier, inmail_credits_month}`
                   across the open applications (a picked folder's picks alone) are marked "needs
                   credits"; unset, it asks. At 200 people or fewer with no `chain:` in map.md, the
                   CEO, CTO and founders are the hiring chain. A draft's `variant:` shows in its row
  pick <folder> <slug> [<slug> ...]
                   the owner's one person at this application, or each one they name (owner,
                   2026-11-10): writes outreach/pick.json {picks: [{slug, name}], date, by: owner}
                   (an older {slug, name, date, by} still reads as one pick), moves every other draft
                   to outreach/archive/alternates-<date>/ (never deleted or overwritten; a name taken
                   there gets .2, .3) except each pick's and its introduction contact's, brings a
                   pick's draft back from the newest alternates archive when it sits there, renders
                   again and prints what it kept and moved, with each pick's `intro`. Picking again
                   replaces the set. A person is known by the slug targets.json shows (the record's
                   own, else its file's stem); refuses, slug by slug, one no record carries and a
                   record Verify dropped, and a contact named beside the person they introduce. The
                   introduction contact is a record Verify kept whose `intro_for` names the pick
  check <folder> [<slug>...]
                   gate the drafts in <folder>/outreach/drafts/: lengths per channel, fact ids that
                   exist in the bank, figures the bank holds, no em or en dash, no personal-domain
                   address, a source for every opener and interest, nothing from a private category,
                   an opener read from a summary or title (`opener.read`) never called the reason or
                   quoted back, a title with no military, identity-group or affinity fragment, no 2nd
                   degree without a mutual connection unless the card says 2nd; a warning, not a
                   failure, for the bank's in-house terms to a reader with no engineering title. With
                   no slug, the (company) row's `one-per-application` fails drafts for anyone but the
                   picks and the contacts who introduce them, or, before a pick, for more than one
                   person (a target and the introduction to them count as one), and with two drafts
                   or more it checks they don't open or read alike. Each pick's draft must exist; a
                   pick.json naming a record that is gone or was dropped fails `one-per-application`
  outcome <folder> <slug> <sent|replied|no-reply|bounced> [--date YYYY-MM-DD] [--channel <c>]
                   record what happened to one message, in <folder>/outreach/outcomes.json, with
                   the A/B arm it went out in: the draft's `variant:` at the send, copied to every
                   later outcome
  calibrate        sent and replied by estimate band across every folder, against the estimate
  variants         sent and replied per A/B arm (a draft's `variant:` when the message went out)
                   across every folder, a bounce left out; an arm under 20 sends reads "too few to compare"

Estimates are priors, not measurements, until `calibrate` has outcomes to compare them with.
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

import yaml

from employmentcrew.tools import workspace

OPEN = ("applied", "assessment", "interviewing", "offer")
CAP = 0.65
WARM = 0.30            # a reply in a thread a mutual contact opened, before relevance and seniority
VIA_INTRODUCES = 0.6   # the share of contacts who answer and then make the introduction (a prior)
CACHE = "state/outreach.yaml"

# Channel limits. LinkedIn caps a connection note at 200 characters on a free account and InMail
# at 1,900; the crew holds InMail to 600 because a short note is the one that gets read.
EMAIL_WORDS = (70, 130)
SUBJECT_CHARS = 70
INMAIL_CHARS = 600
NOTE_CHARS = 200
MESSAGE_CHARS = 600
# The owner's ruling (2026-11-09): a fixed page budget per company, across every run there.
BUDGET = {"search": 6, "profile": 14}

PERSONAL_DOMAINS = ("gmail.com", "googlemail.com", "yahoo.", "hotmail.", "outlook.com", "live.com", "icloud.com",
                    "me.com", "mac.com", "aol.com", "proton.me", "protonmail.", "fastmail.", "hey.com")
# Military and veteran status, which EEO paragraphs list as protected. Only with
# a military word: "a 20-year infrastructure veteran" and "a veteran of three startups" are careers,
# not a status.
_MILITARY = (r"veteran status|military service|"
             r"(?:military|army|navy|marine|marine corps|air force|coast guard|combat|disabled|U\.?S\.?) veterans?|"
             r"(?:former|ex-)\s*(?:marine|soldier|sailor|airman|paratrooper)s?|USMC|USAF|"
             r"served (?:\w+ ){0,3}in the (?:U\.?S\.? |United States )?"
             r"(?:army|navy|marines?|marine corps|air force|coast guard|military)|"
             r"(?:army|navy|marines?|marine corps|air force|coast guard)\s*\(?retired\)?|"
             r"retired (?:U\.?S\.? )?(?:army|navy|marine|air force|coast guard)|"
             r"thank(?:s| you) for your service|"
             r"your service in the (?:U\.?S\.? |United States )?(?:army|navy|marines?|marine corps|air force|coast guard|military)")
# Identity groups and a person's own job search, named as such in a headline.
_GROUPS = r"ERG|employee resource group|affinity group|LGBTQ\w*|pride network|sexual orientation|open to work"
# Never an opener, never a line in a draft: family, home, health, faith, politics, money, looks.
PRIVATE = re.compile(r"\b(wife|husband|spouse|partner's|kids?|children|daughter|son's|baby|pregnan\w*|divorc\w*|"
                     r"funeral|passed away|cancer|diagnos\w*|illness|surgery|rehab|sobriety|church|mosque|synagogue|"
                     r"faith|religio\w*|prayer|democrat\w*|republican\w*|maga|liberal|conservative|abortion|"
                     r"net worth|salary|mortgage|home address|neighbou?rhood|lives in|house in|weight loss|"
                     r"ethnicit\w*|disabilit\w*|" + _GROUPS + "|" + _MILITARY + r")\b", re.I)
# The part of PRIVATE a job title can carry. The rest is prose: "Head of Mortgage Engineering" and
# "Senior Engineer, Disability Insurance Platform" are jobs at a fintech or an insurer.
TITLE_PRIVATE = re.compile(r"\b(?:" + _GROUPS + "|" + _MILITARY + r")\b", re.I)
# Pages about a person the crew never opens or cites: contact lookups, people-search sites and
# org-chart aggregators (critique, 2026-11-10: three records cited them, one carried an ERG detail).
BROKERS = re.compile(r"(rocketreach|zoominfo|apollo\.io|contactout|lusha|signalhire|seamless\.ai|kaspr|hunter\.io|"
                     r"powertofly|village\.ai|theorg(?:\.com)?\b|icebreaker|spokeo|whitepages|beenverified|peoplefinder|"
                     r"radaris|truepeoplesearch|fastpeoplesearch|clustrmaps|nuwber|idcrawl|crunchbase\.com/person|"
                     r"datanyze|leadiq|cognism|adapt\.io|getprospect|uplead|fame\.so|fame\.com)", re.I)
# A domain without a scheme, with or without a path, as a note cites a page ("theorg.com/org/acme/...",
# "title confirmed on theorg.com"): a read cited that way slipped past a gate that looked only for https://.
BARE = re.compile(r"\b(?:[a-z0-9-]+\.)+(?:com|co|io|ai|so|net|org|app|us)\b(?:/[^\s)\]\"'>]*)?", re.I)
# A clause that says the page was not opened: naming a site left unread is not a citation.
NOT_OPENED = re.compile(r"(?:\bnot|\bnever|n[’']t)\s+(?:\w+\s+){0,2}?(?:open|read|use|cite|visit|consult|check)\w*\b|"
                        r"\bwithout (?:open|read|visit)\w*|\bunopened\b|\bleft (?:it )?(?:unread|unopened)\b", re.I)
# Headline fragments that describe a person by faith, family or an affinity group rather than a job
# (a card's "Acme | Army Veteran" went into a record's title). A title
# copied off a card leaves them out; PRIVATE covers military and veteran status.
AFFINITY = re.compile(r"\b(?:(?:she|he|they)/(?:her|him|them|hers|his|theirs)\b(?:/\w+)?|"
                      r"(?:proud|devout) (?:\w+ )?(?:christian|catholic|muslim|jew|jewish|hindu|sikh|buddhist|mom|dad|"
                      r"mother|father|parent|immigrant|latin[aox]|veteran)s?|"
                      r"follower of (?:christ|jesus)|christ[- ]follower|child of god|god first|"
                      r"(?:women|black|latin[aox]s?|queer|asian|hispanic|indigenous) in (?:tech|ai|stem|engineering|data|"
                      r"cloud|computing|security)|"
                      r"first[- ]gen(?:eration)? (?:college|american|immigrant|student|graduate)\w*|"
                      r"(?:mom|dad|mother|father|parent) of\b|girl dad|boy mom|dog (?:mom|dad))", re.I)
# The bank's in-house compounds, which a reader who doesn't build software can't parse
# ("no must-fix binds until a second reviewer reproduces the fault" to a former chief of
# staff). Compounds only: "binds", "crews" and "the base" alone are ordinary English.
JARGON = re.compile(r"\b(?:must-fix(?:es)?(?:\s+binds)?|nothing binds|fails? on the base|agent crews)\b", re.I)
# A record title that says the reader builds software, to whom the bank's terms may go unchanged.
ENGINEERING = re.compile(r"\b(?:engineer\w*|eng|CTO|chief technolog(?:y|ical) officer|chief technical officer|architect\w*|"
                         r"developer\w*|development manager|researchers?|research scientists?|technical staff|SWE|MTS)\b", re.I)
# A recruiter for engineers is not an engineer ("Engineering Recruiter", "Talent Partner, Engineering").
RECRUITING = re.compile(r"\b(?:recruit\w*|talent|sourc(?:er|ing)|people partner|HR business partner)\b", re.I)
# The seat the leaders rule reads: the CEO, the CTO or a founder, at the start of the headline's first
# piece. A headline that mentions one is not one: "Chief of Staff to the CEO", "Field CTO",
# "Office of the CTO", "ex-CEO of Acme", "2x Founder".
CHAIN_TITLE = re.compile(r"^(?:founding\s+)?(?:co[- ]?founder|founder|ceo|cto|chief (?:executive|technology|technical) officer)"
                         r"\b(?!\s+(?:in residence|emeritus))", re.I)
NOT_THE_SEAT = re.compile(r"\b(?:to|of) the\b|\bex-|\bformer\b|\b\d+x\b|\bin residence\b|\badvis[eo]r\b", re.I)
SMALL = 200            # the leaders rule and the executive discount part here
TINY = 50              # the cold base rises to 5% here (a prior)
SAMPLE = 20            # outcomes before a prior is tested, and sends before an A/B arm is compared
# LinkedIn's mask for a member whose name it hides, and the degree a card name can carry.
MASKED = re.compile(r"^\s*LinkedIn Member\s*$", re.I)
DEGREE_TAIL = re.compile(r"\s*[•·]\s*(1st|2nd|3rd\+?).*$")
# The day `opener.read` began: a specific opener on a record merged since says how far its source was
# read, and one that doesn't is not taken as read on its page.
READ_SINCE = "2026-11-10"
# The first full day linkedin-profile.js read the degree from the profile's header alone (79ea53e
# landed 2026-11-10 at 04:25, after that day's reads).
HEADER_SINCE = "2026-11-11"


def _undated(kind, what=None) -> bool:
    """An interest with no date of its own, whose date would be the day it was read: a kind that says
    about, headline, bio or undated ("linkedin About", "headline (LinkedIn)", "bio, conference page"),
    or exactly profile or title ("talk title" is a talk's); with no kind, a `what` that says it is an
    About line, a headline or a bio."""
    k = str(kind or "").strip().lower()
    if k:
        if k in ("profile", "title") or re.search(r"\bundated\b", k):
            return True
        return bool(re.search(r"\b(about|headline|bio)\b", k)) and not APPEARANCE.match(k)
    w = str(what or "")
    return bool(re.search(r"\bAbout\b(?=\s*(?:line|section|page|:))|^About\b|(?i:\b(?:headline|bio)\b)", w)) \
        and not APPEARANCE.search(w)


# A public appearance: what a dated interest must be to count as recency, and what an opener
# resting on a title or summary must not pretend to have heard.
APPEARANCE = re.compile(r"\b(talks?|keynotes?|podcasts?|episodes?|panels?|webinars?|interviews?|fireside|sessions?|posts?|"
                        r"articles?|blog|essays?|papers?|videos?|livestreams?|spoke|wrote|guest|conversations?|"
                        r"presentations?|newsletters?)\b", re.I)
HEARD = re.compile(r"\b(talks?|keynotes?|podcasts?|episodes?|panels?|webinars?|interviews?|fireside|sessions?|videos?|"
                   r"livestreams?|conversations?|presentations?|lectures?|recordings?)\b|youtu\.?be|vimeo|spotify|"
                   r"/(?:podcasts?|episodes?|talks?|videos?|webinars?)\b", re.I)
# An opener read from a title or a snippet can't be the reason they write, nor be quoted back to them
# ("your podcast conversation ... is why I'm writing", the episode unheard).
WHY_WRITING = re.compile(r"\b(is|was) (?:the reason |why )(?:I[’']m|I am|I was) (?:writing|reaching out|getting in touch)|"
                         r"\bwhy I[’']m (?:writing|reaching out)\b|\bthe reason (?:I[’']m|I am) (?:writing|reaching out)\b|"
                         r"\bI(?:[’']m| am) (?:writing|reaching out|getting in touch) because\b|"
                         r"\bwhy I (?:wanted|want|decided) to (?:write|reach out|get in touch)\b|"
                         r"\b(?:made|led|prompted|moved|got) me (?:to )?(?:write|reach out|get in touch)\b|"
                         r"\bprompted (?:this|my (?:note|message))\b|"
                         r"\bmy reason for (?:writing|reaching out)\b", re.I)
# Words too common to tie a sentence to an opener's topic.
COMMON = {"your", "you're", "about", "with", "from", "that", "this", "these", "those", "have", "been", "their", "they",
          "them", "what", "when", "where", "which", "while", "would", "could", "should", "there", "here", "into", "over",
          "more", "most", "some", "such", "than", "then", "very", "just", "also", "work", "role", "team", "years", "year",
          "time", "want", "like", "will", "said", "says", "talk", "talking", "writing", "reach", "line", "lines"}
QUOTE_BACK = re.compile(r"\byou (?:argued|said|wrote|noted|observed|pointed out|made the point|put it|called it|described)\b|"
                        r"\byour (?:point|argument|claim|remark|observation|line) (?:that|about)\b|"
                        r"\bas you (?:said|put it|argued|noted)\b|\bin your (?:own )?words\b|"
                        r"[\"“][^\"”\n]{3,}[\"”],? (?:as )?you (?:said|wrote|put it|argued|called it)\b", re.I)
# Sales-intelligence and lead-gen sources: never a source for a name, a size or an address, so
# map.md and discovery.md leave their names out entirely (critique, 2026-11-10). theorg stays out
# of this list: Map may name it beside a "title unconfirmed".
SALESINTEL = re.compile(r"\b(Revelio|LeadIQ|Autobound|ZoomInfo|RocketReach|Apollo\.io|Lusha|Growjo|Owler|Zippia|Clay\.com|"
                        r"Seamless\.ai|SignalHire|ContactOut|GlobalData|TipRanks|Datanyze|Cognism|UpLead|Kaspr|PowerToFly)\b", re.I)
# Openers a reader has seen a thousand times; a draft that leans on one reads as a template.
STOCK = re.compile(r"(I hope this (email |message |note )?finds you|I came across your profile|I wanted to reach out|"
                   r"pick your brain|quick call|touch base|circle back|synerg\w+|I'd love to connect|"
                   r"thought leader|excited to|with (real|great|keen) interest|really resonated|caught my eye|"
                   r"(liked|enjoyed|loved) your (post|article|talk|piece|line|session)|with interest|"
                   r"I (saw|noticed) (that )?you (spoke|posted|wrote|presented))", re.I)
DASHES = re.compile(r"[—–]")
URL = re.compile(r"(?:https?://|www\.)[^\s)\]\"'>]+", re.I)
FIGURE = re.compile(r"(?<![\w.])(?:\$?\d[\d,.]*(?:\s?(?:M|K|MM|ms|x|%|\+))+|\$\d[\d,.]*)")


def _ws(argv):
    ws_arg = None
    if "--ws" in argv:
        i = argv.index("--ws")
        ws_arg, argv = argv[i + 1], argv[:i] + argv[i + 2:]
    return workspace.root_of(ws_arg), argv


def _opt(argv, name, default=None):
    if name in argv:
        i = argv.index(name)
        return argv[i + 1], argv[:i] + argv[i + 2:]
    return default, argv


def _log(ws: Path) -> list:
    raw = json.loads((ws / workspace.LOG).read_text())
    return raw if isinstance(raw, list) else raw["applications"]


def _facts(ws: Path) -> dict:
    return yaml.safe_load((ws / workspace.FACTS).read_text()) or {}


def _cache(ws: Path) -> dict:
    f = ws / CACHE
    return (yaml.safe_load(f.read_text()) or {}) if f.exists() else {}


def _folder(ws: Path, name: str) -> Path:
    """An application folder by its name under applications/, a path to it, or a path inside it
    (its outreach/ folder, or "." from there). `merge .` once wrote applications/outreach/."""
    apps = (ws / "applications").resolve()
    p = Path(name).expanduser()
    if not p.is_absolute():
        here = (Path.cwd() / p).resolve()
        p = here if apps in here.parents else ws / "applications" / re.sub(r"^applications/", "", name)
    p = p.resolve()
    while p.parent != apps and apps in p.parents:
        p = p.parent
    if p.parent != apps or not p.is_dir():
        raise SystemExit(f"not an application folder: {name} (name one under {apps})")
    return p


# ---- list and context -------------------------------------------------------------------------

def open_apps(ws: Path, company: str | None = None, everything: bool = False) -> list:
    """Open applications grouped by company, newest first: one row per company, its newest folder
    first (where the outreach is written) and the others under `also`, since the people are the
    same whichever of its roles they applied for."""
    groups = {}
    for a in _log(ws):
        word = str(a.get("status") or "").split(" ")[0]
        if not a.get("folder") or not (everything or word in OPEN):
            continue
        if company and company.lower() not in (a["company"] + " " + a["folder"]).lower():
            continue
        name = re.sub(r"^applications/", "", a["folder"])  # older entries carry the prefix
        folder = ws / "applications" / name
        if not folder.is_dir():
            continue
        t = folder / "outreach" / "targets.json"
        done = json.loads(t.read_text()) if t.exists() else {}
        # Done only when Relate read LinkedIn here: people researched from the web alone are a
        # provisional list, and the shared-history searches are still owed (critique, 2026-11-09).
        last = done.get("date") if done.get("relate") == "ok" and (done.get("people") or done.get("complete")) else None
        # Who they picked there, every one (owner, 2026-11-10: two people named at one company), and how many people
        # the case names: a researched folder with people and no pick waits on them, not on Relate
        # (review, 2026-11-10: --pending never listed it).
        live = [x["slug"] for x in _picks(folder / "outreach")[0]] if last else []
        rank = {s: i for i, s in enumerate(done.get("picks") or [])}  # the case's order, as render left it
        row = {"folder": name, "company": a["company"], "role": a.get("role"), "url": a.get("url"),
               "applied": a.get("applied") or a.get("date"), "status": a.get("status"), "outreach": last,
               "people": len(done.get("people") or []) if last else 0,
               "pick": sorted(live, key=lambda s: rank.get(s, len(rank))) or None}
        groups.setdefault(re.sub(r"[^a-z0-9]", "", a["company"].lower()), []).append(row)
    out = []
    for rows in groups.values():
        rows.sort(key=lambda r: (r["applied"] or "", r["folder"]), reverse=True)
        head = dict(rows[0])
        done = next((r for r in rows if r["outreach"]), None)
        head["outreach"] = (done or {}).get("outreach")
        head["people"], head["pick"] = (done or {}).get("people", 0), (done or {}).get("pick")
        if done and done is not rows[0]:
            head["outreach_folder"] = done["folder"]  # where the case and pick.json are
        head["also"] = [{k: r[k] for k in ("folder", "role", "applied")} for r in rows[1:]]
        out.append(head)
    return sorted(out, key=lambda r: (r["applied"] or "", r["folder"]), reverse=True)


def context(ws: Path) -> dict:
    f = _facts(ws)
    roles = [{k: r.get(k) for k in ("id", "company", "linkedin_company", "start", "end", "location")}
             | {"titles": [t.get("title") for t in r.get("titles") or [] if isinstance(t, dict)]}
             for r in f.get("roles") or []]
    schools = [{k: e.get(k) for k in ("school", "degree", "dates_for_forms")} for e in f.get("education") or []]
    pubs = [{k: p.get(k) for k in ("title", "year", "publisher", "kind")} for p in f.get("publications") or []]
    person = f.get("person") or {}
    return {"owner": person.get("name"), "linkedin": person.get("linkedin"), "employers": roles,
            "schools": schools, "publications": pubs, "related": _cache(ws).get("related") or [],
            "linkedin_ids": _cache(ws).get("linkedin_ids") or {}, "unavailable": _unavailable(ws)}


def _unavailable_list(raw) -> list:
    """`unavailable:` as written, as `[{slug, date}]`: the list the tool writes, and what a hand
    may write instead, one "<slug>, <date>" string or a `<slug>: <date>` mapping, alone or in a list
    (critique, 2026-11-10: a single string was read one letter a slug, and `ids` crashed on it)."""
    items = raw if isinstance(raw, list) else [raw] if raw else []
    out = []
    for u in items:
        if isinstance(u, dict) and u.get("slug"):
            out.append({"slug": str(u["slug"]).strip(), "date": str(u.get("date") or "") or None})
        elif isinstance(u, dict):
            out += [{"slug": str(k).strip(), "date": str(v or "") or None} for k, v in u.items() if str(k).strip()]
        elif isinstance(u, str) and u.strip():
            slug, _, day = u.partition(",")
            out.append({"slug": slug.strip(), "date": day.strip() or None})
    return out


def _unavailable(ws: Path) -> list:
    """state/outreach.yaml's `unavailable: [{slug, date}]`: employer slugs LinkedIn has no page for,
    tried once and not again."""
    return _unavailable_list(_cache(ws).get("unavailable"))


def _norm(x) -> str:
    return re.sub(r"[^a-z0-9]", "", str(x or "").lower())


def _same_org(a: str, b: str) -> bool:
    """Two normalized names for one org: equal, or one inside the other when both run four letters or more."""
    return bool(a and b) and (a == b or min(len(a), len(b)) >= 4 and (a in b or b in a))


def ids_by_kind(ws: Path) -> dict:
    """The saved ids, split by what they are to the owner: `pastCompany` takes `employers` and `related`
    only; a company they applied to is a search target, never shared history (the
    shared-employer search once ran on two such companies' ids and found their alumni). `missing`
    names each employer in the bank with no id and no `unavailable` entry, so a shared-employer
    search never skips one silently (five of eight had neither)."""
    ids = _cache(ws).get("linkedin_ids") or {}
    comps = ids.get("companies") or {}
    f = _facts(ws)
    norm = _norm
    mine = {norm(r.get("company")) for r in f.get("roles") or []} | {norm(r.get("linkedin_company")) for r in f.get("roles") or []}
    rel = {norm(r.get("name")) for r in _cache(ws).get("related") or []}
    def kind(name):
        n = norm(name)
        if any(n and m and (n in m or m in n) for m in mine):
            return "employers"
        return "related" if any(n and r and (n in r or r in n) for r in rel) else "applied"
    out = {"employers": {}, "related": {}, "applied": {}, "schools": ids.get("schools") or {}}
    for name, i in comps.items():
        out[kind(name)][name] = i
    out["past_company"] = sorted({str(i) for i in list(out["employers"].values()) + list(out["related"].values())})
    gone = _unavailable(ws)
    missing = []
    for r in f.get("roles") or []:
        keys = {norm(x) for x in (r.get("company"), r.get("linkedin_company"), r.get("id")) if x}
        if any(_same_org(norm(n), k) for n in comps for k in keys) or \
                any(_same_org(norm(u["slug"]), k) for u in gone for k in keys):
            continue
        name = r.get("company") or r.get("linkedin_company") or r.get("id")
        if name and name not in missing:
            missing.append(name)
    out["unavailable"] = gone
    out["missing"] = missing
    return out


def set_ids(ws: Path, pairs: list) -> dict:
    """Set `kind:name=id` entries, or record `unavailable:<slug>` (a slug LinkedIn has no page for)
    with today's date."""
    data = _cache(ws)
    ids = data.setdefault("linkedin_ids", {})
    for p in pairs:
        u = re.match(r"unavailable:(.+)$", p)
        if u:
            slug = u[1].strip().strip('"')
            gone = data["unavailable"] = _unavailable_list(data.get("unavailable"))
            if not any(x["slug"] == slug for x in gone):
                gone.append({"slug": slug, "date": date.today().isoformat()})
            continue
        m = re.match(r"(company|school):(.+?)=(\d+)$", p)
        if not m:
            raise SystemExit(f"not kind:name=id or unavailable:<slug>: {p}")
        ids.setdefault({"company": "companies", "school": "schools"}[m[1]], {})[m[2].strip('"')] = int(m[3])
    data["updated"] = date.today().isoformat()
    f = ws / CACHE
    head = re.match(r"((?:#[^\n]*\n)*)", f.read_text()).group(1) if f.exists() else ""
    f.write_text((head or "# Outreach: shared history beyond the bank's employers, and LinkedIn ids read once.\n")
                 + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100))
    return ids


# ---- LinkedIn dumps ---------------------------------------------------------------------------

def merge(ws: Path, folder: Path, dumps: list, approved: str | None = None) -> dict:
    from employmentcrew.tools.scouts.__main__ import read_dump
    recs = [r for d in dumps for r in read_dump(Path(d).read_text()) if isinstance(r, dict) and r.get("slug")]
    out = folder / "outreach"
    # Additive: Relate may merge its cards and its profiles in separate calls, and a later run adds
    # to what an earlier one read rather than losing it.
    old = out / "linkedin.json"
    held_json = json.loads(old.read_text()) if old.exists() else {}
    people = {p["slug"]: p for p in held_json.get("people", [])}
    searches = {s_["search"]: s_ for s_ in held_json.get("searches", [])}
    companies = dict(held_json.get("companies") or {})
    for r in recs:
        if r.get("kind") == "company":
            # linkedin-company.js's record of a company page: its id and its "N connections work here"
            # line, which `relate ok` holds the first-degree search to.
            key = str(r.get("id") or r.get("slug"))
            companies[key] = {k: r[k] for k in ("id", "slug", "name", "connections", "connection_names", "connection_count",
                                                "connection_ids") if r.get(k) not in (None, "", [])}
            continue
        if r.get("kind") == "search":  # the page itself: counts against the budget with or without cards
            # `empty` and `filters` come from linkedin-people.js: no cards with `empty` false is a page
            # that never rendered, not a search that found no one.
            searches[r.get("search")] = {k: r.get(k) for k in ("search", "cards", "results")} | \
                {k: r[k] for k in ("empty", "filters") if k in r}
            continue
        # An older copy of the script left the degree on the name ("Pat Doe • 2nd"), and names feed
        # `via` and the mutual tally.
        if DEGREE_TAIL.search(str(r.get("name") or "")):
            m = DEGREE_TAIL.search(r["name"])
            r = {**r, "name": r["name"][:m.start()].strip(), "degree": r.get("degree") or m[1]}
        if r.get("mutual_names"):
            r = {**r, "mutual_names": [x for x in r["mutual_names"] if not MASKED.match(str(x))]}
        p = people.setdefault(r["slug"], {"slug": r["slug"], "url": f"https://www.linkedin.com/in/{r['slug']}/",
                                          "searches": [], "card": {}, "profile": {}, "experience": [], "education": []})
        kind = r.get("kind")
        if kind == "card":
            if r.get("search") not in p["searches"]:
                p["searches"].append(r.get("search"))
            p["card"] = {k: r.get(k) for k in ("name", "degree", "headline", "location", "mutual", "snippet") if r.get(k)} or p["card"]
        elif kind == "profile":
            # A person's own job search is never kept (critique, 2026-11-10).
            p["profile"] = {k: v for k, v in r.items() if k not in ("kind", "url", "slug", "open_to") and v not in ("", None, False)}
        elif kind in ("experience", "education"):
            p[kind] = r.get("lines") or r.get("entries") or []
    for p in people.values():  # a name an earlier merge kept with its degree is cleaned too
        for part in ("card", "profile"):
            name = str((p.get(part) or {}).get("name") or "")
            if DEGREE_TAIL.search(name):
                p[part]["name"] = DEGREE_TAIL.sub("", name).strip()
    # The card's degree wins where the profile's disagrees: the profile script once read a sidebar
    # card's "2nd" as theirs (card 3rd+, profile 2nd, no mutual connection).
    conflicts = []
    for p in people.values():
        c, pr = _degree((p.get("card") or {}).get("degree")), _degree((p.get("profile") or {}).get("degree"))
        if c and pr and c != pr:
            p["degree_conflict"] = {"card": c, "profile": pr, "taken": "card"}
            conflicts.append(f"{p['slug']}: card {c}, profile {pr}; the card's taken")
        else:
            p.pop("degree_conflict", None)
    ev = workspace.evidence(ws)
    ev.mkdir(parents=True, exist_ok=True)
    company = workspace.slug(folder.name.split(" - ")[0][11:])
    with (ev / f"linkedin-{company}.jsonl").open("a") as fh:  # what was read is kept, merged or not
        fh.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs))
    labels = {lab for p in people.values() for lab in p.get("searches") or [] if lab} | set(searches)
    held = {"search": len(labels), "profile": sum(bool(p.get("profile")) + bool(p.get("experience")) for p in people.values())}
    over = {k: held[k] - BUDGET[k] for k in BUDGET if held[k] > BUDGET[k]}
    before = _held(out)
    grew = any(held[k] > before[k] for k in BUDGET)
    if over and grew and not approved and not relate_status(folder).get("approved"):
        raise SystemExit(f"not merged: linkedin.json would hold {held} against the budget {BUDGET}. The dump is kept in "
                         f"evidence/; stop reading LinkedIn here, and say so in discovery.md. More pages need the "
                         f"owner's ruling in state/decisions.md, passed as --approved <its date>.")
    out.mkdir(exist_ok=True)
    (out / "linkedin.json").write_text(json.dumps({"date": date.today().isoformat(), "searches": list(searches.values()),
                                                   **({"companies": companies} if companies else {}),
                                                   "people": list(people.values())}, indent=1, ensure_ascii=False) + "\n")
    unrendered = sorted(str(s_.get("search")) for s_ in searches.values() if s_.get("empty") is False and not s_.get("cards"))
    return {"people": len(people), "records": len(recs), "profiles": sum(1 for p in people.values() if p["profile"]),
            **({"not_rendered": unrendered} if unrendered else {}),
            **({"degree_conflicts": conflicts} if conflicts else {}),
            "pages_held": held, "left": {k: max(0, BUDGET[k] - held[k]) for k in BUDGET},
            "file": str(out / "linkedin.json"), "evidence": str(ev / f"linkedin-{company}.jsonl")}


# ---- address patterns -------------------------------------------------------------------------

PATTERNS = {"first": "{f}", "first.last": "{f}.{l}", "firstlast": "{f}{l}", "flast": "{fi}{l}",
            "firstl": "{f}{li}", "first_last": "{f}_{l}", "f.last": "{fi}.{l}", "last": "{l}", "last.first": "{l}.{f}"}


def _parts(name: str):
    import unicodedata
    ascii_ = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    words = [re.sub(r"[^a-z]", "", w) for w in re.sub(r"\(.*?\)|,.*$", "", ascii_).split()]
    words = [w for w in words if w]
    return (words[0], words[-1]) if len(words) >= 2 else None


def pattern_of(name: str, local: str) -> str | None:
    p = _parts(name)
    if not p:
        return None
    f, l = p
    for k, fmt in PATTERNS.items():
        if local.lower() == fmt.format(f=f, l=l, fi=f[0], li=l[0]):
            return k
    return None


def emails(ws: Path, domain: str, org: str | None, repos: int = 10, name: str | None = None) -> dict:
    import os
    import urllib.request
    domain = domain.lower().removeprefix("www.")

    def get(url):
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "employmentcrew-outreach",
                                                   **({"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"} if os.environ.get("GITHUB_TOKEN") else {})})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read())

    seen, tally, examples, errors = {}, {}, [], []
    profile = None
    if org:
        # Whose org it is, before its commits count: one tally ran on a namesake's one-fork org with
        # no blog and no verified domain.
        try:
            o = get(f"https://api.github.com/orgs/{org}")
            profile = {"name": o.get("name"), "blog": o.get("blog") or None, "email": o.get("email") or None,
                       "is_verified": bool(o.get("is_verified")),
                       "verified_domains": list(o.get("verified_domains") or o.get("domains") or []),
                       "public_repos": o.get("public_repos"), "last_push": None}
        except Exception as e:  # noqa: BLE001 - reported, not raised
            errors.append(f"org: {e}")
        try:
            listed = get(f"https://api.github.com/orgs/{org}/repos?sort=pushed&per_page={repos}")
            names = [r["name"] for r in listed if not r.get("fork")][:repos]
            if profile is not None:
                profile["last_push"] = max((r.get("pushed_at") or "" for r in listed), default="") or None
        except Exception as e:  # noqa: BLE001 - reported, not raised: the pattern is optional evidence
            names = []
            errors.append(f"repos: {e}")
        for repo in names:
            try:
                commits = get(f"https://api.github.com/repos/{org}/{repo}/commits?per_page=100")
            except Exception as e:  # noqa: BLE001
                errors.append(f"{repo}: {e}")
                continue
            for c in commits:
                a = (c.get("commit") or {}).get("author") or {}
                addr = str(a.get("email") or "").lower()
                if not addr.endswith("@" + domain) or addr in seen or re.search(r"bot|noreply|no-reply", addr + a.get("name", ""), re.I):
                    continue
                kind = pattern_of(a.get("name", ""), addr.split("@")[0])
                seen[addr] = kind
                if kind:
                    tally[kind] = tally.get(kind, 0) + 1
                    if len(examples) < 8:
                        examples.append({"address": addr, "pattern": kind, "url": c.get("html_url")})
    n = sum(tally.values())
    top = max(tally, key=tally.get) if tally else None
    share = round(tally[top] / n, 2) if top else 0
    out = {"domain": domain, "github": org, "addresses": len(seen), "classified": n, "patterns": tally,
           "majority": top, "share": share,
           "status": "inferred" if n >= 5 and share >= .75 else "weak" if n else "none",
           "examples": examples, "errors": errors,
           "note": "Engineers' commit addresses; sales and executive staff may differ. Never probe or verify an address."}
    if org:
        def host(x):
            x = str(x or "").lower().strip()
            x = x.split("@", 1)[1] if "@" in x and "/" not in x else re.sub(r"^[a-z]+://", "", x)
            return x.split("/")[0].removeprefix("www.")
        p = profile or {}
        hosts = [host(p.get("blog")), host(p.get("email"))] + [host(d) for d in p.get("verified_domains") or []]
        match = sorted({h for h in hosts if h and (h == domain or h.endswith("." + domain))})
        out["org"] = {**p, "matches": match} if profile else None
        out["org_status"] = "confirmed" if match else "org unconfirmed"
        if not match:
            # A tally from an org nobody tied to the company is weak at best: Research reads `status`
            # (an unconfirmed org once still read "inferred").
            if out["status"] == "inferred":
                out["status"] = "weak"
            out["note"] += (f" org unconfirmed: nothing on {org}'s GitHub profile (blog, email, verified domain) names "
                            f"{domain}, so its commits may be another company's; map.md says so.")
            if p.get("is_verified") and not p.get("verified_domains"):
                out["note"] += (" GitHub marks the org verified but its API names no domain; the org's own page shows "
                                "which domain the badge is for.")
    if name and top and _parts(name):
        f, l = _parts(name)
        out["candidate"] = PATTERNS[top].format(f=f, l=l, fi=f[0], li=l[0]) + "@" + domain
    ev = workspace.evidence(ws)
    ev.mkdir(parents=True, exist_ok=True)
    (ev / f"emails-{domain}.json").write_text(json.dumps(out, indent=1) + "\n")
    return out


# ---- public pages -----------------------------------------------------------------------------

def page(ws: Path, url: str, words: list) -> dict:
    """Every line of one public page that holds a word, with the line before it. A WebFetch summary
    samples a long speakers list and drops names (critique, 2026-11-09); this reads all of it."""
    import html as html_mod
    import urllib.parse
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (employmentcrew-outreach)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read().decode("utf-8", "replace")
    raw = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>", " ", raw)
    raw = re.sub(r"(?i)<(br|/p|/div|/li|/h\d|/tr|/td|/span|/a|/dt|/dd)\b[^>]*>", "\n", raw)
    text = html_mod.unescape(re.sub(r"<[^>]+>", " ", raw))
    lines = [re.sub(r"\s+", " ", x).strip() for x in text.split("\n")]
    lines = [x for x in lines if x]
    # Whole words: "AI" inside "Chairman" and "CTO" inside "Director" are not hits (critique, 2026-11-10).
    # Plurals too: "Platform" finds "Platforms".
    pat = re.compile(r"\b(?:" + "|".join(re.escape(w) for w in words) + r")s?\b", re.I) if words else None
    hits = []
    # A speaker card is name, title, company in some order, and one site's splits first and last name
    # over two lines: each hit prints up to three short lines before it and the one after.
    near = lambda j: lines[j] if 0 <= j < len(lines) and len(lines[j]) <= 80 else ""
    for i, x in enumerate(lines):
        if pat and pat.search(x) and len(x) <= 200:
            before = " / ".join(y for y in (near(i - 3), near(i - 2), near(i - 1)) if y)
            hits.append(" | ".join([before or "-", f"[{x}]", near(i + 1) or "-"]))
    ev = workspace.evidence(ws)
    ev.mkdir(parents=True, exist_ok=True)
    host = workspace.slug(urllib.parse.urlparse(url).netloc.removeprefix("www."))
    n = len(list(ev.glob(f"page-{host}-*.txt"))) + 1
    f = ev / f"page-{host}-{n}.txt"
    f.write_text(url + "\n\n" + "\n".join(lines) + "\n")
    return {"url": url, "lines": len(lines), "hits": hits, "evidence": str(f)}


# ---- scoring ----------------------------------------------------------------------------------

def _size(text) -> int:
    """The top of a LinkedIn size band, '1K-5K employees' -> 5000, '10,001+ employees' -> 10001."""
    nums = [float(n.replace(",", "")) * (1000 if k else 1)
            for n, k in re.findall(r"([\d,.]+)\s*(K)?", str(text or "")) if n.replace(",", "").replace(".", "")]
    return int(max(nums)) if nums else 0


def _degree(x) -> str:
    """A degree as the scorer reads it: '3rd+' -> '3rd', '2nd' -> '2nd', nothing -> ''."""
    m = re.match(r"\s*(1st|2nd|3rd)", str(x or "").lower())
    return m[1] if m else ""


def _degree_stands(p: dict) -> bool:
    """Whether a record's own degree stands against its search card's: the owner gave it, or a
    profile read dated on or after HEADER_SINCE gave it, unless it is a "2nd" with no mutual connection."""
    src = str(p.get("degree_source") or "")
    if "owner" in src.lower():
        return True
    if _degree(p.get("degree")) == "2nd" and not (int(p.get("mutual_count") or 0) or p.get("mutual_names")):
        return False
    days = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", src)
    return bool(days) and max(days) >= HEADER_SINCE


def _card_degrees(out: Path) -> dict:
    """Each person's degree as their search card showed it, by slug, from linkedin.json."""
    return {p["slug"]: d for p in _linkedin(out).get("people", [])
            if p.get("slug") and (d := _degree((p.get("card") or {}).get("degree")))}


def _prior(settled: int) -> str:
    """The label a judged number carries until the owner's own outcomes can test it."""
    return f"a prior until {SAMPLE} outcomes" if settled < SAMPLE else \
        f"a prior; calibrate has {settled} outcomes to test it"


def _months(ym) -> int | None:
    m = re.match(r"(\d{4})-(\d{2})", str(ym or ""))
    return int(m[1]) * 12 + int(m[2]) if m else None


def overlap(shared: dict, roles: dict) -> bool:
    """Whether the person's dates at a shared employer overlap the owner's: by their dates against the
    owner's role (shared['role'] names its id), else the researcher's own judgment (shared['overlap'])."""
    r = roles.get(shared.get("role"))
    a0, a1 = _months(shared.get("their_start")), _months(shared.get("their_end")) or _months(date.today().isoformat())
    # A partnership's own years (the `related` entry's start and end, copied as owner_start/owner_end)
    # beat the whole tenure: a company they ran for six years may hold a partnership for only the last two.
    if a0 and shared.get("owner_start"):
        b0, b1 = _months(shared["owner_start"]), _months(shared.get("owner_end")) or _months(date.today().isoformat())
        return bool(b0 and a0 <= b1 and b0 <= a1)
    if r and a0:
        b0, b1 = _months(r.get("start")), _months(r.get("end")) or _months(date.today().isoformat())
        return bool(b0 and a0 <= b1 and b0 <= a1)
    return bool(shared.get("overlap"))


def _age_months(ym) -> int | None:
    m = _months(ym)
    return _months(date.today().isoformat()) - m if m else None


def _activity(latest) -> str | None:
    """LinkedIn's age of a person's latest post ('3d', '1w', '2mo', '1yr') as the activity band, the
    same rule for everyone (critique, 2026-11-10: one record had it, the next didn't)."""
    m = re.match(r"(\d+)\s*(h|d|w|mo|yr)", str(latest or ""))
    if not m:
        return None
    days = int(m[1]) * {"h": 0, "d": 1, "w": 7, "mo": 30, "yr": 365}[m[2]]
    return "weekly" if days <= 7 else "monthly" if days <= 31 else "rare" if days < 180 else "none"


def _days_ago(d) -> int | None:
    """Days since a dated item: a full date exactly; a month alone only as its first day, so a
    month-dated item is recent only in the month it names."""
    m = re.match(r"(\d{4})-(\d{2})(?:-(\d{2}))?", str(d or ""))
    if not m:
        return None
    try:
        return (date.today() - date(int(m[1]), int(m[2]), int(m[3] or 1))).days
    except ValueError:
        return None


# A date the researcher read or searched on, not one an appearance carries ("web search 2026-11-10
# found no talk").
READ_DATE = re.compile(r"\b(?:search(?:ed|es)?|read|checked|check|as of|accessed|retrieved|viewed|fetched|looked|counted|ran|run)"
                       r"\W+(?:\w+\W+)?$", re.I)


def _appearance(p: dict) -> int | None:
    """The age in days of the newest dated public appearance on the record (a talk, an episode, a
    post): its sourced interests of an appearance kind, and the full dates its activity_source gives
    an appearance. A date that is today, or follows "search", "read", "checked" or "as of", is the day
    someone looked, not an appearance. None when nothing is dated."""
    ages = []
    for i in p.get("interests") or []:
        kind = str(i.get("kind") or "").lower()
        if not i.get("source") or _undated(kind, i.get("what")):
            continue
        if APPEARANCE.search(kind or str(i.get("what") or "")):
            ages.append(_days_ago(i.get("date")))
    src = str(p.get("activity_source") or "")
    for m in re.finditer(r"\b\d{4}-\d{2}-\d{2}\b", src):
        if m[0] != date.today().isoformat() and not READ_DATE.search(src[max(0, m.start() - 30):m.start()]):
            ages.append(_days_ago(m[0]))
    ages = [a for a in ages if a is not None and a >= 0]
    return min(ages) if ages else None


WORDNUM = {"one": 1, "a": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
           "ten": 10, "eleven": 11, "twelve": 12, "eighteen": 18, "twenty-four": 24}


def _window(text) -> int:
    """The longest window, in months, an activity_source says was counted ("six months", "12 mo",
    "the past year", "180 days", "26 weeks", "half a year", "since May 2026"). An age ("11 months
    ago") and a tenure ("Head of SRE for 6 years") are not windows."""
    t = re.sub(r"\bhalf a year\b", "six months", str(text or "").lower())
    best = 12 if re.search(r"\b(past|last) year\b", t) else 0
    for m in re.finditer(r"\b(\d+|" + "|".join(WORDNUM) + r")[\s-]*(days?|weeks?|wks?|months?|mos?|years?|yrs?)\b(?![\s-]*ago)", t):
        if re.search(r"\b(?:for|spent|after)\s+$", t[max(0, m.start() - 12):m.start()]) or re.match(r"\s+(?:at|as|with)\b", t[m.end():]):
            continue
        k, unit = int(m[1]) if m[1].isdigit() else WORDNUM[m[1]], m[2]
        months = k * 12 if unit.startswith("y") else k if unit.startswith("mo") else \
            round(k * 12 / 52) if unit.startswith("w") else round(k * 12 / 365)
        best = max(best, months)
    since = re.search(r"\bsince (?:([a-z]{3})[a-z]*\.? (\d{4})|(\d{4})-(\d{2}))\b", t)
    if since:
        start = _months(f"{since[2]}-{MONTHS.get(since[1], 1):02d}" if since[2] else f"{since[3]}-{since[4]}")
        if start:
            best = max(best, _months(date.today().isoformat()) - start)
    return best


def score(p: dict, roles: dict | None = None, settled: int = 0) -> dict:
    """The estimated chance this person replies to one message from the owner, with its factors.
    The numbers are priors (cold-outreach reply rates run 2-10%, warm ones 20-40%) to be replaced by
    the owner's own outcomes as `calibrate` gathers them. `settled` is how many messages have a
    recorded reply or no-reply across the workspace; the judged priors say so until it reaches 20."""
    roles = roles or {}
    size = _size(p.get("company_size"))
    deg = str(p.get("degree") or "").lower().replace("+", "")
    # Where the search card and the record disagree, the card's degree stands over a profile read
    # before the profile script read its header alone, and over a "2nd" with no mutual connection
    # (a sidebar's "2nd" doubled a cold base). A read dated since, or the
    # owner's word, stands: a card from before they connected is older news.
    card = _degree(p.get("degree_card"))
    taken = None
    if card and _degree(deg) and card != _degree(deg) and not _degree_stands(p):
        taken = f"the card says {card}, the record {_degree(deg)}: the card's taken"
        deg = card
    # A degree counts only when LinkedIn showed it: the record carries the profile URL Relate read, or
    # names where the degree came from. A guessed "2nd" doubled a cold estimate once (critique, 2026-11-09).
    unsourced = bool(deg) and not (p.get("linkedin") or p.get("degree_source") or taken)
    if unsourced:
        deg = ""
    shared = p.get("shared") or []
    # A customer or partner overlap counts as strong only when they worked with the owner there (the same
    # account, team or program) and a source says so; anyone else who was at Globex or Initrode in
    # those years is history they share in name only (critique, 2026-11-09).
    def employer(s):  # an employer of theirs by the bank, not a partner written down as one
        co = str((roles.get(s.get("role")) or {}).get("company") or "")
        w = str(s.get("what") or "")
        return s.get("kind") == "employer" and (not co or co.lower() in w.lower() or w.lower() in co.lower())
    strong = [s for s in shared if overlap(s, roles) and (employer(s)
              or s.get("kind") in ("employer", "customer", "partner") and s.get("contact") and s.get("source")
              and (s.get("kind") == "employer" or s.get("owner_start")))]
    # A partner or customer counts only on its own years: their company's Initrode work may cover only
    # its later years, and a person who left Initrode before them shares nothing they could name
    # (critique, 2026-11-10). Undated, it waits for the owner to date it in state/outreach.yaml.
    def dated(s):
        return s.get("kind") not in ("customer", "partner") or bool(s.get("owner_start")) and overlap(s, roles)
    undated = [s.get("what") for s in shared if s.get("kind") in ("customer", "partner") and not s.get("owner_start")]
    weak = [s for s in shared if s.get("kind") in ("employer", "school", "customer", "partner", "publication", "community", "investor")
            and dated(s)]
    if deg == "1st" and (strong or p.get("tie")):
        base, why = .30, "a first-degree connection, " + (f"overlapped at {strong[0].get('what')}" if strong else str(p["tie"]))
    elif deg == "1st" and [s for s in weak if s.get("kind") in ("employer", "partner") and overlap(s, roles)]:
        s0 = next(s for s in weak if s.get("kind") in ("employer", "partner") and overlap(s, roles))
        base, why = .20, f"a first-degree connection, at {s0.get('what')} in the same years, no contact shown"
    elif deg == "1st":
        # Connected and nothing else: people in prospecting jobs connect widely (critique, 2026-11-10).
        base, why = .15, "a first-degree connection, " + (f"shares {weak[0].get('what')}" if weak else "nothing shared")
    elif deg == "2nd" and strong:
        base, why = .15, f"2nd degree, overlapped at {strong[0].get('what')}"
    elif deg == "2nd" and weak:
        base, why = .10, f"2nd degree, shares {weak[0].get('what')}"
    elif deg == "2nd":
        base, why = .06, "2nd degree, nothing shared"
    elif strong:
        base, why = .08, f"overlapped at {strong[0].get('what')}, not connected"
    elif weak:
        base, why = .05, f"shares {weak[0].get('what')}, not connected"
    elif size and size <= TINY:
        # A founder at a company this small reads their own mail (35 people).
        base, why = .05, f"cold, at a company of {size}, {_prior(settled)}"
    else:
        base, why = .03, "cold"
    if taken:
        why += "; " + taken
    if unsourced:
        why += "; degree unsourced, not counted"
    if undated:
        why += f"; {', '.join(map(str, undated))} undated, not counted until the owner dates it"
    f = []
    n = int(p.get("mutual_count") or 0)
    if p.get("via") and n and any(str(p["via"]).lower() == str(m).lower() for m in p.get("mutual_names") or []):
        n -= 1  # the contact who introduces is the introduction, not also a mutual (critique, 2026-11-10)
    if n and deg != "1st":
        f.append(("mutual", round(1 + .05 * min(n, 10), 2), f"{n} mutual connections"))
    # A sibling holds the posting's own title family ("Member of Technical Staff"): a peer in the
    # role's team, not a leader of it (one once ranked first as a function leader).
    rel = {"hiring_manager": 1.4, "recruiter": 1.3, "function_leader": 1.2, "sibling": 1.0, "peer": 1.0, "executive": .8}
    relv = p.get("relevance")
    if relv in ("function_leader", "hiring_manager") and p.get("segment") == "other":
        relv = "peer"  # a leader of another segment is no nearer the role than a peer
    if relv == "executive" and size and size <= SMALL:
        # At 200 or fewer the executives sit next to the work; the discount is a large company's.
        f.append(("relevance", 1.0, f"executive at a company of {size} (×{rel['executive']} only above {SMALL})"))
    elif relv in rel:
        f.append(("relevance", rel[relv], str(relv).replace("_", " ")
                  + (" (another segment)" if relv != p.get("relevance") else "")))
    # A LinkedIn title that dated press contradicts, with no page of their own linking the profile.
    if str(p.get("currency") or "").lower() == "unconfirmed":
        f.append(("currency", .7, "role unconfirmed"))
    sen = p.get("seniority")
    band = "small" if size and size <= SMALL else "large" if size > 5000 else "mid"
    sen_f = {"c_suite": {"small": 1.0, "mid": .65, "large": .5}, "vp": {"small": 1.0, "mid": .9, "large": .85}}
    if sen in sen_f:
        f.append(("seniority", sen_f[sen][band], f"{sen.replace('_', '-')} at a {band} company"))
    act = {"weekly": 1.2, "monthly": 1.05, "rare": .85, "none": .8}
    a = p.get("activity") if p.get("activity_source") else _activity(p.get("latest_post"))
    if a == "weekly" and not p.get("activity_source"):
        a = "monthly"  # one recent post is recency, not a cadence (critique, 2026-11-10)
    # Rare is a count over six months; one dated item with no window counted behind it is not
    # that, and a lone latest_post never is (one podcast 12 days old once scored ×0.85, below a person
    # about whom nothing was known).
    if a == "rare" and _window(p.get("activity_source")) < 6:
        a = None
    seen = f"posts {a}" if p.get("activity_source") else f"latest post {p.get('latest_post')} ago"
    ago = _appearance(p)
    if ago is not None and ago <= 30 and act.get(a, 0) < act["monthly"]:
        a, seen = "monthly", f"a dated appearance {ago} days ago"  # recency, as a latest_post is
    if a in act:
        f.append(("activity", act[a], seen))
    email = p.get("email") or {}
    # A via target's own channel is the fallback; the introduction is scored as a second path below.
    ch = p.get("channel")
    if ch == "intro" and p.get("via"):
        ch = "inmail"  # an older record that wrote the introduction as its channel
    chf = {"intro": (1.3, f"an introduction via {p['via']}" if p.get("via") else "a warm introduction"), "message": (1.1, "a LinkedIn message"),
           "inmail": (.9, "InMail"), "connection_note": (.8, "a connection note")}
    if ch == "email" and email.get("invited"):
        # The company's own page gives this address for contact ("Direct
        # contact for Pat Doe"): an invitation, not a find.
        f.append(("channel", 1.5, f"email, published by the company for contact ({_prior(settled)})"))
    elif ch == "email":
        st = email.get("status")
        f.append(("channel", 1.2 if st == "published" else 1.0 if st == "inferred" else .9,
                  f"email, {st or 'no address'}"))
    elif ch in chf:
        f.append(("channel", *chf[ch]))
    op = p.get("opener") or {}
    when = op.get("date") or next((i.get("date") for i in p.get("interests") or []
                                   if op.get("source") and i.get("source") == op.get("source") and i.get("date")), None)
    age = _age_months(when)
    if op.get("text") and op.get("specific") and age is None:
        op = {**op, "specific": False}  # an undated opener can't be called fresh (critique, 2026-11-10)
    # Specific only when the researcher read a sentence on the page: a snippet or a title is the
    # topic, not their view of it. Absent, `read` is `page` on a record from
    # before the field existed; render marks one merged since `unrecorded`.
    if op.get("text") and op.get("specific") and op.get("read") not in (None, "", "page"):
        op = {**op, "specific": False}
    # Once Verify has run on an opener read on its page, `verify.quotes.opener` holds the sentence
    # behind it; with none, Verify found nothing there to back it ("lightly verified" from a summary
    # once kept ×1.2). Records from before `read` existed are left alone.
    v = p.get("verify") if isinstance(p.get("verify"), dict) else {}
    quotes = v.get("quotes")
    unquoted = bool(op.get("text") and op.get("specific")) and op.get("read") == "page" \
        and v.get("verdict") in ("pass", "fix") and not (quotes.get("opener") if isinstance(quotes, dict) else None)
    if unquoted:
        op = {**op, "specific": False}
    if op.get("text") and JOBBOARD.search(str(op.get("source") or "")):
        op = {}  # a line from the posting is the role, not the reader
    if op.get("text") and age is not None and age > 36:
        f.append(("opener", .9, f"an opener {age} months old, as good as none"))
    elif op.get("text") and age is not None and age > 18:
        f.append(("opener", 1.0, f"an opener {age} months old, general"))
    elif op.get("text"):
        f.append(("opener", 1.2 if op.get("specific") and op.get("source") else 1.0,
                  "a sourced, specific opener" if op.get("specific") and op.get("source") else "a general opener"
                  + (f" (read from a {op['read']} only)" if op.get("read") in ("summary", "title")
                     else f" (no opener.read on a record merged since {READ_SINCE})" if op.get("read") == "unrecorded"
                     else " (no sentence on its page in verify.quotes)" if unquoted else "")))
    else:
        f.append(("opener", .9, "no opener"))
    pr = base
    for _, x, _ in f:
        pr *= x
    path = None
    if p.get("via") and not p.get("via_confirmed"):
        path = {"pending": True, "why": f"an introduction via {p['via']} once the owner says they know them; "
                                        f"until then the {ch or 'fallback'} alone"}
    elif p.get("via"):
        # Two paths (critique, 2026-11-10): the contact answers and introduces, then the target
        # answers a warm thread; or no introduction comes and the fallback goes cold.
        pc = float(p.get("via_estimate") or 15) / 100
        warm = WARM
        for k, x, _ in f:
            if k in ("relevance", "seniority", "activity", "currency"):
                warm *= x
        warm = min(CAP, warm)
        lead = pc * VIA_INTRODUCES
        fallback = min(CAP, pr)
        pr = lead * warm + (1 - lead) * fallback
        path = {"contact_replies": round(pc * 100), "introduces": round(VIA_INTRODUCES * 100),
                "after_introduction": round(warm * 100), "fallback": round(fallback * 100),
                "why": f"{p['via']} answers ({round(pc * 100)}%) and introduces ({round(VIA_INTRODUCES * 100)}%), then "
                       f"{round(warm * 100)}% in a warm thread; otherwise the {ch or 'fallback'} at {round(fallback * 100)}%"}
    pct = round(min(CAP, pr) * 100)
    return {"estimate": pct, "band": "high" if pct >= 25 else "medium" if pct >= 12 else "low",
            "base": round(base * 100), "base_why": why, "via": path,
            "factors": [{"factor": k, "x": x, "why": w} for k, x, w in f], "capped": pr > CAP}


def _roles(ws: Path) -> dict:
    return {r.get("id"): r for r in _facts(ws).get("roles") or []}


def _related(ws: Path) -> dict:
    """state/outreach.yaml's related partners and customers by lowercased name."""
    f = ws / "state" / "outreach.yaml"
    data = (yaml.safe_load(f.read_text()) or {}) if f.exists() else {}
    return {str(r.get("name") or "").lower(): r for r in data.get("related") or []}


def _with_dates(p: dict, related: dict) -> dict:
    """Each partner or customer entry takes the partnership's own years from state/outreach.yaml."""
    out = []
    for s in p.get("shared") or []:
        r = related.get(str(s.get("what") or "").lower())
        if s.get("kind") in ("partner", "customer") and r and r.get("start") and not s.get("owner_start"):
            s = {**s, "owner_start": str(r["start"]), "owner_end": str(r.get("end") or "") or None}
        out.append(s)
    return {**p, "shared": out} if out else p


def _seniority(title) -> str | None:
    t = str(title or "")
    if re.search(r"\b(Chief|C[TERO]O|CRO|CFO|(?:[Cc]o-?)?[Ff]ounder|President)\b", t) and not re.search(r"Vice President", t):
        return "c_suite"
    if re.search(r"\b(VP|SVP|EVP|Vice President)\b", t):
        return "vp"
    if re.search(r"\b(Head|Director|GM|General Manager)\b", t):
        return "director"
    return None


def relate_status(folder: Path) -> dict:
    f = folder / "outreach" / "relate.json"
    return json.loads(f.read_text()) if f.exists() else {}


def _held(out: Path) -> dict:
    """The LinkedIn pages linkedin.json holds: one per search label, one per profile and per experience page."""
    f = out / "linkedin.json"
    data = json.loads(f.read_text()) if f.exists() else {}
    people = data.get("people", [])
    labels = {lab for p in people for lab in p.get("searches") or [] if lab} | {s.get("search") for s in data.get("searches", [])}
    return {"search": len(labels), "profile": sum(bool(p.get("profile")) + bool(p.get("experience")) for p in people)}


HONORIFIC = re.compile(r"^(?:dr|mr|mrs|ms|mx|prof)\.?\s+", re.I)
CREDENTIALS = re.compile(r"(?:,?\s+(?:ph\.?\s?d\.?|mba|pmp|cpa|cfa|cissp|cism|cisa|ccie|p\.?e\.|m\.?d\.|jr\.?|sr\.?|ii|iii|iv|"
                         r"msc|bsc|esq\.?|csm))+\s*$", re.I)


def _name_key(name) -> str:
    """A person's name for matching: first and last word, lowercased, no punctuation, without the
    card's degree, an honorific or a credential ("Dr. Zed Gantry", "Rod Corwin PhD • 2nd")."""
    n = CREDENTIALS.sub("", HONORIFIC.sub("", DEGREE_TAIL.sub("", str(name or "")).strip()))
    p = _parts(n)
    return " ".join(p) if p else re.sub(r"[^a-z]", "", n.lower())


# What a lead line holds when no one is named, and what a company's name carries.
PLACEHOLDER = re.compile(r"(?i)^(?:none|not\b|no\b|unknown|n/?a\b|<|unnamed|nobody|tbd|tba|talent acquisition|recruiting|"
                         r"recruiters?\b|hiring (?:team|manager|contact)|the\b|see\b)|\bno name")
CORPORATE = re.compile(r"\b(?:Inc|LLC|Ltd|Corp|Corporation|Holdings|Group|Company|GmbH|plc|LP|Foundation|Technologies)\b")
PERSON = re.compile(r"^[A-Z][\w.'’-]*(?:\s+(?:(?:de|da|del|della|di|du|la|le|van|von|der|den|bin|al)\s+)*[A-Z][\w.'’-]*){1,3}$")


def _map_leads(out: Path) -> list:
    """The people map.md hands Relate by name: a `recruiter:` (or `hiring contact:`) line, bold or
    not, each list item under a `## Recruiter` heading, and each `name:` lead, as a line of its own or
    a `name:<who>` in backticks. A lead is a person's name: "Unnamed", "TBD", "Talent Acquisition"
    and a company's name are not (critique, 2026-11-10)."""
    f = out / "map.md"
    if not f.exists():
        return []
    leads, seen = [], set()
    def add(kind, raw, line):
        who = re.split(r"\s+\(|,|;|\s+-\s|\s+[–—]\s|\s+http|:", re.sub(r"[`*_\"“”]", "", raw).strip())[0].strip(" .")
        who = CREDENTIALS.sub("", HONORIFIC.sub("", who)).strip()
        if not who or PLACEHOLDER.search(who) or CORPORATE.search(who) or not PERSON.match(who):
            return
        k = (kind, _name_key(who))
        if k not in seen:
            seen.add(k)
            leads.append({"kind": kind, "who": who, "line": line.strip()[:160]})
    under = None
    for line in f.read_text().splitlines():
        bare = re.sub(r"[*_]+", "", line)
        h = re.match(r"^#+\s*(.+)", bare)
        if h:
            under = "recruiter" if re.match(r"(?i)(recruiters?|hiring contacts?)\b", h[1].strip()) else None
            continue
        m = re.match(r"^\W*(recruiter|hiring contact|name)\s*:\s*(.+)", bare, re.I)
        if m:
            add("recruiter" if m[1].lower() != "name" else "name", m[2], line)
        elif under and re.match(r"^\s*[-*]\s+\S", line):
            add(under, re.sub(r"^\s*[-*]\s+", "", bare), line)
        for m in re.finditer(r"`name:\s*([^`]+)`", line):
            add("name", m[1], line)
    return leads


def _unreached(out: Path) -> list:
    """Map's leads that no search in linkedin.json reached: no `name:` search under their name and
    no card of theirs from any search (named leads once went unsearched for one more keyword search)."""
    f = out / "linkedin.json"
    data = json.loads(f.read_text()) if f.exists() else {}
    labels = {str(s.get("search") or "") for s in data.get("searches", [])} | \
             {str(x) for p in data.get("people", []) for x in p.get("searches") or []}
    searched = {_name_key(x.split(":", 1)[1]) for x in labels if x.lower().startswith("name:")}
    cards = {_name_key(DEGREE_TAIL.sub("", str((p.get("card") or {}).get("name") or (p.get("profile") or {}).get("name") or "")))
             for p in data.get("people", [])}
    return [x for x in _map_leads(out) if _name_key(x["who"]) not in searched | cards]


def budget(folder: Path) -> dict:
    """The LinkedIn pages left at this company: Relate reads this first, and stops at zero. `leads`
    are map.md's recruiter and `name:` leads that no search has reached yet."""
    rel = relate_status(folder)
    held = _held(folder / "outreach")
    total = rel.get("total") or {k: int((rel.get("pages") or {}).get(k) or 0) for k in BUDGET}
    total = {k: max(int(total.get(k) or 0), held.get(k, 0)) for k in BUDGET}
    left = {k: max(0, BUDGET[k] - int(total.get(k) or 0)) for k in BUDGET}
    return {"total": {k: int(total.get(k) or 0) for k in BUDGET}, "budget": BUDGET, "left": left,
            "approved": rel.get("approved"), "spent": not any(left.values()) and not rel.get("approved"),
            "leads": _unreached(folder / "outreach")}


HEADWORD = re.compile(r"\b(Head|Director|Chief|C[TEORI]O|CISO|GM|General Manager)\b")


def _linkedin(out: Path) -> dict:
    f = out / "linkedin.json"
    try:
        return json.loads(f.read_text()) if f.exists() else {}
    except ValueError:
        return {}


def _records(out: Path):
    """(slug, record) for each people/*.json, then each candidates/*.json not chosen."""
    seen = set()
    for d in ("people", "candidates"):
        for g in sorted((out / d).glob("*.json")):
            if g.stem in seen:
                continue
            seen.add(g.stem)
            try:
                yield g.stem, json.loads(g.read_text())
            except ValueError:
                continue


def _ties(out: Path) -> list:
    """The `- possible tie:` lines under discovery.md's `## Paths`."""
    disc = out / "discovery.md"
    sec = re.search(r"(?ms)^## Paths\s*$(.*?)(?=^## |\Z)", disc.read_text()) if disc.exists() else None
    return [x.strip() for x in (sec[1] if sec else "").splitlines() if re.match(r"\s*- possible tie:", x, re.I)]


def _company_id(folder: Path) -> str | None:
    """The applied company's LinkedIn id from state/outreach.yaml, by the folder's company name."""
    ws = folder.parent.parent
    name = re.sub(r"[^a-z0-9]", "", folder.name.split(" - ")[0][11:].lower())
    comps = ((_cache(ws).get("linkedin_ids") or {}).get("companies") or {}) if name else {}
    return next((str(i) for n, i in comps.items() if re.sub(r"[^a-z0-9]", "", str(n).lower()) == name), None)


def _first_degree_gap(folder: Path, data: dict) -> dict:
    """The company page's "N connections work here" (a `kind: company` record merge keeps) against
    the first-degree search, which can read as empty while the page shows connections. A refusal when
    the page counted some, the search found none and discovery.md's `## Paths` holds no `possible tie:` line; warnings when the page wasn't read or
    its connections link searched another id (a namesake's page)."""
    fd = [s for s in data.get("searches", []) if str(s.get("search") or "").startswith("first-degree")]
    found = [p for p in data.get("people", []) if any(str(x).startswith("first-degree") for x in p.get("searches") or [])]
    used = {x for s in fd for x in re.findall(r"\d+", str((s.get("filters") or {}).get("currentCompany") or ""))}
    own = _company_id(folder)
    want = used | ({own} if own else set())
    page = next((c for c in (data.get("companies") or {}).values() if str(c.get("id")) in want), None)
    if not page:
        return {"warnings": [("no company record for this company's own page in linkedin.json: its \"connections work here\" "
                              "line went unchecked against the first-degree search (step 1)")] if fd else []}
    warnings = []
    links = set(re.findall(r"\d+", str(page.get("connection_ids") or "")))
    if links and used and not links & used:
        warnings.append(f"the first-degree search ran on {', '.join(sorted(used))} and the company page's connections link "
                        f"on {', '.join(sorted(links))}: a namesake's page? (step 1)")
    n = int(page.get("connection_count") or 0)
    if n and not found and not _ties(folder / "outreach"):
        names = ", ".join(page.get("connection_names") or [])
        return {"warnings": warnings, "refuse": f"the company page shows {n} connection(s) working here"
                + (f" ({names})" if names else "") + " and the first-degree search found none: run it again, open the "
                "page's connections link once, or write a `- possible tie:` line for each under discovery.md's `## Paths` "
                "(step 2); --approved <date> where the owner waived it"}
    return {"warnings": warnings}


def set_relate(folder: Path, status: str, kind: str | None, pages: str | None, approved: str | None = None) -> dict:
    if status not in ("ok", "blocked"):
        raise SystemExit("relate <folder> ok|blocked [--kind linkedin|chrome] [--pages s,p,c]")
    n = [int(x) for x in (pages or "").split(",") if x.strip().isdigit()]
    prev = relate_status(folder)
    runs = prev.get("runs") or ([{k: prev.get(k) for k in ("date", "status", "kind", "pages")}] if prev.get("status") else [])
    run = {"date": date.today().isoformat(), "status": status, "kind": kind if status == "blocked" else None,
           "pages": dict(zip(("search", "profile", "company"), n))}
    runs.append(run)
    # The budget is the company's, not the run's: a re-run spends what is left (critique, 2026-11-10).
    total = {k: sum(int((r.get("pages") or {}).get(k) or 0) for r in runs) for k in ("search", "profile", "company")}
    over = {k: total[k] - BUDGET[k] for k in BUDGET if total[k] > BUDGET[k]}
    # A run that reads no LinkedIn page (a re-choice from saved records) spends nothing and is never refused.
    if over and any(run["pages"].values()) and not approved and not prev.get("approved"):
        raise SystemExit(f"over the company's page budget by {over}: the owner's word, recorded in "
                         "state/decisions.md, goes with --approved <its date>")
    # Every leader card is weighed before the choice stands (critique, 2026-11-10: a US VP of
    # Presales and a "Value Engineering Leadership" card were never tagged or ranked).
    lead = re.compile(r"\b(VP|Vice President|Head|Director|Chief|Leadership|SVP|EVP|GM|General Manager)\b")
    untagged = []
    for g in sorted((folder / "outreach" / "candidates").glob("*.json")):
        if (folder / "outreach" / "people" / g.name).exists():
            continue
        try:
            c = json.loads(g.read_text())
        except ValueError:
            continue
        if lead.search(str(c.get("title") or "")) and not (c.get("relevance") and c.get("seniority")):
            untagged.append(c.get("name") or g.stem)
    if status == "ok" and untagged and not approved:
        raise SystemExit(f"{len(untagged)} leader card(s) with no relevance and seniority: {', '.join(untagged[:12])}. "
                         "Tag each in candidates/ (step 5), or pass --approved <date> where the owner waived it")
    # A function leader is a claim: a title that says Head, Director, Chief or GM, or a quoted line.
    # A "VP, Architect & Member of Tech Staff" once went in first as one; it held the posting's own
    # title family, a sibling.
    loose = [c.get("name") or slug for slug, c in _records(folder / "outreach")
             if c.get("relevance") == "function_leader" and not c.get("relevance_source") and not HEADWORD.search(str(c.get("title") or ""))]
    if status == "ok" and loose and not approved:
        raise SystemExit(f"{len(loose)} function leader(s) with no relevance_source and no Head, Director, Chief or GM in "
                         f"the title: {', '.join(loose[:12])}. Quote the line that makes each the function's leader as "
                         "relevance_source, or tag one who holds the posting's own title family `relevance: sibling` (step 5)")
    out = folder / "outreach"
    warnings = []
    if status == "ok":
        # A warning, not a refusal: the page budget may have run out before the recruiter's turn.
        unreached = _unreached(out)
        warnings += [f"map.md's recruiter lead {x['who']} was never searched (a name:{x['who']} search); say why in discovery.md"
                     for x in unreached if x["kind"] == "recruiter"]
        data = _linkedin(out)
        labels = {str(s.get("search") or "") for s in data.get("searches", [])} | \
                 {str(x) for p in data.get("people", []) for x in p.get("searches") or []}
        variants = sorted(x for x in labels if x.startswith("leaders"))
        if len(variants) >= 3 and unreached:
            warnings.append(f"{len(variants)} leaders searches ran ({', '.join(variants)}) while map.md's leads "
                            f"{', '.join(x['who'] for x in unreached)} were never searched: a name: search goes before a "
                            "third leaders search (step 2)")
        tie = _first_degree_gap(folder, data)
        if tie.get("refuse") and not approved:
            raise SystemExit(tie["refuse"])
        warnings += tie.get("warnings") or []
    rec = {**run, "runs": runs, "total": total, "budget": BUDGET, "over": over or None,
           "approved": approved or prev.get("approved"), "warnings": warnings or None}
    (folder / "outreach").mkdir(exist_ok=True)
    (folder / "outreach" / "relate.json").write_text(json.dumps(rec, indent=1) + "\n")
    return rec


def _mutual(text: str) -> tuple[int, list]:
    """'A, B & 31 other mutual connections' -> (33, [A, B]); 'A is a mutual connection' -> (1, [A])."""
    t = str(text or "")
    m = re.match(r"(.+?)\s+(?:is|are) (?:a )?mutual connections?", t)
    if m:
        names = [x.strip() for x in re.split(r",|&| and ", m[1]) if x.strip()]
        # "LinkedIn Member" is LinkedIn's mask for a hidden name: a mutual, never a name.
        return len(names), [x for x in names if not MASKED.match(x)]
    m = re.match(r"(.+?)\s*(?:&|\band\b)\s*(\d+) other mutual connections?", t)
    if m:
        names = [x.strip() for x in m[1].split(",") if x.strip()]
        return len(names) + int(m[2]), [x for x in names if not MASKED.match(x)]
    return 0, []



MONTHS = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}
SPAN = re.compile(r"^((?:[A-Za-z]{3,9}\.? )?\d{4})\s*[-–]\s*((?:[A-Za-z]{3,9}\.? )?\d{4}|Present)\b")
EMPLOYMENT = r"(?:Full-time|Part-time|Contract|Self-employed|Internship|Freelance|Seasonal|Apprenticeship|Permanent)"
TENURE = re.compile(r"^(?:" + EMPLOYMENT + r"\s*·\s*)?\d+\s*(?:yrs?|mos?)(?:\s+\d+\s*mos?)?$")
ORG_TAIL = ("", "inc", "llc", "ltd", "corp", "corporation", "co", "technologies", "technology", "labs", "systems",
            "group", "holdings", "software", "hq", "db")


def _ym(text: str, end: bool = False) -> str | None:
    """'Aug 2017' -> '2017-08'; '2019' -> '2019-01', or '2019-12' at the end of a span; Present -> None."""
    m = re.match(r"(?:([A-Za-z]{3})[A-Za-z]*\.? )?(\d{4})", str(text or "").strip())
    if not m:
        return None
    mon = MONTHS.get((m[1] or "").lower()) or (12 if end else 1)
    return f"{m[2]}-{mon:02d}"


def _history_orgs(ws: Path) -> list:
    """What a profile's experience is matched against: the bank's employers and every `related`
    entry in state/outreach.yaml, customers included, each with the names it may go by."""
    orgs = []
    for r in _facts(ws).get("roles") or []:
        names = {str(x) for x in (r.get("company"), r.get("linkedin_company")) if x}
        if names:
            orgs.append({"kind": "employer", "what": r.get("company") or r.get("linkedin_company"), "role": r.get("id"),
                         "names": names})
    for r in _cache(ws).get("related") or []:
        if r.get("name"):
            # `names:` lists the LinkedIn names it also goes by ("Globex Global Tech"), set by the owner.
            orgs.append({"kind": r.get("kind") or "partner", "what": r["name"], "role": r.get("role"),
                         "names": {str(r["name"])} | {str(x) for x in r.get("names") or [] if x},
                         "owner_start": r.get("start"), "owner_end": r.get("end")})
    return orgs


def _org_is(line: str, names: set) -> bool:
    """Whether an experience line names the org: the company part of "Globex · Full-time", equal to
    a name or that name and a corporate suffix ("Initrode Technologies")."""
    c = re.sub(r"[^a-z0-9]", "", re.split(r"\s+·\s+", line)[0].lower())
    for n in names:
        k = re.sub(r"[^a-z0-9]", "", n.lower())
        if k and c.startswith(k) and c[len(k):] in ORG_TAIL:
            return True
    return False


def _tenure(line: str) -> int | None:
    """A group's tenure line in months: "Full-time · 10 yrs 1 mo" -> 121."""
    y, m = re.search(r"(\d+)\s*yrs?\b", line), re.search(r"(\d+)\s*mos?\b", line)
    return (int(y[1]) * 12 if y else 0) + (int(m[1]) if m else 0) if y or m else None


def _experience_shared(lines: list, orgs: list) -> list:
    """Provisional `shared` entries from a profile's saved experience lines: each employer or related
    org the lines name, with the person's own dates there (a consultant's years at a customer of the
    owner's once went unread). A group ("Acme", "4 yrs 6 mos", then its
    titles) spans its first start to its last end, inside the tenure its second line gives: the single
    positions after it carry no employment type at times, and their spans are not the group's (a
    group's 2006 to 2021 for a person there from 2011). A single position's company is the
    line directly above its span, never a description line ("Key accounts:", "Globex")."""
    lines = [str(x).strip() for x in lines or []]
    found = {}
    for i, line in enumerate(lines):
        for o in orgs:
            if not _org_is(line, o["names"]):
                continue
            spans = []
            if i + 1 < len(lines) and TENURE.match(lines[i + 1]):
                for j in range(i + 2, len(lines)):
                    if re.search(r"\S\s+·\s+" + EMPLOYMENT, lines[j]) or (j + 1 < len(lines) and TENURE.match(lines[j + 1])):
                        break
                    if SPAN.match(lines[j]):
                        spans.append(SPAN.match(lines[j]))
                n = _tenure(lines[i + 1])
                if spans and n:
                    first = spans[0][2]
                    top = _months(date.today().isoformat()) if first.lower() == "present" else _months(_ym(first, end=True))
                    floor = top - n - 1  # LinkedIn counts both end months; a month's slack for its rounding
                    spans = [m for m in spans if (_months(_ym(m[1])) or 0) >= floor]
            elif not (i and TENURE.match(lines[i - 1])) and i + 1 < len(lines) and SPAN.match(lines[i + 1]):
                spans = [SPAN.match(lines[i + 1])]
            if not spans:
                continue
            start = min(_ym(m[1]) for m in spans)
            ends = [None if m[2].lower() == "present" else _ym(m[2], end=True) for m in spans]
            end = None if None in ends else max(ends)
            prev = found.get(o["what"])
            if prev:  # two stints at one org: the whole span
                start = min(start, prev["their_start"])
                end = None if not end or not prev.get("their_end") else max(end, prev["their_end"])
            found[o["what"]] = {k: v for k, v in {
                "kind": o["kind"], "what": o["what"], "role": o.get("role"), "their_start": start, "their_end": end,
                "owner_start": str(o["owner_start"]) if o.get("owner_start") else None,
                "owner_end": str(o["owner_end"]) if o.get("owner_end") else None,
                "provisional": True, "source": f"linkedin.json experience: {line}"}.items() if v is not None}
    return list(found.values())


def candidates(ws: Path, folder: Path) -> list:
    """A provisional record in candidates/ for every card a leaders or name search returned and
    every first-degree card, each scored, so the choice is made on numbers and none is skipped
    (critique, 2026-11-10: three company-filtered leader cards got no record). A file already there
    is the agent's, enriched, and is scored as it stands."""
    out = folder / "outreach"
    f = out / "linkedin.json"
    people = json.loads(f.read_text()).get("people", []) if f.exists() else []
    roles, size = _roles(ws), _map_size(out)
    orgs = _history_orgs(ws)
    settled = _settled(ws)
    related, chain, finance = _related(ws), _chain(out), _finance(out)
    (out / "candidates").mkdir(parents=True, exist_ok=True)
    rows = []
    for p in people:
        c = p.get("card") or {}
        lead = any(str(s).startswith(("leaders", "name:")) for s in p.get("searches") or [])
        # A director or above the shared searches found is weighed too (critique, 2026-11-10: a
        # Head of Professional Services GTM, found by shared-employer, never got a record).
        shared_lead = any(str(s).startswith(("shared", "first")) for s in p.get("searches") or []) and \
            re.search(r"\b(Head|Director|VP|Vice President|Chief)\b", str(c.get("headline") or ""))
        if not (lead or shared_lead or str(c.get("degree") or "").startswith("1st")):
            continue
        if (out / "people" / f"{p['slug']}.json").exists():
            continue  # chosen already: a re-run never puts a target back among the candidates
        cf = out / "candidates" / f"{p['slug']}.json"
        if cf.exists():
            rec = json.loads(cf.read_text())
        else:
            n, names = _mutual(c.get("mutual"))
            n2, more = _mutual((p.get("profile") or {}).get("mutual"))
            names, n = names + [x for x in more if x not in names], max(n, n2)
            rec = {"slug": p["slug"], "name": c.get("name") or (p.get("profile") or {}).get("name"),
                   "title": _clean_title(c.get("headline")) or None, "location": c.get("location"), "linkedin": p.get("url"),
                   "degree": str(c.get("degree") or "").replace("+", "") or None, "degree_source": "search card",
                   "mutual_count": n, "mutual_names": names, "searches": p.get("searches"),
                   "profile_read": bool(p.get("profile")), "provisional": True}
            cf.write_text(json.dumps({k: v for k, v in rec.items() if v not in (None, [], "")}, indent=1,
                                     ensure_ascii=False) + "\n")
        rec["mutual_names"] = [x for x in rec.get("mutual_names") or [] if not MASKED.match(str(x))] or None
        rec["name"] = DEGREE_TAIL.sub("", str(rec.get("name") or "")).strip() or None  # a card read by an older script
        # Every saved experience line against their employers and every related org, customers included:
        # a provisional entry with their dates, which render asks the owner to date where it can't.
        have = {str(s_.get("what") or "").lower() for s_ in rec.get("shared") or []}
        found = [s_ for s_ in _experience_shared(p.get("experience"), orgs) if s_["what"].lower() not in have]
        if found:
            rec["shared"] = (rec.get("shared") or []) + found
        rec = {k: v for k, v in rec.items() if v is not None}
        s = score(_as_candidate(rec, size, related, chain, _degree(c.get("degree")), finance), roles, settled)
        rec["estimate"] = s["estimate"]
        cf.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
        rows.append({"slug": rec["slug"], "name": rec.get("name"), "title": rec.get("title"), "location": rec.get("location"),
                     "degree": rec.get("degree"), "searches": rec.get("searches"), "estimate": s["estimate"],
                     "shared": [s_.get("what") for s_ in rec.get("shared") or []] or None,
                     "base_why": s["base_why"], "file": str(cf)})
    return sorted(rows, key=lambda r: -r["estimate"])


def _map_size(out: Path) -> str | None:
    """The headcount Map wrote once (`size: 5,156` in map.md), which every record at the company shares."""
    f = out / "map.md"
    m = re.search(r"(?im)^\W*size:\s*([\d,]+)", f.read_text()) if f.exists() else None
    return m[1] if m else None


# A sector whose VPs are a corporate title, not an executive's (a "VP, Architect" at a crypto bank
# is a senior IC).
FINANCE = re.compile(r"\b(financ\w*|bank\w*|capital markets|asset management|investment\w*|brokerage|trading|"
                     r"crypto\w*|digital assets?|insurance|fintech|payments)\b", re.I)


def _finance(out: Path) -> bool:
    """Whether map.md's `sector:` line says finance, where VP is read as director-level."""
    f = out / "map.md"
    m = re.search(r"(?im)^\W*sector:\s*(.+)", f.read_text()) if f.exists() else None
    return bool(m and FINANCE.search(m[1]))


def _as_director(q: dict, finance: bool) -> bool:
    """A VP at a finance firm, read as director-level: no seniority factor. True when it changed."""
    if finance and (q.get("seniority") or _seniority(q.get("title"))) == "vp":
        q["seniority"] = "director"
        return True
    return False


# What a `chain:` line holds when Map found none: "none found", "not published", "unknown", "n/a",
# "(none)", "-" (critique, 2026-11-10: each of these switched the leaders rule off).
CHAINLESS = re.compile(r"^(?:none|no|not|nobody|nothing|unknown|unpublished|unclear|n/?a|tbd)(?:\b|$)", re.I)


def _chain(out: Path) -> bool:
    """Whether map.md publishes the hiring chain: a `chain:` line (or a `chain:` heading and the line
    under it) that names someone, not one that says there is none."""
    mp = out / "map.md"
    if not mp.exists():
        return False
    lines = [re.sub(r"[*_`]", "", x).strip() for x in mp.read_text().splitlines()]
    for i, line in enumerate(lines):
        m = re.match(r"^\W*chain\s*:\s*(.*)$", line, re.I)
        if not m:
            continue
        said = m[1].strip() or next((x for x in lines[i + 1:] if x), "")
        said = re.sub(r"^[\s(\[\-–—.:]+", "", said)
        if said and not CHAINLESS.match(said):
            return True
    return False


def _holds_seat(title) -> bool:
    """Whether a title is the CEO's, the CTO's or a founder's own: CHAIN_TITLE at the start of its
    first piece (split on | , ; • · " at " and "@", parentheticals left out), and not a mention of one."""
    t = re.sub(r"\([^)]*\)", " ", str(title or "")).strip()
    first = re.split(r"\s*(?:\||,|;|•|·|\s[-–—]\s|@|\bat\b)\s*", t, maxsplit=1)[0].strip()
    return bool(CHAIN_TITLE.match(first)) and not NOT_THE_SEAT.search(first)


def _leaders_rule(q: dict, chain: bool) -> str | None:
    """At a company of 200 or fewer with no published chain, the CEO, the CTO and the founders are
    the chain: relevance hiring_manager, with the rule as its source (the CEO
    and a founder at 35 people scored as executives). Sets it on `q` where Relate didn't, and returns
    the note render shows; None where the rule doesn't apply or Relate already applied it."""
    n = _size(q.get("company_size"))
    if chain or not n or n > SMALL or not _holds_seat(q.get("title")):
        return None
    if q.get("relevance") not in (None, "", "executive", "function_leader"):
        return None
    q["relevance"] = "hiring_manager"
    q["relevance_source"] = f"company of {n}, no published chain (Relate, leaders rule)"
    return f"leaders rule: company of {n}, no published chain"


def _settled(ws: Path) -> int:
    """Messages with a recorded reply or no-reply across every folder: what tests a prior."""
    return sum(1 for r in _last_outcomes(ws).values() if r.get("what") in ("replied", "no-reply"))


def _rows(ws: Path, folder: Path, settled: int | None = None) -> list:
    """Each kept record at a folder scored as targets.md shows it, as (file, record, row): render's
    rows, and what `_inmail_overflow` ranks the other open applications by, so two renders never
    read one folder's fresh numbers against another's stale ones (critique, 2026-11-10)."""
    out = folder / "outreach"
    roles = _roles(ws)
    size = _map_size(out)
    finance = _finance(out)
    written = str(_linkedin_date(out) or "")
    related = _related(ws)
    chain = _chain(out)
    cards = _card_degrees(out)
    settled = _settled(ws) if settled is None else settled
    recs = []
    for f in sorted((out / "people").glob("*.json")):
        try:
            recs.append(json.loads(f.read_text()) | {"_stem": f.stem})
        except ValueError:
            continue
    def base(p, stem):
        q = _with_dates({**p, "company_size": size} if size else dict(p), related)
        q.pop("_stem", None)
        card = cards.get(p.get("slug") or stem)
        if card and not q.get("degree_card"):
            q["degree_card"] = card  # the card's degree stands where the record's disagrees
        return q, _leaders_rule(q, chain)
    est = {}
    for p in recs:  # each contact's own estimate first: a via target's introduction starts with it
        if not p.get("via"):
            est[DEGREE_TAIL.sub("", str(p.get("name") or "")).strip().lower()] = \
                score(base(p, p["_stem"])[0], roles, settled)["estimate"]
    rows = []
    for p in recs:
        f = out / "people" / f"{p.pop('_stem')}.json"
        if (p.get("verify") or {}).get("verdict") == "drop":
            continue
        draft = out / "drafts" / f"{p.get('slug') or f.stem}.md"
        raw = draft.read_text() if draft.exists() else ""
        head = _draft(raw)[0] if raw else {}
        q, rule = base(p, f.stem)
        notes = [rule] if rule else []
        # A hiring manager is a sourced claim: a chain: line in map.md or the record's own
        # relevance_source; otherwise it scores as the function's leader (critique, 2026-11-10),
        # and ranks between the two (a likely hiring manager once went in week 2).
        likely = q.get("relevance") == "hiring_manager" and not (q.get("relevance_source") or chain)
        if likely:
            q["relevance"] = "function_leader"
            notes.append("likely hiring manager (unsourced)")
        if q.get("segment") and not q.get("segment_source"):
            q.pop("segment")
            notes.append("segment unsourced, not counted")
        if not q.get("seniority") and _seniority(q.get("title")):
            q["seniority"] = _seniority(q.get("title"))
        if _as_director(q, finance):
            notes.append("a VP at a finance firm, read as director")
        # The draft decides: an opener in the record that the draft leaves out earns nothing. A draft
        # `outreach pick` set aside still decides, so a pick moves no one's estimate (review, 2026-11-10:
        # the others' rose a point each, one above the pick's, once their drafts were archived).
        held = None if draft.exists() else _archived_draft(out, p.get("slug") or f.stem)
        said = _draft(held.read_text())[0] if held else head
        if (draft.exists() or held) and not said.get("opener"):
            q["opener"] = {}
        # A record merged since `opener.read` began that doesn't say how far its source was read is not
        # taken as read on its page; `check` asks for the field.
        op = q.get("opener") or {}
        if op.get("text") and op.get("specific") and not op.get("read") and written >= READ_SINCE:
            q["opener"] = {**op, "read": "unrecorded"}
        if p.get("via") and DEGREE_TAIL.sub("", str(p["via"])).strip().lower() in est:
            q["via_estimate"] = est[DEGREE_TAIL.sub("", str(p["via"])).strip().lower()]
        unconfirmed = str(p.get("currency") or "").lower() == "unconfirmed"
        if unconfirmed:
            notes.append("role unconfirmed")
        s = score(q, roles, settled)
        # The name without a card's degree ("Pat Doe • 2nd", an older script's): it is matched against
        # the mutuals' cards and a via (critique, 2026-11-10).
        rows.append((f, p, {"slug": p.get("slug") or f.stem,
                            "name": DEGREE_TAIL.sub("", str(p.get("name") or "")).strip() or p.get("name"),
                            "title": _clean_title(p.get("title")) or None,  # never a card's private fragment
                            "linkedin": p.get("linkedin"), "degree": p.get("degree"), "channel": p.get("channel"),
                            "email": (p.get("email") or {}).get("address"), "email_status": (p.get("email") or {}).get("status"),
                            "shared": "; ".join(s_.get("what", "") + (f" ({s_.get('detail')})" if s_.get("detail") else "")
                                                for s_ in p.get("shared") or []),
                            "opener": (p.get("opener") or {}).get("text"), "draft": draft.name if draft.exists() else None,
                            "owner_reads": head.get("owner_reads"),
                            "intro_for": p.get("intro_for"), "relevance": q.get("relevance"), "segment": q.get("segment"),
                            "likely_hiring_manager": likely or None, "currency": "unconfirmed" if unconfirmed else None,
                            "variant": _variant(raw),
                            "seniority": q.get("seniority"), "mutual_names": p.get("mutual_names") or [], "notes": notes,
                            **s, "via_name": p.get("via")}))
    return rows


def _ranked(rows: list) -> list:
    """Render's order: leaders by rank, then peers; by estimate within each."""
    rows = sorted(rows, key=lambda r: -r["estimate"])
    return sorted([r for r in rows if r.get("relevance") != "peer"], key=_order) + [r for r in rows if r.get("relevance") == "peer"]


# ---- the pick ---------------------------------------------------------------------------------
# One person per application, chosen by the owner from the ranked case (owner, 2026-11-10: "For each
# application, I want to choose the single most relevant individual to reach out to. Sending 3 people
# a form letter feels like a footgun."). They may name more than one at a company, and then each named
# person is a pick (owner, 2026-11-10: two people named at one company). The others stay as research, their
# drafts archived.

def _pick(out: Path) -> dict | None:
    """outreach/pick.json as {picks: [{slug, name}], date, by}, or None when nobody is picked. A file
    written before they could name several, {slug, name, date, by}, reads as a set of one."""
    f = out / "pick.json"
    try:
        p = json.loads(f.read_text()) if f.exists() else None
    except ValueError:
        return None
    if not isinstance(p, dict):
        return None
    if p.get("slug") and "picks" not in p:
        p = {**{k: v for k, v in p.items() if k not in ("slug", "name")},
             "picks": [{"slug": p["slug"], "name": p.get("name")}]}
    picks = [{"slug": x} if isinstance(x, str) else x for x in p.get("picks") or []]
    picks = [{**x, "slug": str(x["slug"])} for x in picks if isinstance(x, dict) and x.get("slug")]
    return {**p, "picks": list({x["slug"]: x for x in picks}.values())} if picks else None


def _people(out: Path) -> dict:
    """Every people/*.json at a folder, by slug: the record's own, else the file's stem, as `_rows`
    names a row and its draft (review, 2026-11-10: `pick` keyed by stem refused the slug targets.json
    showed, and archived the pick's own draft)."""
    recs = {}
    for f in sorted((out / "people").glob("*.json")):
        try:
            p = json.loads(f.read_text())
        except ValueError:
            continue
        if isinstance(p, dict):
            recs[str(p.get("slug") or f.stem)] = p
    return recs


def _dropped(p: dict | None) -> bool:
    """A record Verify dropped: render leaves it out, so it is no pick and no introduction."""
    return ((p or {}).get("verify") or {}).get("verdict") == "drop"


def _intro_slug(out: Path, slug: str, recs: dict | None = None, skip=()) -> str | None:
    """The first-degree contact whose record names `slug`'s person in `intro_for`: the introduction
    route to them. Where several do, the one the person's `via` names, else the first by slug. A
    record Verify dropped is no route, as render shows none (review, 2026-11-10), and neither is one
    in `skip`, a pick of their own."""
    recs = _people(out) if recs is None else recs
    me = recs.get(slug) or {}
    key = _name_key(me.get("name"))
    if not key or _dropped(me):
        return None
    found = [s for s, p in recs.items() if s != slug and s not in skip and not _dropped(p) and p.get("intro_for")
             and _name_key(p["intro_for"]) == key]
    via = _name_key(me.get("via")) if me.get("via") else None
    named = [s for s in found if via and _name_key(recs[s].get("name")) == via]
    return (named or found or [None])[0]


def _picks(out: Path, recs: dict | None = None) -> tuple[list, list]:
    """pick.json's picks, each {slug, name}, split into those whose person still has a row (a record
    that is there and Verify kept) and the rest. Render, check, list and the credits all read the
    picks through this, so a pick render has thrown out passes nowhere (review, 2026-11-10)."""
    chosen = _pick(out)
    if not chosen:
        return [], []
    recs = _people(out) if recs is None else recs
    live = [x for x in chosen["picks"] if x["slug"] in recs and not _dropped(recs[x["slug"]])]
    return live, [x for x in chosen["picks"] if x not in live]


def _written(out: Path, live: list, recs: dict | None = None) -> list:
    """The slugs written to at a picked folder: each pick, its introduction contact before it."""
    recs = _people(out) if recs is None else recs
    names = {x["slug"] for x in live}
    slugs = []
    for x in live:
        intro = _intro_slug(out, x["slug"], recs, names)
        slugs += ([intro] if intro else []) + [x["slug"]]
    return slugs


def _archived_draft(out: Path, slug: str) -> Path | None:
    """`slug`'s draft in the newest archive/alternates-<date>/ that holds one; within it, the copy
    archived last (`<slug>.md`, then `<slug>.2.md`, `<slug>.3.md`)."""
    rx = re.compile(r"^" + re.escape(slug) + r"(?:\.(\d+))?\.md$")
    for d in sorted((out / "archive").glob("alternates-*"), reverse=True):
        hits = [(int(m[1] or 1), f) for f in d.glob("*.md") if (m := rx.match(f.name))]
        if hits:
            return max(hits)[1]
    return None


def _free(path: Path) -> Path:
    """`path`, or `<stem>.<n><suffix>` beside it when a file is there: an archive is never overwritten."""
    stem, n, free = path.stem, 2, path
    while free.exists():
        free = path.with_name(f"{stem}.{n}{path.suffix}")
        n += 1
    return free


def _refusal(out: Path, recs: dict, slug: str) -> str | None:
    """Why `slug` can't be a pick, or None: no record carries it, or Verify dropped it."""
    if slug not in recs:
        known = ", ".join(sorted(recs)) or "none"
        f = out / "people" / f"{slug}.json"
        try:
            held = str(json.loads(f.read_text()).get("slug") or "") if f.exists() else ""
        except (ValueError, AttributeError):
            held = ""
        if held in recs:
            return f"people/{slug}.json holds the record whose slug is {held}, the one targets.json shows: pick {held}"
        return (f"no people/{slug}.json in {out}, and no record there with the slug {slug} "
                f"(people here, by the slug targets.json shows: {known})")
    if _dropped(recs[slug]):
        return f"Verify dropped {slug}; render leaves the record out, so it can't be the one written to"
    return None


def pick(ws: Path, folder: Path, slugs) -> dict:
    """Record the owner's picks in outreach/pick.json, move every other draft to
    outreach/archive/alternates-<date>/ (each pick's own and its introduction contact's stay), bring a
    pick's draft back from the newest alternates archive when it sits there, and render again. They may
    name more than one at a company, and each is a pick (owner, 2026-11-10); picking again replaces
    the set, so a pick they leave out is archived like any other draft."""
    out = folder / "outreach"
    slugs = list(dict.fromkeys([slugs] if isinstance(slugs, str) else slugs))
    if not slugs:
        raise SystemExit("pick <folder> <slug> [<slug> ...]: name the person to write to")
    recs = _people(out)
    refused = [r for r in (_refusal(out, recs, s) for s in slugs) if r]
    if refused:
        raise SystemExit("\n".join(refused))
    intros = {s: _intro_slug(out, s, recs) for s in slugs}
    # drafts/<slug>.md is one file: a contact named beside the person they introduce would need two.
    both = [(s, i) for s, i in intros.items() if i in slugs]
    if both:
        raise SystemExit("\n".join(f"{i} is the introduction to {s} (their record's `intro_for`), and drafts/{i}.md is "
                                   f"that note: name {s} and the note comes with them, or {i} without {s}"
                                   for s, i in both))
    day = date.today().isoformat()
    before = _pick(out)
    picks = [{"slug": s, "name": DEGREE_TAIL.sub("", str(recs[s].get("name") or "")).strip() or s} for s in slugs]
    (out / "pick.json").write_text(json.dumps({"picks": picks, "date": day, "by": "owner"},
                                              indent=1, ensure_ascii=False) + "\n")
    keep = [x for s in slugs for x in ([s] + ([intros[s]] if intros[s] else []))]
    drafts = out / "drafts"
    restored, moved = [], []
    for s in keep:
        live = drafts / f"{s}.md"
        held = None if live.exists() else _archived_draft(out, s)
        if held:
            drafts.mkdir(parents=True, exist_ok=True)
            held.rename(live)
            restored.append({"from": str(held.relative_to(out)), "to": str(live.relative_to(out))})
    archive = out / "archive" / f"alternates-{day}"
    for f in sorted(drafts.glob("*.md")) if drafts.is_dir() else []:
        if f.stem in keep:
            continue
        archive.mkdir(parents=True, exist_ok=True)
        to = _free(archive / f.name)
        f.rename(to)
        moved.append({"from": str(f.relative_to(out)), "to": str(to.relative_to(out))})
    kept = [f"drafts/{s}.md" for s in keep if (drafts / f"{s}.md").exists()]
    res = render(ws, folder)
    # In the case's order, as targets.json lists them; `pick`, `name` and `intro` name the first.
    rank = {s: i for i, s in enumerate(res.get("picks") or [])}
    picks = sorted(({**x, "intro": intros[x["slug"]]} for x in picks), key=lambda x: rank.get(x["slug"], len(rank)))
    return {"folder": folder.name, "picks": picks, "pick": picks[0]["slug"], "name": picks[0]["name"],
            "intro": picks[0]["intro"], "previous": [x["slug"] for x in (before or {}).get("picks") or []],
            "kept": kept, "restored": restored, "moved": moved,
            "archive": str(archive.relative_to(out)) if moved else None, "render": res}


def render(ws: Path, folder: Path) -> dict:
    out = folder / "outreach"
    roles = _roles(ws)
    size = _map_size(out)
    finance = _finance(out)
    relate = relate_status(folder).get("status") or "none"
    related = _related(ws)
    settled = _settled(ws)
    rows = []
    triples = _rows(ws, folder, settled)
    for f, p, row in triples:
        if p.get("estimate") != row["estimate"]:  # one number, the one targets.md shows (critique, 2026-11-10)
            f.write_text(json.dumps({**p, "estimate": row["estimate"]}, indent=1, ensure_ascii=False) + "\n")
        rows.append(row)
    if not rows:
        return {"people": 0, "skipped": f"no people/*.json to render in {out}"}
    rows.sort(key=lambda r: -r["estimate"])
    # Leaders first, then the paths to them: a peer who answers is worth less to the application
    # than a leader who might (critique, 2026-11-10: the table led with two peers).
    ordered = _ranked(rows)
    li, credits = _linkedin_account(ws)
    over, queued, companies, spent, month_of = _inmail_overflow(ws, folder, ordered, credits) if credits is not None \
        else (set(), 0, 0, 0, {})
    for r in rows:
        r["needs_credits"] = r["slug"] in over or None
    # The owner's picks (owner, 2026-11-10: one person per application, or each one they name), in the
    # case's order. A pick whose record is gone or was dropped is no pick: with none left, the case
    # shows again, and a line says so either way.
    chosen = _pick(out)
    recs = _people(out)
    named = {x["slug"] for x in (chosen or {}).get("picks") or []}
    tops = [r for r in ordered if r["slug"] in named]
    gone = [x for x in (chosen or {}).get("picks") or [] if x["slug"] not in {r["slug"] for r in tops}]
    intros = {}
    for t in tops:
        islug = _intro_slug(out, t["slug"], recs, named)
        intro = next((r for r in ordered if r["slug"] == islug), None)
        if intro:
            intros[t["slug"]] = intro
    first = tops[0] if tops else None
    meta = {"date": date.today().isoformat(), "folder": folder.name, "relate": relate,
            "picks": [r["slug"] for r in tops], "intros": {k: v["slug"] for k, v in intros.items()},
            "pick": first["slug"] if first else None,
            "intro": intros[first["slug"]]["slug"] if first and first["slug"] in intros else None, "people": rows,
            "note": "Reply estimates are priors until `employmentcrew outreach calibrate` has outcomes."}
    (out / "targets.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n")
    rows = ordered
    company = folder.name.split(' - ')[0][11:]
    lines = [f"# Outreach targets: {company}", ""]
    on = (chosen or {}).get("date") or "an unrecorded date"
    if len(tops) == 1:
        intro = intros.get(first["slug"])
        lines += [f"{date.today():%Y-%m-%d}. The owner picked {first['name']} on {on}: "
                  "one person per application (owner, 2026-11-10). Write to them alone"
                  + (f", the introduction through {intro['name']} first" if intro else "")
                  + "; the others found are research, their drafts archived, and none is sent unless they name them. "
                  "The estimates are the chance of any reply, not an interview, and are priors, not measurements, until "
                  "outcomes are recorded (`employmentcrew outreach outcome`, then `calibrate`). Nothing here has been sent.", ""]
    elif tops:
        lines += [f"{date.today():%Y-%m-%d}. The owner picked {_and([r['name'] for r in tops])} on {on}, each a pick: "
                  "one person per application, or each one they name (owner, 2026-11-10). Write to them alone, one a "
                  "week, the higher-ranked first" + (", each introduction before the person it introduces" if intros else "")
                  + "; the others found are research, their drafts archived, and none is sent unless they name them. "
                  "The estimates are the chance of any reply, not an interview, and are priors, not measurements, until "
                  "outcomes are recorded (`employmentcrew outreach outcome`, then `calibrate`). Nothing here has been sent.", ""]
    else:
        lines += [f"{date.today():%Y-%m-%d}. The case for one pick: the hiring chain first, then the function's leaders, "
                  "then other leaders, then the role's siblings, then the paths to them; within each, by the estimated "
                  "chance of a reply (any reply, not an interview). The estimates are priors, not measurements, until "
                  "outcomes are recorded (`employmentcrew outreach outcome`, then `calibrate`). Nothing here has been sent.", ""]
    rel = relate_status(folder)
    if rel.get("over") and not rel.get("approved"):
        lines += [f"**Over the LinkedIn page budget** ({rel['total']['search']} searches and {rel['total']['profile']} profile "
                  f"pages against {BUDGET['search']} and {BUDGET['profile']}), with no ruling in decisions.md.", ""]
    if relate != "ok":
        lines += ["**Provisional: LinkedIn was not read here** (Relate " + ("was blocked" if relate == "blocked" else "has not run")
                  + "), so connections and shared history are unknown and this company still counts as pending.", ""]
    if gone:
        who = _and([x.get("name") or x["slug"] for x in gone])
        lines += [(f"**pick.json names {who}, whose record is gone or was dropped by Verify:** "
                   + ("nobody is picked, and the owner picks again." if not tops
                      else f"{'they are' if len(gone) > 1 else 'that is'} no pick, and the owner picks again.")), ""]
    def cells(r):  # who, role here, connection and channel, as every table here shows them
        who = (f"[{r['name']}]({r['linkedin']})" if r.get("linkedin") else str(r["name"])) + (f", {r['title']}" if r.get("title") else "")
        conn = f"{r['degree'] or 'none'}; {r['shared'] or 'nothing shared'}"
        role = (f"path to {r['intro_for']}" if r.get("intro_for") else "peer" if r.get("relevance") == "peer"
                else str(r.get("relevance") or "-").replace("_", " ")) + (f" ({'; '.join(r['notes'])})" if r.get("notes") else "")
        chan = (f"introduction via {r['via_name']}; {r['channel']} if none comes" if r.get("via_name") else r["channel"]) or "-"
        if r["channel"] == "email":
            chan = f"email ({r['email_status'] or 'none'})"
        if r.get("needs_credits"):
            chan += " (needs credits; a connection note if none are left)"
        return [who, role, conn, chan, f"{r['estimate']}%"]
    def link(r):
        return f"[{r['draft']}](drafts/{r['draft'].replace(' ', '%20')})" if r.get("draft") else None
    def draft_cell(r):
        return ((link(r) or "-") + (f", variant {r['variant']}" if r.get("variant") else "")
                + (", listen before sending" if r.get("owner_reads") else ""))
    def credit(r):  # the month whose InMail credits this one waits for, past this month's
        m = month_of.get(r["slug"])
        return f"; InMail on month {m + 1}'s credits, a connection note if none are left" if m else ""
    word = {"inmail": "InMail", "email": "email", "connection_note": "a connection note", "message": "a message"}
    def by(r):
        return word.get(r.get("channel"), r.get("channel") or "its channel")
    def drafted(r):
        return f", {link(r)}" if link(r) else ", no draft yet"
    if tops:
        # The send order is the picks', in the case's order: each one's introduction first when there
        # is one, its fallback after. With two picks or more, one a week at the company, the
        # higher-ranked first: people in one org compare notes (owner, 2026-11-10: two people named at one company).
        sends = [r for t in tops for r in ([intros[t["slug"]]] if t["slug"] in intros else []) + [t]]
        lines += ["## Write to", "", "| Who | Role here | Connection | Channel | Reply est. | Draft |",
                  "|---|---|---|---|---|---|"]
        for r in sends:
            lines.append("| " + " | ".join(cells(r) + [draft_cell(r)]) + " |")
        lines.append("")
        if len(tops) > 1:
            lines += [f"One a week at {company}, the higher-ranked first: people in one org compare notes, and a reply "
                      "changes what the next message should say.", ""]
        n = 1
        for k, top in enumerate(tops):
            when = f" (week {k + 1})" if len(tops) > 1 else ""
            intro = intros.get(top["slug"])
            if intro:
                lines += [f"{n}. {intro['name']}{when}: the introduction to {top['name']}, by {by(intro)}{drafted(intro)}.",
                          f"{n + 1}. {top['name']}: {by(top)} only if no introduction comes{drafted(top)}{credit(top)}."]
                n += 2
                continue
            if top.get("via_name"):
                # Why no note goes first, as the records say (review, 2026-11-10: "no record for them here"
                # was printed beside the contact's own row).
                vk = _name_key(top["via_name"])
                cs = next((s for s, p in recs.items() if vk and _name_key(p.get("name")) == vk), None)
                contact = recs.get(cs) if cs else None
                why = ("no record for them here, so no note is drafted" if contact is None
                       else "Verify dropped their record, so no note is drafted" if _dropped(contact)
                       else "they are a pick of their own here, so their draft is no note" if cs in named
                       else f"their record doesn't name {top['name']} in `intro_for`, so no note is kept or drafted; set "
                            "it there and pick again")
                lines.append(f"{n}. {top['name']}{when}: the introduction via {top['via_name']} first ({why}), then "
                             f"{by(top)} only if none comes{drafted(top)}{credit(top)}.")
            else:
                lines.append(f"{n}. {top['name']}{when}, by {by(top)}{drafted(top)}{credit(top)}.")
            n += 1
        listen = [t["name"] for t in tops if t.get("owner_reads")]
        if len(tops) == 1:
            lines += ["", "Nothing goes until the owner has read it" + (" and listened to the source it names" if listen
                                                                         else "") + "."]
        else:
            lines += ["", "Nothing goes until the owner has read each" + (f", and the draft to {_and(listen)} not until they "
                                                                           "has listened to the source it names" if listen else "") + "."]
        others = [r for r in rows if r["slug"] not in {s["slug"] for s in sends}]
        if others:
            lines += ["", "## Others found (research only, not to send)", "",
                      "| # | Who | Role here | Connection | Channel | Reply est. |", "|---|---|---|---|---|---|"]
            for i, r in enumerate(others, 1):
                lines.append(f"| {i} | " + " | ".join(cells(r)) + " |")
        rows = sends + others
    else:
        lines += ["| # | Who | Role here | Connection | Channel | Reply est. | Draft |", "|---|---|---|---|---|---|---|"]
        for i, r in enumerate(rows, 1):
            lines.append(f"| {i} | " + " | ".join(cells(r) + [draft_cell(r)]) + " |")
    lines += ["", "## Why each estimate", ""]
    for r in rows:
        fac = ", ".join(f"{x['why']} ×{x['x']}" for x in r["factors"])
        lines.append(f"- **{r['name']}** {r['estimate']}%: base {r['base']}% ({r['base_why']}); {fac}"
                     + (f"; capped at {round(CAP * 100)}%" if r["capped"] else "")
                     + ((f". Pending: {r['via']['why']}" if r["via"].get("pending") else f". Two paths: {r['via']['why']}")
                        if r.get("via") else "") + ".")
    if not tops:
        lines += ["", "## Write to", "",
                  ("Nobody is picked yet. The owner chooses one person from the table above, or names more than one, "
                   f"each then a pick, and `employmentcrew outreach pick \"{folder.name}\" <slug> [<slug> ...]` records "
                   "it; only the picks' drafts are written, each with the introduction to them when they have one "
                   "(owner, 2026-11-10: one person per application).")]
    lines += _paths_section(out, rows, str((_facts(ws).get("person") or {}).get("location") or ""))
    lines += _unchosen(out, roles, size, finance, related, settled)
    # Undated partnerships on the targets and on the candidates' experience lines alike.
    undated = {u for r in rows for u in re.findall(r"; ([^;]+) undated, not counted", r.get("base_why") or "")}
    for g in (out / "candidates").glob("*.json"):
        try:
            c = _with_dates(json.loads(g.read_text()), related)
        except ValueError:
            continue
        undated |= {str(s_.get("what")) for s_ in c.get("shared") or []
                    if s_.get("kind") in ("customer", "partner") and not s_.get("owner_start")}
    owner = []
    if undated:
        owner.append(f"- When did their work with {', '.join(sorted(undated))} begin and end? The answer goes into "
                     "state/outreach.yaml as `start:` and `end:` on that entry; until then nobody's years there count "
                     "as shared history.")
    if credits is None:
        owner.append("- Which LinkedIn account do they have (free, Premium Career, Premium Business, Sales Navigator or "
                     "Recruiter), and how many InMail credits does it give a month? The answer goes into "
                     "state/outreach.yaml as `linkedin: {tier: <free|premium_career|premium_business|sales_navigator|"
                     "recruiter>, inmail_credits_month: <n>}`; until then no InMail here is known to be sendable.")
    elif over:
        names = [r["name"] for r in rows if r.get("needs_credits")]
        owner.append(f"- {queued} InMail targets across {companies} open applications wait on {credits} credits a month "
                     f"({li.get('tier') or 'tier unset'})" + (f", {spent} of them spent this month already" if spent else "")
                     + f". Marked \"needs credits\" here: {', '.join(names)}; each goes as a connection note if no credit "
                     "is left when it is sent.")
    if owner:
        lines += ["", "## For the owner", "", *owner]
    (out / "targets.md").write_text("\n".join(lines) + "\n")
    return {"people": len(rows), "order": "hiring chain, function, then others; paths last; by estimate within each",
            **{k: meta[k] for k in ("picks", "intros", "pick", "intro")},
            "top": [f"{r['name']} {r['estimate']}%" for r in rows[:5]], "file": str(out / "targets.md")}


def _and(names: list) -> str:
    """Names as a sentence lists them: A; A and B; A, B and C."""
    names = [str(x) for x in names]
    return " and ".join(names) if len(names) < 3 else ", ".join(names[:-1]) + " and " + names[-1]


LEADERS = ("hiring_manager", "function_leader", "recruiter", "executive")
LEADWORD = re.compile(r"\b(VP|SVP|EVP|Vice President|Head|Director|Chief|C[TEOR]O|Leader|Leadership|GM|General Manager)\b")
# Render's ranks: a hiring manager with no source (0.5) sits between a sourced one and the
# function's leaders; a sibling after every leader and before a peer.
RANK = {"hiring_manager": 0, "function_leader": 1, "recruiter": 2, "executive": 3, "sibling": 4}


def _order(r: dict) -> tuple:
    """Rank, then a target whose role is unconfirmed after the confirmed ones in that rank, then the
    segment, then the estimate (a CEO title press contradicted ranked first)."""
    same = 0 if r.get("segment") in ("same", None) else 1
    rank = .5 if r.get("likely_hiring_manager") else RANK.get(r.get("relevance"), 5)
    late = 1 if r.get("currency") == "unconfirmed" else 0
    return (rank, late, same, -(r.get("estimate") or 0))


def _linkedin_account(ws: Path) -> tuple[dict, int | None]:
    """state/outreach.yaml's `linkedin: {tier, inmail_credits_month}`, set by the owner; a free account
    has no InMail credits. None when they haven't said."""
    li = _cache(ws).get("linkedin") or {}
    credits = li.get("inmail_credits_month")
    if credits is None and str(li.get("tier") or "").lower() == "free":
        credits = 0
    return li, (int(credits) if credits is not None else None)


def _open_folders(ws: Path, folder: Path) -> list:
    try:
        apps = open_apps(ws)
        names = {r["folder"] for r in apps} | {a["folder"] for r in apps for a in r.get("also") or []}
        found = [ws / "applications" / n for n in sorted(names)]
    except (OSError, ValueError, KeyError):
        found = sorted(p.parent.parent for p in (ws / "applications").glob("*/outreach/people"))
    return [folder] + [f for f in found if f.resolve() != folder.resolve()]


def _inmail_overflow(ws: Path, folder: Path, ordered: list, credits: int) -> tuple:
    """The InMail targets past the month's credits, across every open application: each company's
    queue in its own rank, taken a place at a time across companies (each company's first, then each
    one's second), so no one company spends the month. A tie goes by folder and slug, never to the
    folder being rendered, and the InMails sent this month at any application spend credits first
    (critique, 2026-11-10: two renders planned two InMails on one credit). Returns this folder's slugs
    past the credits, the number queued, the folders, the credits spent this month, and each of this
    folder's InMail slugs' month (0 is this one)."""
    def outcomes(out):
        f = out / "outcomes.json"
        try:
            return json.loads(f.read_text()) if f.exists() else []
        except ValueError:
            return []
    def inmail(r):
        return r.get("channel") == "inmail" and not str(r.get("degree") or "").startswith("1st")
    month = f"{date.today():%Y-%m}"
    spent = sum(1 for g in (ws / "applications").glob("*/outreach/outcomes.json") for r in outcomes(g.parent)
                if r.get("what") == "sent" and r.get("channel") == "inmail" and str(r.get("date") or "").startswith(month))
    queue = []
    for k, f in enumerate(_open_folders(ws, folder)):
        out = f / "outreach"
        done = {r.get("slug") for r in outcomes(out)}
        # Every folder scored now, as render would: a record another render hasn't reached yet carries
        # no estimate, or a stale one (critique, 2026-11-10).
        ranked = ordered if k == 0 else _ranked([row for _, _, row in _rows(ws, f)])
        # A folder with picks sends to them alone (owner, 2026-11-10): no one else there waits on a
        # credit, and the picks queue in the case's order, as their weeks do.
        pk = {x["slug"] for x in (_pick(out) or {}).get("picks") or []}
        if any(r["slug"] in pk for r in ranked):
            ranked = [r for r in ranked if r["slug"] in pk]
        rows = [r for r in ranked if inmail(r) and r["slug"] not in done]
        queue += [(i, -(r.get("estimate") or 0), f.name, r["slug"], k) for i, r in enumerate(rows)]
    queue.sort()
    left = max(credits - spent, 0)
    over = {slug for _, _, _, slug, k in queue[left:] if k == 0}
    months = {slug: (spent + n) // credits for n, (_, _, _, slug, k) in enumerate(queue) if k == 0} if credits else {}
    return over, len(queue), len({k for *_, k in queue}), spent, months


US_STATES = dict(x.split(" ", 1) for x in (
    "AL Alabama|AK Alaska|AZ Arizona|AR Arkansas|CA California|CO Colorado|CT Connecticut|DE Delaware|DC District of "
    "Columbia|FL Florida|GA Georgia|HI Hawaii|ID Idaho|IL Illinois|IN Indiana|IA Iowa|KS Kansas|KY Kentucky|LA Louisiana|"
    "ME Maine|MD Maryland|MA Massachusetts|MI Michigan|MN Minnesota|MS Mississippi|MO Missouri|MT Montana|NE Nebraska|"
    "NV Nevada|NH New Hampshire|NJ New Jersey|NM New Mexico|NY New York|NC North Carolina|ND North Dakota|OH Ohio|"
    "OK Oklahoma|OR Oregon|PA Pennsylvania|RI Rhode Island|SC South Carolina|SD South Dakota|TN Tennessee|TX Texas|"
    "UT Utah|VT Vermont|VA Virginia|WA Washington|WV West Virginia|WI Wisconsin|WY Wyoming").split("|"))


def _near(where, home: str) -> bool:
    """Whether a card's location is near the owner's: their city, or their state by name or code
    ("Shelbyville, Illinois" for "Springfield, IL")."""
    city, _, st = str(home or "").partition(",")
    st = st.strip()
    keys = {city.strip(), st, US_STATES.get(st.upper(), "")} - {""}
    loc = str(where or "")
    return any(re.search(r"\b" + re.escape(k) + r"\b", loc, 0 if len(k) == 2 else re.I) for k in keys)


def _paths_section(out: Path, rows: list, home: str = "") -> list:
    """`## Paths to ask about`: the possible ties discovery.md names, and the mutuals on the cards read
    here. Where no target is first-degree and none shares their history, the mutuals are the only
    relationships there are, so every named one is listed with the cards it reaches: leaders' cards
    first, then cards near the owner, then by how many cards it is on (five mutuals on one nearby leader's
    card once never reached the owner). A sibling or a peer is not a leader, VP in the title or not."""
    tally, cards = {}, {}
    for g in list((out / "people").glob("*.json")) + list((out / "candidates").glob("*.json")):
        try:
            rec = json.loads(g.read_text())
        except ValueError:
            continue
        name = DEGREE_TAIL.sub("", str(rec.get("name") or "")).strip() or g.stem
        lead = rec.get("relevance") not in ("sibling", "peer") and (
            rec.get("relevance") in LEADERS or rec.get("seniority") in ("c_suite", "vp", "director")
            or bool(LEADWORD.search(str(rec.get("title") or ""))))
        cards.setdefault(name, {"title": rec.get("title"), "leader": lead, "near": _near(rec.get("location"), home)})
        for m in rec.get("mutual_names") or []:
            if not MASKED.match(str(m)):
                tally.setdefault(m, set()).add(name)
    chosen = {DEGREE_TAIL.sub("", str(r["name"] or "")).strip() for r in rows}
    cold = not any(str(r.get("degree") or "").startswith("1st") or r.get("shared") for r in rows)
    if cold:
        ask = sorted(tally.items(), key=lambda x: (not any(cards[n]["leader"] for n in x[1]),
                                                   not any(cards[n]["near"] for n in x[1]), -len(x[1]), x[0]))
    else:
        ask = sorted(((m, v) for m, v in tally.items() if len(v) > 1 or v & chosen), key=lambda x: -len(x[1]))[:8]
    ties = _ties(out)
    if not (ask or ties):
        return []
    lines = ["", "## Paths to ask about", "",
             ("No target is first-degree and none shares their history, so these mutuals are the only relationships here: "
              "every one LinkedIn names, with the cards it reaches, leaders first, then cards near them. " if cold else
              "Mutual connections on the cards read here. ")
             + "The owner says which they know; one they know becomes a `via`.", ""]
    lines += [re.sub(r"(?i)^- possible tie:\s*", "- ", t) for t in ties]
    for m, v in ask:
        if cold:
            on = sorted(v, key=lambda n: (not cards[n]["leader"], not cards[n]["near"], n))
            desc = [f"{n} ({cards[n]['title']})" if cards[n].get("title") else n for n in on]
            lines.append(f"- {m}: on the card of {desc[0]}." if len(desc) == 1
                         else f"- {m}: on {len(desc)} cards, " + "; ".join(desc) + ".")
        elif len(v) == 1:
            lines.append(f"- {m}: on {next(iter(v))}'s card.")
        else:
            lines.append(f"- {m}: on {len(v)} cards" + (f", including {', '.join(sorted(v & chosen))}'s" if v & chosen else "") + ".")
    return lines


def _as_candidate(c: dict, size, related: dict, chain: bool, card: str | None, finance: bool) -> dict:
    """A candidates/ record as render scores it: the company's size, the partnership's years, the card's
    degree, the leaders rule, the title's seniority and a finance VP read as director. `candidates` and
    `## Candidates not chosen` both score through it, so Relate chooses on the numbers render shows
    (candidates scored a 35-person company's CEO without the leaders rule)."""
    q = _with_dates({**c, "company_size": size} if size else dict(c), related)
    if card and not q.get("degree_card"):
        q["degree_card"] = card  # the card's degree stands where the record's disagrees
    _leaders_rule(q, chain)
    if not q.get("seniority") and _seniority(q.get("title")):
        q["seniority"] = _seniority(q.get("title"))
    _as_director(q, finance)
    return q


def _unchosen(out: Path, roles: dict, size, finance: bool, related: dict, settled: int = 0) -> list:
    """`## Candidates not chosen`: each candidates/ record no people/ record took, scored as it stands
    now, so the numbers the choice was made on don't go stale in discovery.md."""
    rows = []
    chain, cards = _chain(out), _card_degrees(out)
    for g in sorted((out / "candidates").glob("*.json")):
        if (out / "people" / g.name).exists():
            continue
        try:
            c = json.loads(g.read_text())
        except ValueError:
            continue
        s = score(_as_candidate(c, size, related, chain, cards.get(c.get("slug") or g.stem), finance), roles, settled)
        rows.append((s["estimate"], DEGREE_TAIL.sub("", str(c.get("name") or g.stem)).strip(), _clean_title(c.get("title")),
                     s["base_why"]))
    if not rows:
        return []
    rows.sort(key=lambda x: (-x[0], x[1]))
    return ["", "## Candidates not chosen", "", "Scored now from candidates/; discovery.md says why each was passed over.", ""] + \
        [f"- {n}" + (f", {t}" if t else "") + f": {e}% ({w})." for e, n, t, w in rows[:12]] + \
        ([f"- And {len(rows) - 12} more in candidates/."] if len(rows) > 12 else [])


# ---- drafts -----------------------------------------------------------------------------------

def _draft(text: str) -> tuple[dict, dict]:
    """A draft's front matter and its sections (## Email, ## InMail, ## Connection note)."""
    head, body = {}, text
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if m:
        head, body = yaml.safe_load(m[1]) or {}, m[2]
    secs = {}
    for part in re.split(r"(?m)^## ", body)[1:]:
        name, _, rest = part.partition("\n")
        secs[name.strip().lower()] = rest.strip()
    return head, secs


def _fact_nodes(node, out=None) -> dict:
    out = {} if out is None else out
    if isinstance(node, dict):
        if isinstance(node.get("id"), str) and "titles" not in node:
            out[node["id"]] = node
        for v in node.values():
            _fact_nodes(v, out)
    elif isinstance(node, list):
        for v in node:
            _fact_nodes(v, out)
    return out


# The sign-off line and the non-blank lines under it (name, URL), never the rest of the text: the
# DOTALL tail it once had hid every section after the first from the letter and company gates
# (critique, 2026-11-10).
SIGNOFF = re.compile(r"(?im)^(kindest regards|best regards|regards|thanks|thank you|best),?[ \t]*$(\n[^\n]*\S[^\n]*){0,3}")
UNRESOLVED = re.compile(r"\b(retired|fell through|dropped the deal|no timeline|was never (closed|shipped|signed))\b", re.I)
JOBBOARD = re.compile(r"(greenhouse\.io|lever\.co|ashbyhq\.com|myworkdayjobs|smartrecruiters|workable\.com|/jobs?/|/careers?/|gh_jid)", re.I)


def _words(text: str, drop: set | None = None) -> list:
    """The words of a text, the sign-off left out: every draft closes the same way by rule. `drop`
    takes out words every draft at a company must use (the role's title, the company's name)."""
    return [x for x in re.findall(r"[a-z0-9$%']+", SIGNOFF.sub("", text).lower().replace("’", "'")) if x not in (drop or ())]


def _shingles(text: str, n: int = 8, drop: set | None = None) -> set:
    """Runs of n words of _words."""
    w = _words(text, drop)
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def _opening(body: str, first: str | None = None, n: int = 5) -> str:
    """A section's first n words after the greeting: a "Hi Pat," or "Hi Pat" line, and a leading
    vocative of one or two capitalized words ("Pat,", "Patrick Doe:", "Pat -"), the nickname as well
    as the front matter's first name (critique, 2026-11-10)."""
    t = re.sub(r"^Subject:[^\n]*\n", "", SIGNOFF.sub("", body).strip()).strip()
    t = re.sub(r"^(?:hi|hello|hey|dear)\b[^\n]{0,40}?(?:[,!:.-]|\n|$)\s*", "", t, flags=re.I)
    t = re.sub(r"^[A-Z][\w'’.-]{0,29}(?: [A-Z][\w'’.-]{0,29})?(?:[,:]|\s+-)\s*", "", t)
    if first:
        t = re.sub(r"^" + re.escape(first) + r",\s*", "", t, flags=re.I)
    # Every draft opens on the owner's dated clause by rule (2026-11-10), so compare what follows it.
    t = OPENING.sub("", t, count=1)
    return " ".join(_words(t)[:n])


# The owner's opening (2026-11-10): "Use 'i recently applied for {position} (on {date}), and I ... etc".
MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December")
OPENING_DEFAULT = "I recently applied for {position} (on {date}), and I"
CLOSING_DEFAULT = "Kindest regards,"


def _drafts_style(ws: Path) -> tuple:
    """The owner's opening template and closing line, from state/outreach.yaml `drafts:` ({position}
    and {date} in the opening); the crew's defaults are this owner's rulings of 2026-11-10."""
    try:
        d = (yaml.safe_load((ws / CACHE).read_text()) or {}).get("drafts") or {}
    except (OSError, yaml.YAMLError, AttributeError):
        d = {}
    return str(d.get("opening") or OPENING_DEFAULT), str(d.get("closing") or CLOSING_DEFAULT)


def _opening_re(template: str = OPENING_DEFAULT):
    t = re.escape(template.strip())
    t = t.replace(re.escape("{position}"), r"(?P<role>.+?)").replace(
        re.escape("{date}"), r"(?P<month>[A-Z][a-z]+)\.? (?P<day>\d{1,2})")
    t = t.replace(re.escape("),"), r"\),?")
    return re.compile("^" + t + r"\b\s*")


OPENING = _opening_re()


def _after_opening(body: str, pattern=None) -> str:
    """The section with its greeting and the owner's dated clause taken off, the Subject line kept.
    The clause is the same in every draft by rule, so the company pass compares what follows it;
    counting it made two drafts that name the role alike share a sentence, and Write reworded the
    role in each draft to get past the gate (rewrite, 2026-11-10)."""
    m = re.match(r"\s*Subject:[^\n]*\n", body)
    head = m.group(0) if m else ""
    t = body[len(head):].strip()
    t = re.sub(r"^(?:hi|hello|hey|dear)\b[^\n]{0,40}?(?:[,!:.-]|\n|$)\s*", "", t, flags=re.I)
    t = re.sub(r"^[A-Z][\w'’.-]{0,29}(?: [A-Z][\w'’.-]{0,29})?(?:[,:]|\s+-)\s*", "", t)
    o = (pattern or OPENING).match(t.replace("’", "'"))
    rest = head + t[o.end():] if o else body
    # A note written to be forwarded opens on the clause too, mid-section (an
    # introduction note shared it with its target's own draft).
    return re.sub((pattern or OPENING).pattern.lstrip("^"), "", rest.replace("’", "'"))


def _applied_on(ws: Path, folder: Path) -> str | None:
    """The day they applied, as the opening writes it ("November 9"): the log's `applied`, else the
    folder's date."""
    day = None
    try:
        for a in json.loads((ws / "applications" / "log.json").read_text()):
            if Path(str(a.get("folder") or "")).name == folder.name:
                day = a.get("applied") or a.get("date")
                break
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(day or folder.name))
    return f"{MONTH_NAMES[int(m[2]) - 1]} {int(m[3])}" if m else None


def _opening_ok(body: str, applied: str | None, pattern=None) -> str | None:
    """None when a section opens, after its greeting, on the owner's dated clause; else what is wrong."""
    t = re.sub(r"^Subject:[^\n]*\n", "", body.strip()).strip()
    t = re.sub(r"^(?:hi|hello|hey|dear)\b[^\n]{0,40}?(?:[,!:.-]|\n|$)\s*", "", t, flags=re.I)
    t = re.sub(r"^[A-Z][\w'’.-]{0,29}(?: [A-Z][\w'’.-]{0,29})?(?:[,:]|\s+-)\s*", "", t)
    m = (pattern or OPENING).match(t.replace("’", "'"))
    if not m:
        return "opens \"" + " ".join(t.split()[:6]) + "...\""
    if not m.groupdict().get("day"):
        return None
    said = f"{m['month']} {int(m['day'])}"
    full = next((x for x in MONTH_NAMES if x.startswith(m["month"][:3])), m["month"])
    if applied and "day" in m.groupdict() and m["day"] and f"{full} {int(m['day'])}" != applied:
        return f"dated {said}, applied {applied}"
    return None


# The ask's frame: how long, and what they take instead (three of four asks once read "fifteen
# minutes, or a written line").
ASK = re.compile(r"\b(?P<time>(?:five|ten|fifteen|twenty|thirty|\d+)[ -]minutes?|(?:a |one )?(?:short|quick|brief) "
                 r"(?:call|chat|conversation))\b|\b(?P<written>(?:a|one|any) (?:short |quick |brief )?(?:written )?"
                 r"(?:line|reply|note|answer)s?|in writing|written (?:line|reply|note|answer)s?)\b", re.I)
NUMWORD = {"5": "five", "10": "ten", "15": "fifteen", "20": "twenty", "30": "thirty"}


def _ask_frame(text: str) -> str | None:
    """A draft's ask reduced to its frame, "fifteen minutes or written", from the sentences that ask
    (a question, or "would you", "could you", "if you")."""
    parts = set()
    for sent in re.split(r"(?<=[.!?])\s+|\n+", text):
        if not re.search(r"\?|\b(?:would|could|can|will) you\b|\bif you\b", sent, re.I):
            continue
        for m in ASK.finditer(sent):
            if m["time"]:
                w = re.split(r"[ -]", m["time"].lower())
                parts.add(f"{NUMWORD.get(w[0], w[0])} minutes" if "minute" in m["time"].lower() else "a short call")
            else:
                parts.add("written")
    return " or ".join(sorted(parts)) if parts else None


def _fact_ids(bank: dict) -> tuple[set, set]:
    """The bank's fact ids, and its role ids apart: a draft cites facts under `facts:` and may name the
    roles behind a title or a date under `roles:`; a role id is not a fact (critique, 2026-11-09)."""
    roles = {r.get("id") for r in bank.get("roles") or [] if isinstance(r.get("id"), str)}
    return _ids(bank) - roles, roles


def _ids(node) -> set:
    if isinstance(node, dict):
        return ({node["id"]} if isinstance(node.get("id"), str) else set()) | {i for v in node.values() for i in _ids(v)}
    if isinstance(node, list):
        return {i for v in node for i in _ids(v)}
    return set()


# What each `person.<key>: false` in the bank rules out, as a claim about them (an opener once implied
# GPU operations, which only Verify caught). The bank's `limit_terms:` adds its own keys' words.
LIMITS = {
    "gpu_infrastructure": re.compile(r"\b(GPU (clusters?|operations|fleets?|ops)|(ran|run|running|operat\w+|manag\w+) (the |our |a )?GPUs?)\b", re.I),
    "virtualization_hci": re.compile(r"\b(hypervisors?|HCI|VMware|Nutanix|vSphere)\b"),
    "security_operations": re.compile(r"\b(SOC(?! ?2)|EDR|incident response|threat hunting)\b"),
}


BUSY = re.compile(r"\bposts? (daily|often|weekly|regularly|frequently)\b|\b(active|prolific) (poster|on LinkedIn)\b", re.I)


def _sources(node, key: str = "") -> list:
    """Every value a record gives as a source (`source`, `sources`, `*_source`), at any depth: a
    broker named there ("source": "theorg") is cited, URL or not."""
    if isinstance(node, dict):
        return [x for k, v in node.items() for x in _sources(v, str(k))]
    if isinstance(node, list):
        return [x for v in node for x in _sources(v, key)]
    return [str(node)] if isinstance(node, str) and (key in ("source", "sources") or key.endswith("_source")) else []


def _addresses(raw: str) -> list:
    """Every page address in a record's text, with or without a scheme, except one in a clause that
    says the page was not opened ("did not open theorg.com/org/x"): naming a site left unread is not a
    citation (critique, 2026-11-10)."""
    found = []
    for rx in (URL, BARE):
        for m in rx.finditer(raw):
            lo = max(raw.rfind(c, 0, m.start()) for c in ('"', "\n", ". ", "; ", ", ")) + 1
            his = [i for i in (raw.find(c, m.end()) for c in ('"', "\n", ". ", "; ", ", ")) if i >= 0]
            if not NOT_OPENED.search(raw[lo:min(his) if his else len(raw)]):
                found.append(m.group(0))
    return found


def _role_words(out: Path) -> set:
    """The posting title's words and the company's name: every draft at a company names them, so they
    tie nothing together (critique, 2026-11-10)."""
    post = out.parent / "posting.md"
    head1 = re.search(r"(?m)^#\s+(.+)", post.read_text()) if post.exists() else None
    stop = {"the", "a", "an", "of", "and", "for", "in", "at", "to", "on", "with", "i", "you", "your", "my"}
    return {x for x in re.findall(r"[a-z0-9']+", ((head1[1] if head1 else "") + " " + out.parent.name.split(" - ")[0][11:]).lower())
            if x not in stop}


def _tied_words(text, out: Path) -> set:
    """An opener's own words, the ones that tie a sentence to its topic: four letters or more, not a
    common word, not the role's or the company's."""
    return {w for w in _words(str(text or "")) if len(w) >= 4 and w not in COMMON} - _role_words(out)


# A Verify note that a claim reached the researcher only through a search summary or a snippet.
SUMMARY_NOTE = re.compile(r"\b(?:search (?:result )?(?:summary|summaries|snippets?)|AI (?:summary|overview)|snippets?|"
                          r"only (?:through|from|via) (?:a |the )?(?:search )?(?:summary|result))\b", re.I)
# A field a book might be said to treat, which the bank's thesis has to say it does.
DOMAIN = re.compile(r"\b(financ\w*|bank\w*|payments?|crypto\w*|on-?chain|blockchains?|defi|tradfi|trading|traders?|"
                    r"healthcare|hospitals?|retail\w*|government\w*|public sector|telecom\w*|insur\w*|capital markets?|"
                    r"fintech|lending|securities)\b", re.I)


def _book_claims(text: str, bank: dict, pos: list) -> list:
    """Sentences that name one of their books (by title, or "my book") and a field its thesis, note and
    title don't name, nor the positioning lines the draft cites."""
    books = [b for b in bank.get("publications") or [] if isinstance(b, dict) and b.get("kind") in ("book", "report")]
    cited = " ".join(str((bank.get("positioning") or {}).get(k) or "") for k in pos)
    found = []
    for sent in re.split(r"(?<=[.!?])\s+|\n+", text):
        low = sent.lower()
        named = [b for b in books if re.sub(r"^the\s+", "", str(b.get("title") or "").split(":")[0].strip().lower()) in low
                 and str(b.get("title") or "").strip()]
        if not named and re.search(r"\bmy (?:book|books|report)\b", low):
            named = books
        if not named:
            continue
        held = (" ".join(str(b.get(k) or "") for b in named for k in ("title", "thesis", "note")) + " " + cited).lower()
        fields = sorted({m.group(0) for m in DOMAIN.finditer(sent)
                         if re.sub(r"(?:'s|’s|s)$", "", m.group(0).lower())[:5] not in held})
        if fields:
            found.append(f"\"{sent.strip()[:120]}\" ({', '.join(fields)})")
    return found


def _title_fragments(title) -> list:
    """The fragments of a title or headline that name military status, an identity group or an
    affinity: TITLE_PRIVATE and AFFINITY, never the prose list, whose money and health words are
    jobs in a title (critique, 2026-11-10: "Head of Mortgage Engineering" cleaned to nothing)."""
    t = str(title or "")
    return sorted({m.group(0) for rx in (TITLE_PRIVATE, AFFINITY) for m in rx.finditer(t)})


def _clean_title(title) -> str:
    """A card's headline without the pieces that name a private category or an affinity: the parts
    between its separators (| • · ; , and a spaced dash), each dropped whole when it holds one, and a
    parenthetical that holds one dropped alone. "Acme | Army Veteran" -> "Acme"; "CTO (she/her)"
    -> "CTO"."""
    t = re.sub(r"\s*\(([^()]*)\)", lambda m: "" if _title_fragments(m[1]) else m[0], str(title or ""))
    tokens = re.split(r"(\s*(?:\||•|·|;|,|\s[-–—]\s)\s*)", t)
    pieces, seps = tokens[0::2], tokens[1::2]
    out = ""
    for i, piece in enumerate(pieces):
        if not piece.strip() or _title_fragments(piece):
            continue
        out += (seps[i - 1] if out and i else "") + piece
    return out.strip()


def _linkedin_date(out: Path) -> str | None:
    f = out / "linkedin.json"
    try:
        return json.loads(f.read_text()).get("date") if f.exists() else None
    except ValueError:
        return None


def check(ws: Path, folder: Path, slugs: list | None = None) -> list:
    out = folder / "outreach"
    facts_text = (ws / workspace.FACTS).read_text()
    bank = yaml.safe_load(facts_text) or {}
    ids, role_ids = _fact_ids(bank)
    nodes = _fact_nodes(bank)
    letter = folder / "cover-letter.md"
    sent = _shingles(letter.read_text()) if letter.exists() else set()
    results = []
    recs = _people(out)
    if slugs:
        files = [out / "drafts" / f"{s}.md" for s in slugs]
    else:
        # Every draft in drafts/, and with picks, each pick's and its introduction contact's whether
        # written or not. Nobody else needs one: only the picks are written to (owner, 2026-11-10). A
        # pick whose record is gone or dropped asks for nothing; one-per-application fails it instead.
        want = _written(out, _picks(out, recs)[0], recs)
        files = sorted({*(out / "drafts").glob("*.md"), *(out / "drafts" / f"{k}.md" for k in want)})
        if not files and not any((out / "people").glob("*.json")):
            return [{"slug": "-", "ok": False, "gates": [{"gate": "exists", "ok": False,
                                                          "detail": f"no drafts and no people in {out}"}]}]
    for f in files:
        slug = f.stem
        gates = []

        def gate(name, ok, detail=""):
            gates.append({"gate": name, "ok": bool(ok), "detail": detail})

        if not f.exists():
            gate("exists", False, str(f))
            results.append({"slug": slug, "ok": False, "gates": gates})
            continue
        head, secs = _draft(f.read_text())
        # The record by its own slug, as render names the draft, else by the file's stem.
        person = out / "people" / f"{slug}.json"
        p = recs.get(slug) or (json.loads(person.read_text()) if person.exists() else {})
        gate("person", bool(p), "" if p else f"no people/{slug}.json")
        email = secs.get("email", "")
        if email:
            subj = re.match(r"Subject:\s*(.+)", email)
            body = email[subj.end():].strip() if subj else email
            n = len(re.findall(r"\b[\w'’-]+\b", body))
            gate("email-length", EMAIL_WORDS[0] <= n <= EMAIL_WORDS[1], f"{n} words (want {EMAIL_WORDS[0]}-{EMAIL_WORDS[1]})")
            gate("subject", bool(subj) and len(subj[1]) <= SUBJECT_CHARS, f"{len(subj[1]) if subj else 0} chars" if subj else "no Subject: line")
        if secs.get("inmail"):
            gate("inmail-length", len(secs["inmail"]) <= INMAIL_CHARS, f"{len(secs['inmail'])} chars (max {INMAIL_CHARS})")
        if secs.get("message"):
            gate("message-length", len(secs["message"]) <= MESSAGE_CHARS, f"{len(secs['message'])} chars (max {MESSAGE_CHARS})")
        if secs.get("connection note"):
            gate("note-length", len(secs["connection note"]) <= NOTE_CHARS,
                 f"{len(secs['connection note'])} chars (max {NOTE_CHARS})")
        # Personal outreach closes as their letters do (owner, 2026-11-10); the connection note is exempt.
        me = str((bank.get("person") or {}).get("name") or "").split()[0:1]
        opening_t, closing_t = _drafts_style(ws)
        unsigned = [k for k in ("email", "inmail", "message") if secs.get(k) and not re.search(
            r"(?im)^" + re.escape(closing_t.strip()) + r"[ \t]*\n\s*" + (re.escape(me[0]) if me else r"\S"), secs[k])]
        gate("closing", not unsigned, f"no \"{closing_t.strip()}\" and their name closing: " + ", ".join(unsigned))
        # Every section opens "I recently applied for <position> (on <date>), and I ..." (owner, 2026-11-10).
        applied = _applied_on(ws, folder)
        pat = _opening_re(opening_t)
        badopen = [f"{k}: {why}" for k in ("email", "inmail", "message", "connection note")
                   if secs.get(k) and (why := _opening_ok(secs[k], applied, pat))]
        gate("opening", not badopen, "not \"" + opening_t.replace("{date}", applied or "<date>")
             .replace("{position}", "<position>") + " ...\": " + "; ".join(badopen))
        gate("channels", any(secs.get(k) for k in ("email", "inmail", "connection note", "message")),
             "no ## Email, ## InMail, ## Connection note or ## Message section")
        text = "\n\n".join(SIGNOFF.sub("", v) for v in secs.values())
        cited = head.get("facts") or []
        gate("facts", cited and all(c in ids for c in cited),
             ("unknown: " + ", ".join(c + (" (a role id: list it under roles:)" if c in role_ids else "")
                                       for c in cited if c not in ids)) if cited else "front matter cites no fact ids")
        gate("facts-count", len(cited) <= 2, f"{len(cited)} facts cited: one shared fact and at most one more "
             "(critique, 2026-11-10: three facts in 600 characters read as a resume)")
        open_ok = set(head.get("accepts_open") or [])
        loose_end = [c for c in cited if c not in open_ok and UNRESOLVED.search(str((nodes.get(c) or {}).get("text", "")))]
        gate("unresolved", not loose_end, "a fact whose own text ends unresolved (the reader asks what came of it): "
             + ", ".join(loose_end) + "; list it under accepts_open: only if the role needs it")
        named = head.get("roles") or []
        if named:
            gate("roles", all(r in role_ids for r in named), "unknown role: " + ", ".join(r for r in named if r not in role_ids))
        # A figure must be in a fact the draft cites, not anywhere in the bank (critique, 2026-11-10).
        norm = re.sub(r"\s+", " ", yaml.safe_dump([nodes.get(c) for c in cited], allow_unicode=True))
        figs = sorted({m.group(0).strip() for m in FIGURE.finditer(text)} - {"1", "2"})
        loose = [x for x in figs if x not in norm and x.replace("M", "MM", 1) not in norm]
        gate("figures", not loose, "not in the facts cited: " + ", ".join(loose))
        pos = head.get("positioning") or []
        theirs = bool((p.get("opener") or {}).get("specific")) or any(i.get("source") for i in p.get("interests") or [])
        if pos:
            gate("position-met", theirs, "a positioning line with no sourced position of the reader's to meet "
                 "(no interest, no specific opener): its characters go to the fact")
            gate("positioning", all(k in (bank.get("positioning") or {}) for k in pos),
                 "unknown positioning: " + ", ".join(k for k in pos if k not in (bank.get("positioning") or {})))
        again = sorted(_shingles(text) & sent)
        gate("letter", not again, "repeats the cover letter: \"" + (again[0] if again else "") + "...\"")
        gate("dashes", not DASHES.search(f.read_text()), "em or en dash")
        to = str(head.get("to") or (p.get("email") or {}).get("address") or "")
        gate("address", not any(d in to.lower() for d in PERSONAL_DOMAINS), f"personal domain: {to}")
        status = head.get("email_status") or (p.get("email") or {}).get("status")
        if to:
            gate("address-source", status in ("published", "inferred") and ((p.get("email") or {}).get("source") or head.get("email_source")),
                 f"{to} is {status or 'unlabelled'} with no source")
        if p.get("channel") and head.get("channel") and head["channel"] != p["channel"]:
            gate("channel", False, f"draft says {head['channel']}, the record {p['channel']}")
        if p.get("via"):
            first = re.split(r"\s+", str(p["via"]))[0]
            named = [k for k, v in secs.items() if k != "after the introduction" and first.lower() in v.lower()]
            gate("via", not named, f"the fallback names {p['via']}, who may not have made the introduction: " + ", ".join(named))
        # Only the pages a record cites: a note saying a lookup site was left unread is not a citation,
        # but a page's address is, with or without its scheme or a path, and so is a broker named as a source.
        md = person.with_suffix(".md")
        notes_md = md.read_text() if md.exists() else ""
        raw = (person.read_text() if person.exists() else "") + "\n" + notes_md
        cites = " ".join(_addresses(raw) + _sources(p))
        brokers = sorted({m.group(0).lower() for m in BROKERS.finditer(cites)})
        gate("brokers", not brokers, "a people-search or contact-lookup page in the record: " + ", ".join(brokers))
        # The record's own notes and title too: a "Headline says military veteran" once sat in a
        # people/*.md the gate never read.
        # The title and headline are a job, read with the title's part of the list wherever they stand.
        own = [x for x in (str(p.get("title") or ""), str(p.get("headline") or "")) if x.strip()]
        def unjob(t, own=own):
            for x in own:
                t = t.replace(x, " ")
            return t
        held = [unjob(text), unjob(notes_md)] + [str(i.get("what", "")) for i in p.get("interests") or []]
        priv = sorted({m.group(0) for t in held for m in PRIVATE.finditer(t)} |
                      {m.group(0) for t in own for m in TITLE_PRIVATE.finditer(t)})
        gate("private", not priv, "private category: " + ", ".join(priv))
        # A title copied off a card keeps the job and leaves out faith, family, an affinity group and
        # military status ("Acme | Army Veteran").
        frags = sorted(set(_title_fragments(p.get("title")) + _title_fragments(p.get("headline"))))
        gate("title", not frags, "the title copied off a card carries " + ", ".join(f"\"{x}\"" for x in frags)
             + f": leave it out (\"{_clean_title(p.get('title') or p.get('headline'))}\")")
        # A 2nd-degree profile shows at least one mutual connection; none means the degree was misread
        # (a sidebar's "2nd" on a 3rd+ card). The search card's own "2nd" and the
        # owner's word confirm it: no one can read the degree more truly than either (a card at 2nd
        # from before the profile script kept mutuals).
        if _degree(p.get("degree")) == "2nd" and "owner" not in str(p.get("degree_source") or "").lower():
            card = _card_degrees(out).get(p.get("slug") or slug)
            gate("degree-unconfirmed", card == "2nd" or int(p.get("mutual_count") or 0) > 0 or bool(p.get("mutual_names")),
                 f"degree 2nd with no mutual connection and {'a card at ' + card if card else 'no search card'} in "
                 "linkedin.json: Relate reads the degree from the card or the profile's header, and Verify sets it")
        # The bank's in-house compounds go unchanged only to a reader who builds software. A warning,
        # not a failure: a founder whose own essays use the term reads it
        # ("no must-fix binds" to a former chief of staff; "fails on the base" to an RL essayist).
        terms = sorted({m.group(0).lower() for m in JARGON.finditer(text)})
        title = str(p.get("title") or "")
        eng = ENGINEERING.search(title) and not RECRUITING.search(title)
        gate("jargon", True, f"in-house terms to a reader whose title is not an engineering one ({title or 'no title'}): "
             + ", ".join(terms) + ". Say what happens in the reader's words, unless their own work uses it"
             if terms and not eng else "")
        if terms and not eng:
            gates[-1]["warn"] = True
        limits = [k for k, rx in {**LIMITS, **workspace.limit_terms(bank)}.items() if (bank.get("person") or {}).get(k) is False
                  and rx.search(text + " " + str((p.get("opener") or {}).get("text", "")) + " " + str((p.get("opener") or {}).get("bridge", "")))]
        gate("limits", not limits, "claims the bank rules out (person." + ", person.".join(limits) + ")")
        busy = BUSY.search(notes_md) if notes_md and not p.get("activity_source") else None
        gate("activity", not busy, f"\"{busy.group(0) if busy else ''}\" in people/{slug}.md with no activity_source")
        unsourced = [i.get("what") for i in p.get("interests") or [] if not i.get("source")]
        op = p.get("opener") or {}
        if op.get("text") and not op.get("source"):
            unsourced.append("opener")
        gate("sources", not unsourced, "no source: " + ", ".join(map(str, unsourced)))
        # A specific opener on a record merged since `opener.read` began says how far its source was
        # read; without it nobody can tell a sentence read on the page from a title (a record once said
        # nothing, and the research said "only the title and date").
        written = str(_linkedin_date(out) or "")
        if op.get("text") and op.get("specific") and not op.get("read") and written >= READ_SINCE:
            gate("opener-recorded", False, f"a specific opener with no opener.read on a record merged {written}: "
                 "page, summary or title (step 4)")
        # Once Verify has read a page opener, verify.quotes.opener holds its sentence; a note that the
        # claim came from a search summary means no sentence backs it.
        ver = p.get("verify") if isinstance(p.get("verify"), dict) else {}
        if op.get("text") and op.get("specific") and op.get("read") == "page" and ver.get("verdict") in ("pass", "fix"):
            qs = ver.get("quotes")
            gate("opener-quote", isinstance(qs, dict) and bool(qs.get("opener")),
                 "a page opener Verify passed with no sentence in verify.quotes.opener: quote it, or set specific: false")
        tied = _tied_words(op.get("text"), out)
        summary = [c for c in re.split(r"(?<=[.;])\s+|\n+", str(ver.get("notes") or "")) if SUMMARY_NOTE.search(c)
                   and (set(_words(c)) & tied)] if op.get("specific") and tied else []
        if summary:
            gate("opener-summary", False, "verify.notes say a claim in the specific opener came from a search summary: \""
                 + summary[0].strip()[:140] + "\". Rewrite it from the page or set specific: false")
        # An opener read from a snippet or a title names the topic; it is never why they write and is
        # never quoted back, and a talk or episode nobody heard waits for the owner to hear it
        # ("your podcast conversation ... is why I'm writing"). The draft
        # decides: one whose front matter says `opener: false` doesn't use it. A sentence counts only
        # when it is about the opener, by one of its words or a talk or an episode: "our Acme
        # overlap is why I'm writing" gives the history as the reason, which is the rule.
        read = op.get("read") if op.get("text") else None
        uses = head.get("opener") is not False and ("opener" in head or bool(tied & set(_words(text))))
        if read in ("summary", "title") and uses:
            leans = []
            # `line`, not `sent`: that name holds the cover letter's shingles for the letter gate, and
            # reusing it here crashed the next draft's check.
            for line in re.split(r"(?<=[.!?])\s+|\n+", text):
                hits = [m.group(0) for rx in (WHY_WRITING, QUOTE_BACK) for m in rx.finditer(line)]
                if hits and (HEARD.search(line) or set(_words(line)) & tied):
                    leans += hits
            gate("opener-read", not leans, f"the opener was read from a {read} only, yet the draft says: "
                 + "; ".join(f"\"{x}\"" for x in sorted(set(leans))) + ". Name the topic; never call it the reason or quote them")
            heard = [str(x) for x in (op.get("text"), op.get("kind"), op.get("source")) if x] + \
                [str(i.get(k) or "") for i in p.get("interests") or [] if op.get("source") and i.get("source") == op.get("source")
                 for k in ("what", "kind")]
            if HEARD.search(" ".join(heard)):
                gate("owner-reads", bool(head.get("owner_reads")), f"a talk or episode read from a {read} only: "
                     "`owner_reads: <its url>` in the front matter, so the owner listens before it goes")
        # An About line or a headline has no date of its own: any date on one is the day it was read
        # (an undated About line once carried `date: 2026-11`).
        stamped = [str(i.get("what") or "")[:50] for i in p.get("interests") or []
                   if i.get("date") and _undated(i.get("kind"), i.get("what"))]
        gate("interest-dates", not stamped, "an interest with no date of its own carries a date: "
             + "; ".join(stamped) + ". Leave its date out")
        # What the draft says a book argues is the bank's thesis for it or a positioning line the draft
        # cites ("argues that an industry's oldest problems yield to first principles").
        claims = _book_claims(text, bank, pos)
        if claims:
            gate("book", False, "the draft says a book treats what its thesis doesn't: " + "; ".join(claims)
                 + ". Hold it to the bank's thesis, or cite the positioning line that says it")
        stock = sorted({m.group(0) for m in STOCK.finditer(text)})
        gate("stock", not stock, "stock phrase: " + ", ".join(stock))
        results.append({"slug": slug, "ok": all(g["ok"] for g in gates), "gates": gates})
    if not slugs:
        results.append(_company_gate(out, _opening_re(_drafts_style(ws)[0])))
    return results


def _one_per_application(out: Path) -> dict:
    """One person written to per application (owner, 2026-11-10: "Sending 3 people a form letter
    feels like a footgun"), or each one they name: with picks, no draft but each pick's and its
    introduction contact's; without one, drafts for one target at most, a contact's introduction
    note counted with the person it introduces. A pick.json that names a person with no row (the
    record gone, or dropped by Verify) fails it: render shows them unpicked, so nothing there may pass
    as theirs (review, 2026-11-10)."""
    stems = [f.stem for f in sorted((out / "drafts").glob("*.md"))]
    recs = _people(out)
    live, gone = _picks(out, recs)
    if gone:
        who = _and([x.get("name") or x["slug"] for x in gone])
        return {"gate": "one-per-application", "ok": False,
                "detail": f"pick.json names {who}, whose record is gone or was dropped by Verify: "
                          + ("nobody is picked" if not live else f"{'they are' if len(gone) > 1 else 'that is'} no pick")
                          + ", and the owner picks again (`outreach pick`)"}
    if live:
        keep = set(_written(out, live, recs))
        extra = [s for s in stems if s not in keep]
        who = ", ".join(x.get("name") or x["slug"] for x in live)
        return {"gate": "one-per-application", "ok": not extra,
                "detail": f"drafts beside the pick{'s' if len(live) > 1 else ''} ({who}) and the "
                          f"introduction{'s' if len(live) > 1 else ''} to them: " + ", ".join(f"drafts/{s}.md" for s in extra)
                          + f"; `outreach pick` again with {' '.join(x['slug'] for x in live)} archives them"
                          if extra else ""}
    names = {_name_key(p.get("name")): s for s, p in recs.items() if p.get("name")}
    groups = {}
    for s in stems:
        to = (recs.get(s) or {}).get("intro_for")
        target = (names.get(_name_key(to)) or f"({to})") if to else s
        groups.setdefault(target, []).append(s)
    def label(t, ss):
        name = (recs.get(t) or {}).get("name") or t.strip("()")
        return f"{DEGREE_TAIL.sub('', str(name)).strip()} ({', '.join(f'{x}.md' for x in ss)})"
    return {"gate": "one-per-application", "ok": len(groups) <= 1,
            "detail": f"drafts for {len(groups)} people: " + "; ".join(label(t, ss) for t, ss in sorted(groups.items()))
                      + ". The owner picks one first (`outreach pick`), and the others' drafts are archived"
            if len(groups) > 1 else ""}


def _company_gate(out: Path, opening=None) -> dict:
    """The drafts at one company read together: no sentence of eight or more words or subject in two
    of them, no two of them opening a section on the same five words or sharing the ask's frame, no
    fact cited in more than two.
    People in one org compare notes (critique, 2026-11-10). With one person written to per
    application, or each one they name (owner, 2026-11-10), that is the picks and the introductions
    to them, and two picks at one company must not share a sentence either; a lone draft has nothing
    to compare, so those gates skip, and the row keeps one-per-application and the gates on map.md,
    discovery.md and candidates/."""
    drafts = {f.stem: _draft(f.read_text()) for f in sorted((out / "drafts").glob("*.md"))}
    gates = [_one_per_application(out)]
    if len(drafts) < 2:
        gates += _record_gates(out)
        return {"slug": "(company)", "ok": all(g["ok"] for g in gates), "gates": gates}
    seen, subj, cites, opens, words = {}, {}, {}, {}, {}
    # Naming the role is not a collision: every draft says what they applied for (critique, 2026-11-10).
    drop = _role_words(out)
    for slug, (head, secs) in drafts.items():
        text = "\n\n".join(_after_opening(SIGNOFF.sub("", v), opening) for v in secs.values())
        words[slug] = _words(text, drop)
        for sh in _shingles(text, drop=drop):
            seen.setdefault(sh, set()).add(slug)
        m = re.match(r"Subject:\s*(.+)", secs.get("email", ""))
        if m:
            subj.setdefault(m[1].strip().lower(), set()).add(slug)
        for c in head.get("facts") or []:
            cites.setdefault(c, set()).add(slug)
        # The opening keeps the role's words: eight sections opening "I've applied for the <title>
        # role" read as a mail merge.
        first = (str(head.get("name") or "").split() or [None])[0]
        for name, body in secs.items():
            if name == "after the introduction" or not body.strip():
                continue
            o = _opening(body, first)
            if o:
                opens.setdefault(o, []).append(f"{slug} ({name})")
    shared = {k: v for k, v in seen.items() if len(v) > 1}
    # Every collision, each the whole run the drafts share rather than its overlapping eight-word
    # pieces (the gate once printed three, and Write found the other four by hand).
    runs = []
    by_set = {}
    for k, v in shared.items():
        by_set.setdefault(frozenset(v), set()).add(k)
    for who, keys in sorted(by_set.items(), key=lambda x: sorted(x[0])):
        w = words[min(who)]
        hit = [" ".join(w[i:i + 8]) in keys for i in range(len(w) - 7)]
        i = 0
        while i < len(hit):
            if hit[i]:
                j = i
                while j + 1 < len(hit) and hit[j + 1]:
                    j += 1
                run = w[i:j + 8]
                runs.append(f"{' and '.join(sorted(who))}: \"{' '.join(run[:16])}{' ...' if len(run) > 16 else ''}\"")
                i = j + 1
            else:
                i += 1
    gates.append({"gate": "same-sentence", "ok": not shared,
                  "detail": f"{len(runs)} shared: " + "; ".join(runs) if runs else ""})
    # Readers, not sections: one person gets one of their own sections, so two of them may open alike,
    # but two people reading the same opening is a mail merge (critique, 2026-11-10).
    same = {k: v for k, v in opens.items() if len({x.split(" (")[0] for x in v}) >= 2}
    gates.append({"gate": "same-opening", "ok": not same,
                  "detail": "; ".join(f"{len(v)} sections open \"{k}\": {', '.join(v)}" for k, v in same.items())})
    frames = {}
    for slug, (head, secs) in drafts.items():
        fr = _ask_frame("\n\n".join(SIGNOFF.sub("", v) for k, v in secs.items() if k != "after the introduction"))
        if fr:
            frames.setdefault(fr, []).append(slug)
    # A plain "fifteen minutes" is the recipe's ask and may repeat; three drafts offering the same two
    # ways out ("fifteen minutes, or a written line") read as a mail merge.
    alike = {k: v for k, v in frames.items() if " or " in k and len(v) >= 3}
    gates.append({"gate": "same-ask", "ok": not alike,
                  "detail": "; ".join(f"{len(v)} drafts ask \"{k}\": {', '.join(v)}" for k, v in alike.items())})
    dup = {k: v for k, v in subj.items() if len(v) > 1}
    gates.append({"gate": "same-subject", "ok": not dup, "detail": "; ".join(f"{k} ({', '.join(sorted(v))})" for k, v in dup.items())})
    many = {k: v for k, v in cites.items() if len(v) > 2}
    gates.append({"gate": "same-fact", "ok": not many, "detail": "; ".join(f"{k} in {len(v)} drafts" for k, v in many.items())})
    gates += _record_gates(out)
    return {"slug": "(company)", "ok": all(g["ok"] for g in gates), "gates": gates}


def _record_gates(out: Path) -> list:
    """The company row's gates on what Relate and Map wrote, which run with any number of drafts:
    no sales-intelligence source in map.md or discovery.md, and no private fragment in a title
    copied off a card into candidates/."""
    intel = sorted({m.group(0) for f in ("map.md", "discovery.md") if (out / f).exists()
                    for m in SALESINTEL.finditer((out / f).read_text())})
    gates = [{"gate": "map-sources", "ok": not intel,
              "detail": "a sales-intelligence or lookup source named in map.md or discovery.md: " + ", ".join(intel)}]
    # The candidates' titles were copied off cards too ("Acme | Army Veteran").
    marked = []
    for g in sorted((out / "candidates").glob("*.json")):
        try:
            frags = _title_fragments(json.loads(g.read_text()).get("title"))
        except (ValueError, AttributeError):
            continue
        if frags:
            marked.append(f"candidates/{g.name} ({', '.join(frags)})")
    gates.append({"gate": "candidate-titles", "ok": not marked,
                  "detail": "a title copied off a card names a private category or an affinity: " + "; ".join(marked)})
    return gates


# ---- outcomes ---------------------------------------------------------------------------------

SENDS = ("sent", "replied", "no-reply")  # an outcome that says the message went out


def _variant(text: str) -> str | None:
    """A draft's `variant:` as the words written, read from the raw front matter: YAML reads `no` as
    false and `on` as true, and an arm named either was lost or recorded "True" (critique, 2026-11-10)."""
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    v = re.search(r"(?m)^variant:[ \t]*(.*?)[ \t]*(?:#.*)?$", m[1]) if m else None
    word = v[1].strip().strip("\"'").strip() if v else ""
    return word if word and word.lower() not in ("null", "~") else None


def outcome(folder: Path, slug: str, what: str, day: str | None, channel: str | None) -> dict:
    if what not in ("sent", "replied", "no-reply", "bounced"):
        raise SystemExit("outcome is one of sent, replied, no-reply, bounced")
    f = folder / "outreach" / "outcomes.json"
    rows = json.loads(f.read_text()) if f.exists() else []
    t = folder / "outreach" / "targets.json"
    est = next((r for r in json.loads(t.read_text())["people"] if r["slug"] == slug), {}) if t.exists() else {}
    # The A/B arm is the one the message went out in: once a send is recorded, every later outcome
    # copies its arm, none included; a variant tagged on the draft afterwards never takes the credit
    # (critique, 2026-11-10). Before a send, the draft's front matter, else what render saw.
    first = next((r for r in rows if isinstance(r, dict) and r.get("slug") == slug and r.get("what") in SENDS), None)
    if first is not None:
        variant = first.get("variant")
    else:
        d = folder / "outreach" / "drafts" / f"{slug}.md"
        variant = (_variant(d.read_text()) if d.exists() else None) or est.get("variant")
    row = {"slug": slug, "what": what, "date": day or date.today().isoformat(), "channel": channel or est.get("channel"),
           "estimate": est.get("estimate"), **({"variant": str(variant)} if variant else {})}
    rows.append(row)
    f.write_text(json.dumps(rows, indent=1) + "\n")
    return row


def _last_outcomes(ws: Path) -> dict:
    """Each message's outcomes folded into one row per (folder, slug): its latest `what`, whether it
    was sent, and the variant it went out in: the one on the row that first said it was sent, none
    included, never one a later row carries."""
    last = {}
    for f in sorted((ws / "applications").glob("*/outreach/outcomes.json")):
        try:
            rows = json.loads(f.read_text())
        except ValueError:
            continue
        for r in rows if isinstance(rows, list) else []:
            if not isinstance(r, dict) or not r.get("slug"):
                continue
            k = (f.parent.parent.name, r["slug"])
            prev = last.get(k, {})
            sends = r.get("what") in SENDS
            last[k] = {**prev, **r, "sent": prev.get("sent") or sends,
                       "variant": prev.get("variant") if prev.get("sent") or not sends else r.get("variant")}
    return last


def _counted(r: dict) -> bool:
    """A message that went out and stayed out: sent, and its last outcome not a bounce."""
    return bool(r.get("sent")) and r.get("what") != "bounced"


def calibrate(ws: Path) -> list:
    last = _last_outcomes(ws)
    bands = {}
    for r in last.values():
        if not _counted(r) or r.get("estimate") is None:
            continue
        b = "high" if r["estimate"] >= 25 else "medium" if r["estimate"] >= 12 else "low"
        x = bands.setdefault(b, {"band": b, "sent": 0, "replied": 0, "estimated": 0.0})
        x["sent"] += 1
        x["replied"] += r["what"] == "replied"
        x["estimated"] += r["estimate"]
    return [{**x, "observed": round(100 * x["replied"] / x["sent"]), "estimated": round(x["estimated"] / x["sent"])}
            for x in bands.values()]


def variants(ws: Path) -> list:
    """Sends and replies per A/B arm (a draft's `variant:`) across every folder. An arm under 20 sends
    reads "too few to compare" and shows no rate: a reply or two moves a small arm's rate by more than
    any difference between drafts."""
    arms = {}
    for r in _last_outcomes(ws).values():
        if not _counted(r):  # a bounce never reached its reader (critique, 2026-11-10)
            continue
        name = r.get("variant") or "(none)"
        x = arms.setdefault(name, {"variant": name, "sent": 0, "replied": 0})
        x["sent"] += 1
        x["replied"] += r.get("what") == "replied"
    out = []
    for x in sorted(arms.values(), key=lambda a: (a["variant"] == "(none)", a["variant"])):
        if x["sent"] < SAMPLE:
            out.append({**x, "note": f"too few to compare ({x['sent']} of {SAMPLE} sends)"})
        else:
            out.append({**x, "observed": round(100 * x["replied"] / x["sent"])})
    return out


FOLDER_COMMANDS = ("merge", "candidates", "relate", "budget", "render", "pick", "check", "outcome")


def main(argv) -> None:
    ws, argv = _ws(argv)
    if not argv:
        raise SystemExit(__doc__)
    cmd, rest = argv[0], argv[1:]
    # Every command that works on one application folder names it first; without one, say so rather
    # than raise IndexError (2026-11-10: `outreach budget` alone).
    if cmd in FOLDER_COMMANDS and not [a for a in rest if not a.startswith("--")]:
        raise SystemExit(f"outreach {cmd} <folder> ...: name the application folder")
    if cmd == "list":
        company, rest = _opt(rest, "--company")
        limit, rest = _opt(rest, "--limit")
        rows = open_apps(ws, company, "--all" in rest)
        if "--pending" in rest:
            rows = [r for r in rows if not r["outreach"]]
        if "--unpicked" in rest:
            rows = [r for r in rows if r["outreach"] and r["people"] and not r["pick"]]
        for a in rows[:int(limit)] if limit else rows:
            print(json.dumps(a, ensure_ascii=False))
    elif cmd == "context":
        print(json.dumps(context(ws), indent=1, ensure_ascii=False, default=str))
    elif cmd == "ids":
        if rest:
            set_ids(ws, rest)
        ids = ids_by_kind(ws)
        print(json.dumps(ids, indent=1, ensure_ascii=False))
        for name in ids["missing"]:
            print(f"no LinkedIn id and no unavailable entry: {name}", file=sys.stderr)
    elif cmd == "merge":
        approved, rest = _opt(rest, "--approved")
        if len(rest) < 2:
            raise SystemExit("merge <folder> <dump>... [--approved <date>]")
        print(json.dumps(merge(ws, _folder(ws, rest[0]), rest[1:], approved)))
    elif cmd == "candidates":
        for r in candidates(ws, _folder(ws, rest[0])):
            print(json.dumps(r, ensure_ascii=False))
    elif cmd == "emails":
        domain, rest = _opt(rest, "--domain")
        org, rest = _opt(rest, "--github")
        repos, rest = _opt(rest, "--repos", "10")
        name, rest = _opt(rest, "--name")
        if not domain:
            raise SystemExit("emails --domain <domain> [--github <org>] [--repos N] [--name \"First Last\"]")
        print(json.dumps(emails(ws, domain, org, int(repos), name), indent=1))
    elif cmd == "page":
        if not rest:
            raise SystemExit("page <url> <word>...")
        r = page(ws, rest[0], rest[1:])
        print(json.dumps({k: v for k, v in r.items() if k != "hits"}))
        print("\n".join(r["hits"]))
    elif cmd == "relate":
        kind, rest = _opt(rest, "--kind")
        pages, rest = _opt(rest, "--pages")
        approved, rest = _opt(rest, "--approved")
        rec = set_relate(_folder(ws, rest[0]), rest[1], kind, pages, approved)
        for w in rec.get("warnings") or []:
            print(f"warning: {w}", file=sys.stderr)
        print(json.dumps(rec))
    elif cmd == "budget":
        print(json.dumps(budget(_folder(ws, rest[0]))))
    elif cmd == "score":
        p = json.loads(Path(rest[0]).read_text() if rest else sys.stdin.read())
        print(json.dumps(score(p, _roles(ws), _settled(ws)), indent=1))
    elif cmd == "render":
        print(json.dumps(render(ws, _folder(ws, rest[0])), ensure_ascii=False))
    elif cmd == "pick":
        if len(rest) < 2:
            raise SystemExit("pick <folder> <slug> [<slug> ...]")
        print(json.dumps(pick(ws, _folder(ws, rest[0]), rest[1:]), ensure_ascii=False))
    elif cmd == "check":
        res = check(ws, _folder(ws, rest[0]), rest[1:] or None)
        for r in res:
            bad = [g for g in r["gates"] if not g["ok"]]
            warn = [g for g in r["gates"] if g.get("warn")]
            print(f"{r['slug']}: {'ok' if r['ok'] else 'FAIL'}" + "".join(f"\n  {g['gate']}: {g['detail']}" for g in bad)
                  + "".join(f"\n  warning {g['gate']}: {g['detail']}" for g in warn))
        if not all(r["ok"] for r in res):
            raise SystemExit(1)
    elif cmd == "outcome":
        day, rest = _opt(rest, "--date")
        channel, rest = _opt(rest, "--channel")
        print(json.dumps(outcome(_folder(ws, rest[0]), rest[1], rest[2], day, channel)))
    elif cmd == "calibrate":
        rows = calibrate(ws)
        print("\n".join(json.dumps(r) for r in rows) or "calibrate: no outcomes recorded yet")
    elif cmd == "variants":
        rows = variants(ws)
        print("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) or "variants: no messages recorded as sent yet")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
