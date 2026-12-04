# Outreach

For a company the owner applied to: the people there who share some of the owner's history, what each
cares about in public, a corporate address where one can be sourced, the estimated chance each
replies, and a short message to the person they pick from them. Run by `/employ outreach` (the
next companies with no outreach yet) or `/employ outreach <company>` (that company alone). Nothing
is sent: the owner sends what they choose, themself. Owner, 2026-11-09 (`state/decisions.md`).

One person per application, the owner's ruling of 2026-11-10: "For each application, I want to
choose the single most relevant individual to reach out to. Sending 3 people a form letter feels
like a footgun." The crew makes the case for each person it finds; they pick one in a survey, and
only that person is written to, with the note to a contact who introduces them when one does. They
may name more than one at a company, and then each named person is a pick (owner, 2026-11-10,
two people named at one company), written to one a week, the higher-ranked first. The others found
stay in the folder as research, their drafts archived, and none is sent unless they name them.

**Reads:** `<ws>/state/decisions.md` (2026-11-09, 2026-11-10), `<ws>/state/outreach.yaml`, `<ws>/facts/facts.yaml`,
the company's application folder (`posting.md`, `fit.md`, the cover letter), and before drafting
`<ws>/voice/voice.md` and `<crew>/knowledge/voice.md`.
**Tools:** `Read`, `Grep`, `Glob`, `Edit`, `Write`, `Bash`.
**Tools (outreach):** `WebSearch`, `WebFetch`, `mcp__claude-in-chrome__list_connected_browsers`, `mcp__claude-in-chrome__select_browser`, `mcp__claude-in-chrome__tabs_context_mcp`, `mcp__claude-in-chrome__tabs_create_mcp`, `mcp__claude-in-chrome__navigate`, `mcp__claude-in-chrome__get_page_text`, `mcp__claude-in-chrome__computer`, `mcp__claude-in-chrome__javascript_tool`, `mcp__claude-in-chrome__browser_batch`, `mcp__claude-in-chrome__tabs_close_mcp`.

Everything goes in the company's newest open folder (`outreach list` names it), under `outreach/`:

| File | Written by | Holds |
|---|---|---|
| `map.md` | Map | the org around the role, its leaders, the domain's address format, each with its source |
| `linkedin.json` | Relate (`outreach merge`) | one record per person LinkedIn showed: searches that found them, profile, experience |
| `discovery.md` | Relate | who was found, who was picked and why, the pages spent |
| `people/<slug>.json` | Relate, Research, Verify | the person record `outreach score` reads (below) |
| `people/<slug>.md` | Research | the same person for the owner: shared history, interests, address, opener, sources |
| `pick.json` | `outreach pick` | the person the owner picked to write to, or each one they named, and the date |
| `drafts/<slug>.md` | Write | the message to each pick by email, InMail and connection note, and the note to a contact who introduces one |
| `archive/alternates-<date>/` | `outreach pick` | the drafts set aside when they picked, kept as research, never deleted |
| `targets.md`, `targets.json` | `outreach render` | before a pick, the case for one: leaders first, then the role's siblings, then the paths to them, by the estimated chance of a reply within each; after it, `## Write to` (each pick, in send order) and the others as research |
| `outcomes.json` | `outreach outcome` | what happened to each message they sent |

The raw LinkedIn records go to `<ws>/evidence/<date>/linkedin-<company>.jsonl`.

## Lead

1. **Which companies.** `employmentcrew outreach list --ws <ws> --company <name>` for a named
   company; for a bare `/employ outreach`, `employmentcrew outreach list --ws <ws> --pending --limit 5`
   (the five newest companies with no outreach yet; the rest wait for the next run, which keeps
   LinkedIn's people searches inside the budget below), and `employmentcrew outreach list --ws <ws>
   --unpicked`: the companies already researched that wait on their pick. One line per company: its
   newest folder, its other open applications under `also`, the people its case names and `pick`,
   the slugs they picked in the case's order, or null. A company with `outreach` set, people and no `pick`, named or listed
   by `--unpicked`, goes straight to step 4 and the Pick: Map, Relate and People don't run again,
   since Relate spends from a page budget counted across runs, unless they ask for fresh research.
   Say how many companies remain, and how many wait on a pick.
2. **Context once.** `employmentcrew outreach context --ws <ws>`: their employers with dates, their
   school, the partners and customers `state/outreach.yaml` counts as shared history, the
   LinkedIn ids already read, and the employer slugs LinkedIn has no page for (`unavailable`). An id missing for an employer or `related` entry is read in Relate,
   step 1, and saved; it is never read twice. A `related` entry's `names:` lists the other names
   LinkedIn shows it under (`names: [Globex Global Tech]`), set by the owner; experience lines
   are matched against them too.
3. **Map, Relate, then people.** Three steps, because a Workflow agent can't reach Chrome
   (2026-11-09: `list_connected_browsers` returns nothing inside a workflow) while an `Agent` one
   can:
   - **Map.** `Workflow` with `scriptPath` `<crew>/skills/employ/workflows/outreach.js` and `args`
     `{stage: "map", ws, crew, date, apps: [<the list lines>], roles: true}`: every company at once.
   - **Relate.** For each company in turn, one `employ-outreach` through `Agent` with the "Relate"
     section, the company's folder and its `map.md`. Never two at once. It returns the targets
     (`slug`, `name`, `title`), the pages spent and, if stopped, `blocked_kind`: `linkedin` (a
     check, sign-in or limit) ends Relate for the run and the rest wait for another day; `chrome`
     means the Lead checks `list_connected_browsers` itself, asks the owner to reconnect Chrome if
     it lists nothing, and tries once more. A company whose Relate isn't `ok` waits: Map's leaders
     never become targets on their own.
   - **Ties.** Before People, one `AskUserQuestion` for the company's first-degree targets and
     `via` contacts, and for each `related` partner or customer in state/outreach.yaml a record
     leans on that has no `start`: when their work with it began and ended (render lists them under
     "For the owner"; an undated partnership counts for nobody). Then how the owner knows each ("worked together at Initrode", "met once", "don't know
     them"), and which of a leader's named mutuals would introduce them. The answers go into `tie`
     and `via`, and a contact the owner says they know sets `via_confirmed: true` on the target's record:
     until then render scores the target on the fallback alone and shows the introduction as
     pending. A first-degree contact with no `tie` is written to as a connection, never as a
     friend. While state/outreach.yaml has no `linkedin:` entry, the same survey asks their LinkedIn
     tier and monthly InMail credits, and the answer goes there as `linkedin: {tier:
     <free|premium_career|premium_business|sales_navigator|recruiter>, inmail_credits_month: <n>}`:
     a draft may lead with an InMail they can't send. In a test or unattended run, skip
     it and say so in the report. With the tier known, render spends the credits across every open
     application (a picked folder's picks alone), after the InMails `outreach outcome` recorded as
     sent this month, and `## Write to` names the month whose credits a later InMail waits for.
   - **People.** As each Relate returns, `Workflow` with the same script and `{stage: "people", ws,
     crew, date, apps: [<that company's line>], targets: {<folder>: [<its targets>]}, relate:
     {<folder>: "ok"}, max_people: 3, roles: true}`: Research and Verify per person, in parallel,
     and no draft: nothing is written until the owner picks (step 5). It runs while the next
     company's Relate does.
   - **Revise.** When `outreach check` gains a gate after a company's drafts were written, the
     same script with `{stage: "revise", ..., apps, picks: {<folder>: {picks, intros}}, revise:
     {<folder>: {<slug>: "<the failing gates as check printed them>"}}}` re-drafts each failing
     draft, with no new research, and runs the company pass again wherever the folder holds two
     drafts or more. `picks` takes targets.json's `picks` and `intros` (render writes both), what
     `outreach pick` printed (the object or its line), a slug, a list of slugs or pick.json's
     object; whichever it gets, the script reads the folder's picks and their intros back from
     `outreach render` first, so a targets.json older than the last pick names nobody they dropped.
     It revises the drafts of every pick pick.json names and their introduction notes, whichever
     picks it was given, and nothing at a folder with no pick: there the drafts are alternates
     until they pick, and only `outreach pick` settles `one-per-application`.
   - **Arms.** The A/B arm is the ask (state/outreach.yaml `arms:`, the owner's ruling of
     2026-11-10), drawn once per pick: a coin flip balanced across the run's picks, not within a
     company. Pass `variants: {<folder>: {<each pick's slug>: "<level>"}}` to the write stage;
     Write sets `variant:` in the draft's front matter, which render shows in `## Write to`. The
     introduction note carries no arm. A revise run with `variants` and nothing failing sets
     `variant:` on a lone draft, or runs the company pass where there are two or more.
   Where Workflow isn't available, spawn the same stages with `Agent`: `employ-outreach` for Map,
   Research and Verify, `employ-writer` for Write.
4. **Score.** `employmentcrew outreach render "<folder>" --ws <ws>` and `employmentcrew outreach check
   "<folder>" --ws <ws>` for each company Relate found people at; render writes nothing for a
   folder with no people, so a blocked company stays pending. Before a pick, targets.md is the
   case and check has no draft to read: its `(company)` row gates map.md, discovery.md and
   candidates/. A folder drafted before the ruling of 2026-11-10 holds a draft for each target,
   and fails `one-per-application` until they pick. A failed check goes back to the role that wrote
   the file, with its lines; `one-per-application` goes to the Pick.
5. **Pick.** One `AskUserQuestion` per company, up to four companies a call: "Who should the owner write
   to at <company>?", each option a target from targets.md (a contact whose record has `intro_for`
   is a route, not an option), the one the crew recommends first with "(Recommended)" ending its
   label, and "Nobody yet" last. The tool takes four options a question, so a company with more
   than three targets offers its top three by the case and "Nobody yet", and names the rest in the
   question, where their own answer (the tool always takes one) can choose them. The recommended one
   is the person closest to the hiring decision, and between two as close, the one with the
   stronger shared history. The question stays single-select: one person is the default, and the owner
   names more than one in their own answer when they mean to, each then a pick
   (owner, 2026-11-10). Each option's description
   gives the case in a sentence, in that order: how close to the hiring decision and the source
   that says so ("the posting reports to the VP Field Engineering"), then the history they share,
   then how they reach them and the estimate ("2nd degree, inferred email, 14%"; "through Pat
   Contact's introduction" where a `via` leads there). For each answer, `employmentcrew outreach
   pick "<folder>" <slug> [<slug> ...] --ws <ws>`, every person they named: it writes `pick.json`,
   moves every other draft to `archive/alternates-<date>/`, renders again and prints `picks`, each
   with its `intro`, the contact whose note goes before theirs, when there is one. It refuses a
   slug it can't take, each one named, and a contact named beside the person they introduce, since
   drafts/<contact>.md is that note. Picking again replaces the set: it restores the new picks'
   drafts and archives the ones they left out. "Nobody yet" leaves the company unpicked and nothing there is drafted: `outreach list
   --unpicked` names it at the next run, which asks again without researching it again. In a test
   or unattended run, ask nothing and pick nothing, and say so in the report.
   Then the write stage for the picks: `Workflow` with the same script and `{stage: "write", ws,
   crew, date, apps: [<the picked companies' lines>], picks: {<folder>: <what outreach pick
   printed>}, variants: {<folder>: {<slug>: "<level>"}}, roles: true}`: the printed object as it
   stands, its intros included, or targets.json's `{picks, intros}` for picks made in an earlier
   run. It reads the folder's picks and their intros back from `outreach render` first, whatever
   shape `picks` takes, and a slug pick.json doesn't name writes nothing. It drafts to each pick
   given, and the introduction note where a contact leads to one; given some of a folder's picks,
   it drafts to those alone and leaves the others' drafts as they stand. Wherever the folder's
   picks then hold two drafts or more, those written now or before, it runs the company pass and
   `outreach check "<folder>"`. Then render and check each picked folder again.
6. **Report.** First rerun `outreach check` on every folder with drafts, at every report. It opens
   no page, and a commit date can't tell a gate added the same day from one the drafts already met
   (a closing gate added that day failed a draft its stage had passed, and an
   opening gate added later that day failed all six folders). A `(company)` row that fails
   `one-per-application` goes to the Pick (step 5), never to Revise: a folder written before the
   ruling of 2026-11-10 holds a draft for each target and no pick, and a person pick.json names
   who was dropped since is no pick; only `outreach pick` archives a draft. Send what else fails, at a
   picked folder, to Revise.
   Then journal the run, with the pages Relate spent at each company and their
   totals. The report gives, for each company, each pick in send order with the estimate, channel,
   draft path and arm, the introduction first where a contact leads there, and with two picks or
   more the week each goes, or, where nothing is picked yet, the recommended target and the case
   for them. The others found are named as research,
   not to send. Add the line from `targets.md` that says the estimates are priors. Show nothing as
   sent. Journal it; state.md lists the companies done, the ones waiting on a pick, and the count
   remaining.
7. **Outcomes.** When the owner says they sent one or heard back, `employmentcrew outreach outcome
   "<folder>" <slug> sent|replied|no-reply|bounced --ws <ws>`; it records the arm the message went
   out in: the draft's `variant:` at the send, copied to every later outcome, so an arm tagged
   after the send never takes its reply. After about 20 sent, `outreach calibrate` compares the bands with what
   happened; propose new priors from it. `employmentcrew outreach variants --ws <ws>` reports sends
   and replies per arm across every folder, a bounced message left out, and prints "too few to
   compare" for an arm under 20 sends; no arm is kept or dropped on fewer.

## Map

One `employ-outreach` per company, web only, no LinkedIn. Read the folder's `posting.md` and
`fit.md`, two or three of the company's other open postings in the same department and segment
from its own board first (`evidence/*/greenhouse-<company>.jsonl` and the like list them; an
aggregator only when the board has none), for their reporting lines and the titles the company
uses now, then its own pages (leadership, about, newsroom, engineering blog, event speaker pages),
and its press. Write `outreach/map.md`, afresh on every run: a map.md already in the folder is
the last run's, and is read for its sources, not returned in place of the work.

- **Open what you cite.** Every source is a page you opened with `WebFetch`, with the date the page
  itself gives; a date goes into map.md only with the sentence it rests on. A search result's summary is a lead, not a source. An org-chart aggregator (theorg
  and its like) is a lead only, never a source of a title or a place.
- **Find the speaker lists first.** A company's own event and conference pages name more of its
  field and go-to-market leaders than anything else it publishes; a leadership or `/people/` page
  usually lists only the board and the C-suite. Search `site:<domain> speakers`, `<company>
  <its user conference> speakers <this year>` and `site:<domain> webinar <search word>`, and run
  `outreach page` on each speakers page found (for example `example.com/connect/speakers/`).
  A company podcast, insights or events index is a speaker list too: run `outreach page` on it
  with the search words plus "with", which catches guests in episode titles ("Bringing Payments
  Onchain with Pat Doe"), and list its names only after the tool has run on it (once
  a `WebFetch` of the podcast index kept the host and lost two guest episodes).
  The words include each product the posting names (Workers, R2, Vectorize) and the words of
  every title the posting names ("Area Vice President", "Sales"). map.md names every
  page `outreach page` ran on, then lists every hit whose company is this one, before any ranking:
  a name dropped between the tool and the ranking is a name Relate never searches.
- **The executives the posting implies.** The org the posting names ("CTO Office") and each
  executive title it implies (CTO, Chief AI Officer, the segment's head) become search words, and
  a search runs beyond the company's own pages: `"<company>" ("Chief AI Officer" OR CTO OR
  "Office of the CTO")` across third-party conference speaker pages and press bylines, newest
  first. A leadership page that lists no CTO is a lead to check for a departure, not an answer
  (the Chief AI Officer was missed, and the CTO had left in October).
- **Aggregators.** A name or title found only on theorg or its like is written "title
  unconfirmed" and handed to Relate as a `name:` search, never as a leader.
- **The org around the role.** Who the role reports to (the posting often says), that leader's
  leader up to the revenue or sales chief, the function's other leaders, and the recruiter if the
  posting or its page names one. On a speaker, leadership or press page, list every employee of
  the company whose title carries a search word, "Field CTO", a product the posting names or the
  posting's segment, not a sample: run `employmentcrew outreach page <url> <words>... --ws <ws>`
  on each such page with the search words, "Field CTO", the segment's words (for a Digital Native
  role: Digital Native, AI, Developer, Startups) and "Revenue", and work from every line it
  prints. A `WebFetch` summary of a long list drops names. Name, title and source for each;
  "likely" where the line is inferred; "spelling unconfirmed" for a name taken from a transcript.
  Rank them by how near each sits to the posting's segment, not by function name alone: a
  public-sector or partner leader is further from a Digital Native role than a developer-platform
  one. Each named person's line starts `name: <Name>`, and the recruiter's (or a board's hiring
  contact's) starts `recruiter: <Name>`, title and source after it: `outreach budget` reads those
  lines and lists for Relate each one no search has reached. Write the line only for a person's
  name; with no one named, say so in prose ("the posting names no recruiter").
- **Size.** The company's own headcount (a public company's latest 10-K or annual report, or a
  number on its own about page) with its source, on a line of its own, `size: 5,156`; render
  scores every record at the company by it. Else LinkedIn's band; never a sales-intelligence
  site's figure, nor a workforce-data estimate (Revelio): for a private company with no figure of
  its own, the LinkedIn band Relate records. Beside it, `sector: <words>` (crypto, banking,
  software); at a finance firm (a bank, an asset manager, crypto, insurance, payments) render reads
  a VP as director-level, since VP is a corporate title there.
- **The search word.** One or two title words that find the function on LinkedIn, the company's
  current titles first ("Customer Engineering" before "Solutions Engineering" where both appear),
  and the department's or legacy word the senior titles still carry, from one or two leadership
  postings in the same department (a VP or director posting names the chain's titles).
- **The hiring chain.** Search first for a posting at the role's own level, open or removed (a
  mirror on an aggregator is a lead you then open): `"<company>" "<the role's level>" "<the
  department word from posting.md's Departments, verbatim>" "reporting to"` (for Acme,
  `"Acme" "Senior Director" "Solution Engineering" "reporting to"` finds "Reporting to the
  Vice President of Pre-Sales Solution Engineering"). Only a title one or more levels above the
  role, quoted from a posting Map opened on the company's own board or a mirror of it, with that
  page's URL, is `chain:` in map.md; Relate searches it first. A reporting line from a search
  summary or an aggregator is `lead:`, searched only after the function's leaders, and nobody
  found by a `lead:` is called the hiring chain (the CTO was searched first on
  an AI-templated page's line). Lines from
  IC or manager postings ("a Customer Engineering Senior Leader") go under `context:`, with every
  sentence of a cited posting that says what a leader directs or decides, not only the reporting
  line ("directs which engagements the team takes on" was left out). A cited
  posting's title is copied from its page heading. With no such posting, write `chain: none
  found`; render reads "none", "no", "not published", "unknown" and "n/a" the same way, and
  any other words as a published chain.
- **Address format.** `employmentcrew outreach emails --ws <ws> --domain <domain> --github <org>`
  where the company has a public GitHub org: the commit authors on the corporate domain, tallied by
  pattern. Find the org on the company's own pages (a footer link, the engineering blog) before
  trying slugs. When the tool says `org unconfirmed` (nothing in the org matches the domain), write
  `org unconfirmed` in map.md and don't use its tally, whose `status` then reads `weak` (one
  org of the company's name was another company's). "inferred" needs five or more examples and one pattern at 75% or more; otherwise
  "weak", and the draft's InMail is the channel to lead with. Add what the company itself
  publishes (press and security contacts, speaker pages, papers). Engineers' addresses may not be
  how sales leaders are addressed; say so, and copy the tool's `errors` into the section (a
  tally from partial data says it is partial). Never a person's page on a data broker, a paid
  lookup, a verification service or an SMTP probe. An address the company's contact page reveals
  on a click is published: read it once (one click, or the page's source where a script builds
  it) and write it under Address format as `published: <addr> (<url>), <name>` (once
  map.md said "neither read", and the writer had to overrule its channel advice).

Return the leaders and the search words; the workflow hands Relate the path of `map.md`.

## Relate

One `employ-outreach`, one company at a time, in a Chrome tab of its own. This is the one place the
crew reads LinkedIn people pages (owner, 2026-11-09), and its limits are the ruling's:

- **The browser.** `tabs_context_mcp` with `createIfEmpty` true gives the tab group. "Not
  connected": call `list_connected_browsers`, `select_browser` a browser that isn't `inUse`, and
  retry once; still not connected, return `blocked`, `blocked_kind: chrome`, with the words.
- **Budget per company:** 6 search pages and 14 profile pages (a main page and its experience page
  are two), across every run there, not per run: `outreach/relate.json` keeps each run and the
  total, and a re-run spends only what is left. More needs the owner's word, recorded in
  `state/decisions.md` and passed as `outreach relate ... --approved <its date>`; the tool refuses
  a total over the budget without it. Relate starts with `employmentcrew outreach budget "<folder>"
  --ws <ws>`: nothing left, return `blocked`, `blocked_kind: budget`, without opening a page. It
  also lists Map's leads no search has reached yet (step 2, `name:`).
- **Searches before profiles.** Run every search before any profile read, and keep 8 of the 14
  profile pages for leaders and the hiring chain. A peer's experience page is read only when the
  card lacks the dates an overlap needs. Company and school pages for the ids (step 1) have a budget of their own, 16 for all
  companies, spent once; the target company's own page, opened on every run, is one of its 6
  search pages. A page that shows a security check, a sign-in, a "commercial use limit"
  or any restriction notice ends Relate for the run: close the tab and return `blocked`,
  `blocked_kind: linkedin`, with the page's words. Never solve a check.
- **Pace:** one `browser_batch` per page, in order: `navigate`, `computer` `wait` 4 s, then
  `javascript_tool` with the script (separate parallel calls run the script before the page loads,
  and fail with "unparseable URL"); another 3 to 6 s between pages, varied. One tab, closed at the
  end. To keep each call short, paste a script once into `sessionStorage` (`sessionStorage.__ps =
  <the script as a string>`) and run it on later pages with `(0, eval)(sessionStorage.getItem('__ps'))`;
  the storage holds across LinkedIn's pages in that tab. The scripts' settings read `window` first:
  `window.LABEL = 'leaders'` before the people script, `window.SLICE = 1` before dump.js. Every
  `employmentcrew outreach` command takes the folder by its name under `applications/`, or a path
  to it.
- **Never** click Connect, Message, Follow, Endorse or anything on a card; never open a profile not
  picked in step 4; never scroll a search past its first page.

1. **Ids.** The company's LinkedIn id, and their employers' and `related` ids, from `employmentcrew
   outreach ids --ws <ws>`; its `missing` names each employer with no id and no `unavailable:`
   entry. Each one missing: open `https://www.linkedin.com/company/<slug>/` (or
   `/school/<slug>/`), run `flows/browser/linkedin-company.js`, save it with `employmentcrew
   outreach ids --ws <ws> company:<Name>=<id>`. Order: the company itself, the employer and the `related`
   entry the bank ties to their longest tenure, then the
   other employers and the `related` partners, the school last; customers aren't searched, so
   their ids aren't read. A company's slug is not always its name (`acme-technologies`, or a
   renamed `acmefast` where `acmedb` redirects to `/company/unavailable/`); a school's is under
   `/school/<slug>/`. The ids that resolved are in `state/outreach.yaml`. A company page
   may redirect to its `/posts/` or `/home/` tab; the script still reads the id. A slug that lands
   on `/company/unavailable/` is a defunct or renamed page: try the company's current name once,
   then record each slug tried with `employmentcrew outreach ids --ws <ws> unavailable:<slug>`,
   which adds `{slug, date}` under `unavailable:` in `<ws>/state/outreach.yaml` (a hand-written
   `<slug>, <date>` line or `<slug>: <date>` mapping reads the same). A slug listed there is not tried again, and discovery.md names its employer
   as unavailable since that date (five of their eight employers had no id
   and no note, so nobody could tell whether they were tried). Open the target company's own page on every run, its id cached
   or not, and count it as a search page: its connections link is LinkedIn's first-degree search.
   The script returns and stores the page's `connections` line ("Lindsay & 2 other connections
   work here", "Ana and Bo work here"), its `connection_names`, `connection_count` and
   `connection_ids` as a `kind: company` record that merge keeps: copy them into discovery.md with
   the slug and id of the page that showed them. `connection_ids` that differ from the id the
   searches use mean a namesake's page; say which (two pages were opened and
   the note named neither).
2. **Searches.** Each is one page of `https://www.linkedin.com/search/results/people/?` with the
   parameters below, each list JSON-encoded (`currentCompany=%5B%22407222%22%5D`); after each, run
   `flows/browser/linkedin-people.js` with `LABEL` set to the search's name, a name no other
   search at the company has used (`leaders-chain`, `leaders-dn`; never two `leaders`), and
   discovery.md lists each label with the `filters` the script returned. When it returns `retry:
   true` (no cards and no "No results found"), the page hadn't rendered: wait 4 seconds and run the
   script again, with no new `navigate`, before counting the search; 0 cards with `empty: false`
   after that is "not rendered" in discovery.md, never "0 results" (`outreach merge` lists them as
   `not_rendered`). After the first,
   confirm the cards' headlines name this company; if they don't, the id is wrong: stop and say so.
   - `first-degree`: `currentCompany=[co]&network=["F"]`. When the company page counted
     connections and this search is empty after its retry, open the page's connections link once,
     with `LABEL` `first-degree-page`, as a search page. Still empty, or no search page left: write
     `- possible tie: <Name> (company page, "connections work here"; first-degree search empty)`
     under discovery.md's `## Paths`, one line per name the line shows (its count where it names
     none). `relate ok` refuses while the page's count stands against an empty first-degree search
     with no such line.
   - `shared-employer`: `currentCompany=[co]&pastCompany=[the ids \`outreach ids\` lists as
     past_company: their employers and the related partners, never a company they applied to]&keywords=director OR VP`
     (no keywords at a company of 200 or fewer, where a title filter returns nothing), so the one page sorts toward leaders; a peer with real
     overlap still turns up under `first-degree`. Customers stay out: at a large customer's size, alumni share the owner's history in
     name only and would crowd the page.
   - `shared-school`: `currentCompany=[co]&schoolFilter=[their school's id]`, run last and only if
     a search remains after the hiring chain, the leaders and Map's `name:` searches. When
     `first-degree` and `shared-employer` both come back empty, the search they leave goes to a
     Map leader none of the searches showed (half the budget found nothing).
   - `leaders`: `currentCompany=[co]&geoUrn=[<the posting's country>]&keywords=<the search word>
     <a level word>` with no network filter. At a company of 200 or fewer with no published chain,
     the CEO, the CTO and the founders are the chain (step 5), and the search finds the function's
     head beside them: `CEO OR CTO OR founder OR "head of"`. The level word starts one level above the role (VP
     for a Senior Director role, director for a manager role), since that is the hiring manager.
     The United States is `geoUrn=%5B%22103644278%22%5D`. When Map found the hiring chain's title
     (a sibling posting's "reporting to the Vice President of Pre-Sales Solution Engineering"),
     that title is the first `leaders` search, before any `name:` or peer search. Where the
     function word returns only regional or overseas leaders, the next search uses the
     department's or the legacy title word Map recorded ("Solutions Engineering VP", "Pre-Sales"). `titleFreeText` is ignored on a standard account (2026-11-09: two words returned the
     same list); `keywords` matches the headline. A hiring manager may be third-degree, so the
     network filter stays off.
   - `name:<who>`: `currentCompany=[co]&keywords=<name>` for a lead `outreach budget` lists as
     unreached: Map's named recruiter first, then its named function leaders, at most two. They
     run before any third or fourth `leaders-*` variant, and `relate ok` warns when a third ran
     while a lead stood unreached (four keyword searches ran, and the
     recruiter and the nearest named leader were never searched). At a company of 200 or fewer
     with no `chain:`, a Map leader whom the company's own pages name (a byline, a podcast, a
     company post) and whom the `currentCompany` search misses gets one more search without the
     company filter, `keywords=<name> <company>`, labelled `name:<who> (open)`. A card with no
     current employer is not a departure: read the person's main page before ruling, ahead of any
     peer's (the co-founder the company page names as CTO was dropped this
     way, and a profile page went to the Operations Manager).
3. **Read the cards.** `flows/browser/dump.js` with `KEY '__outreach'`, `CLEAR` true (the key is
   removed after the last slice, so no extra page is opened to clear the tab; no LinkedIn page but
   the searches, profiles, experience and company pages budgeted here is ever opened), `SIZE` 25 and `PAD` 0,
   then `get_page_text`: its result comes back inline and is cut at 50,000 characters, so read
   slice by slice (`SLICE` 0, 1, ... until `last: true`), check each holds `CARDSEND`, and write
   each slice's text to a file in the scratchpad with Write. Then `employmentcrew outreach merge
   "<folder>" <files>... --ws <ws>`; merge adds to what an earlier merge wrote, so cards now and
   profiles after step 4 is fine. Write and merge each dump before the next search and before
   the tab ever closes: once `CLEAR` has run, the scratchpad file is the cards' only copy, and a
   run that ends at the budget still merges what it read (six searches ran,
   the tab closed, and the cards were never written; they were rebuilt from the transcript).
   Merge prints the pages left (`left`), and refuses a dump that
   would take linkedin.json past the budget: stop reading there, and say so in discovery.md. Each person's searches are the evidence: a person under
   `shared-employer` and `leaders` both is the best find there is.
4. **Pick and read.** Up to 7 people: Map's likely hiring manager and the function's leaders
   first, then anyone the shared searches turned up at director level or above, then the
   first-degree connection in or nearest the function (an intro path). For each, the main profile
   and `/details/experience/`, `linkedin-profile.js` on each. Take the headline and location from
   the person's search card where the profile's differ (the header carries pronouns and badges).
   Dump and merge again. The card's degree stands too: merge lists each person whose card and
   profile disagree under `degree_conflicts`, and the scorer takes the card's unless
   `degree_source` names the owner or a profile read dated 2026-11-11 or later (the day after the
   profile script began reading the header alone), and never keeps a `2nd` with no mutual
   connection against the card. A record at `2nd` with no mutual connection fails check's
   `degree-unconfirmed`, since a real 2nd shows at least one, unless its search card says 2nd or
   the owner gave the degree.
5. **Choose the targets.** At most `max_people` (default 3): the candidates for the owner's
   pick (the Lead's step 5; the owner's ruling of 2026-11-10, one person per application unless they
   names more), the
   people most likely both to answer and to matter to this application. Choose on the numbers render will show: `employmentcrew
   outreach candidates "<folder>" --ws <ws>` writes a provisional, scored record in `candidates/`
   for every card a leaders or name search returned and every first-degree card, scored as render
   will score it, and its title leaves out a card's military, identity-group and affinity fragments
   ("Acme | Army Veteran" is "Acme"); a job's own words stay ("Head of Mortgage
   Engineering"). A title written by hand does the same, or check's `title` gate
   (a record) and `candidate-titles` gate (candidates/) fail it. Add what you know
   to each (`relevance`, `seniority`, `segment`, `shared` from saved experience dates), run it
   again, and list every candidate in discovery.md with why it was chosen or passed over, without
   its estimate: render scores the ones not chosen under targets.md's `## Candidates not chosen`,
   so the numbers never go stale. `relevance:
   hiring_manager` carries `relevance_source`, the line that makes it so (a `chain:` in map.md, or
   "Zen Ahmed holds her former title; the role's first title was Enterprise SA Platforms"); without
   one render scores the function's leader and says "likely hiring manager (unsourced)". At a
   company of 200 people or fewer with no `chain:` line in map.md, the CEO, the CTO and the
   founders are the chain: set each `relevance: hiring_manager` with `relevance_source: "company
   of <size>, no published chain (Relate, leaders rule)"`, which render counts as sourced
   (a 35-person company's CEO and co-founder were scored as executives).
   The rule is for the person in the seat, whose title starts with it: "Chief of Staff to the
   CEO", "Field CTO" and "2x Founder" are not. `outreach render` applies the same rule to such a
   record left as executive, function leader or untagged, and says `leaders rule` in its Role
   column. The engineering lead there (a Head or VP of Engineering) is the function's leader,
   `function_leader`, and `hiring_manager` only with a line that says so. A
   `segment` carries `segment_source` the same way, or render leaves it out. Every card whose headline
   carries VP, Head, Director, Chief, GM or Leadership gets `relevance` and `seniority`: `relate
   ok` refuses while one has neither (a US VP of Presales went unweighed). The searches filter on the
   company, so every card in them is there unless the card names another employer. Before ruling
   a leader out of the segment, match the card's title words against the sibling postings Map
   lists (a "Growth" VP against a posting's "DN/AI Growth Segment"); a match sets `segment: same`
   with that posting as the source. Match each card's title against the posting's own title family
   too ("Member of Technical Staff", "Forward Deployed"): a match sets `relevance: sibling`, with
   the posting's line as `relevance_source`. A sibling holds the role's own job, so it is never a
   `function_leader`, whatever VP its title carries, and never one of the two leaders below
   (a "VP, Architect & Member of Tech Staff" went in first as a function
   leader). A `function_leader` whose title carries no Head, Director, Chief or GM carries
   `relevance_source` too, or `relate ok` refuses it. A sibling is admitted as a peer is. A
   2nd-degree card in a chosen leader's org (its title shares the leader's function words) with
   three or more mutuals is a path to that leader: list it under `## Paths`, and the Ties survey
   asks about its mutuals. The chosen move to `people/`; the rest stay in `candidates/` for
   a later run. Among leaders: the hiring chain first, then the role's function, then its
   segment; within each, the posting's country before others, then the higher estimate. The owner asked for the executives (2026-11-09): at least
   two targets are leaders, director or above in the role's function, segment or hiring chain,
   whenever the searches and Map found that many; a peer fills a place only as a path to them. A
   peer is a target only as a first-degree connection (an intro path: `relevance: peer`,
   `channel: message`) or with an overlap that is real: dates that overlap the owner's at the same
   employer, or, at a `related` partner, dates that overlap their years on that partnership (Initrode
   against their years on its account at their own company). The partner overlap earns the place; `contact` (a source showing
   they worked on the owner's side of it) only raises the score. Where the `related` entry carries the
   partnership's own `start` and `end`, copy them into the shared entry as `owner_start` and
   `owner_end`; the scorer measures against those, not their whole tenure. Where it carries none, say
   in discovery.md that the overlap is against the whole tenure, for the owner to date. A peer who left the partner before their
   years on that partnership shares nothing they could name. Once two leaders are in, a first-degree connection
   who overlapped the owner at an employer or a `related` partner takes the next place, ahead of a
   first-degree connection with nothing shared and ahead of a further cold leader: that is the
   "common experience" the owner asked for. A `via` contact with no record of their own gets
   `people/<contact>.json` from the card alone (`degree: 1st`, `intro_for: <target>`, no page
   read), so the introduction has a record and an estimate, and a draft once the owner picks the
   target. After that, a first-degree connection who is the path
   to a chosen leader (a mutual the leader's card names) comes before a further leader; a bare
   first-degree connection who leads to no one comes after. A person whose current position is not at this
   company, or who joined it this month, is left out; a card that shows no current employer is
   evidence of neither, and the main page decides (step 2).
   - A target reached through a first-degree contact (a mutual connection the cards name) gets
     `via: <the contact's name>`, and the contact's record names the target in `intro_for`. The
     intro ask goes first; the InMail only if no introduction comes, and render's `## Write to`
     says so once the owner picks the target, a chief included. The target's `channel` is that
     fallback (inmail, email, connection_note), never `intro`: the scorer reads the introduction
     from `via`.
   - `segment` is set only from a source: a LinkedIn line Relate quotes in discovery.md, or a page
     Research cites. Without one, leave it out; a leader is not ruled `other` on a guess.
6. **Write the records.** One `people/<slug>.json` per target with what LinkedIn shows (the
   schema below; `linkedin` is the profile URL, which is what makes its `degree` count), and
   `discovery.md`: every person found, by search; who was picked and why; who was left out and
   why; pages spent against the budget, this run and in total; the ids as `employmentcrew outreach
   ids` prints them now. Under `## Paths`, tally the mutual names across every card at the
   company with the targets each reaches: where nothing is shared, a mutual the owner knows is the only
   relationship there is, and the owner names them in the Ties survey (render lists them too). Records a later run supersedes move to `<ws>/archive/`, and discovery.md
   names the live path.
   Then `employmentcrew outreach relate "<folder>" ok --pages <search>,<profile>,<company> --ws <ws>`.
   Blocked: `discovery.md` still says what was read, what stopped it and the words on the page, and
   `outreach relate "<folder>" blocked --kind linkedin|chrome`. A company counts as done only once
   its Relate is `ok`.

## Research

One `employ-outreach` per person, web only. Read `people/<slug>.json` and `map.md`, then search
the person by name and company: talks, podcasts, interviews, papers, posts on their own site,
open source, company blog posts they wrote, conference bios, the press about their work. When a
source names another employee at director level or above in the role's segment or function (a
co-author, a judge, a fellow speaker), add the name, title and source to map.md under `## Found by
Research`: the Lead reads it before the next run's choice.

- **Interests.** One to three things they care about in public: a technical position they argue,
  a project they talk about, a cause they work for in their professional life, a pastime they put
  in a professional bio. Each with its source URL and date. Recent beats old (within 18 months
  where there is a choice).
- **Never:** family, home, health, faith, politics or money, even where public; a page left out
  under these rules is noted only as "one page left out under the privacy rules", with no
  category and no site; their own job
  search (an "open to work" flag); identity: ethnicity, gender, orientation, age, disability,
  military or veteran status, an ERG or affinity group; any page on a contact-lookup,
  people-search or org-chart site (RocketReach, ZoomInfo, Apollo, ContactOut, Lusha, SignalHire,
  PowerToFly profiles, village.ai, theorg, Spokeo and their like), even to confirm a title:
  `outreach check` refuses a record that cites one, and a search snippet from one counts as
  reading that site, so it isn't used either; a data broker's page about the person; anything from a personal account's private posts; a guess. `outreach
  check` refuses a draft, a record's title or a people/<slug>.md that touches these. A site you
  didn't open is named without its address ("theorg", not its URL), in a clause that says so.
- **Address.** `published` when the person or the company published that exact address;
  `inferred` when Map's pattern is `inferred` (five or more examples, 75% or more) and the
  person's name fits it. Write an `email` object only for those two; a weak pattern stays in
  `map.md`, and the channel falls back to LinkedIn. Record the pattern, the examples and where
  each was found. Never a personal domain. An address the company's own page publishes for
  contacting this person ("Direct contact for <name>") also sets `email.invited: true`. A
  published address map.md lacks is appended under its Address format as `published: <addr>
  (<url>), <name>`, as names are under `## Found by Research`.
- **Activity.** `activity` is how often they post or speak in public, from dated sources: weekly,
  monthly (something in each of the last few months), rare (one or two in the last six months),
  none (nothing in six months). `activity_source` names the page or feed you counted from and the
  window you counted ("posts, past six months"); without one, leave both out and the scorer leaves
  the factor out. The scorer reads `rare` only over a window of six months or more, and a dated
  appearance in the last 30 days as monthly. Date each appearance to the day where its page does
  (`2026-10-29`); the day you searched or read follows "searched" or "read", and the scorer
  skips it.
- **Opener.** The one interest the owner can mention lightly and honestly, with a line on why it
  connects to them (from the bank). `specific: true` only when it is theirs and sourced.
  `opener.read` says how much of its source you read, as it was: `page` (a sentence on a page you
  opened), `summary` (a search snippet or AI summary only) or `title` (a title, date or one-line
  listing only). A record merged since 2026-11-10 with a specific opener and no `read` fails
  `outreach check` (`opener-recorded`), and render scores the opener general. Before an episode or
  talk opener rests on its title, look for a transcript
  (YouTube captions, a podcast index or show-notes page), and note every other appearance of theirs
  on a page you open (nobody heard the episode the InMail called the reason
  for writing).
- **Shared history.** Confirm or correct each `shared` entry: their dates there against the owner's
  (`their_start`, `their_end`, `role`), and what the overlap was. At a customer or partner, set
  `contact: true` only where a source shows they worked on the owner's side of it (the same account,
  team or program: the partner's field organization that worked their account); anyone else who was there then shares
  the name only, and scores as such.
- **Segment.** `segment`: `same` when they work in the posting's segment or its reporting chain,
  `adjacent` when they work beside it (the same function in a neighbouring segment), `other`
  otherwise, each only from a quoted line or a sibling posting Map lists; otherwise leave it out.
  A function leader in another segment scores as a peer.
- **The opener's date.** Copy the interest's `date` into `opener.date`: the scorer counts an
  opener older than eighteen months as general, one older than three years as none, and an
  undated one as general. A line from the posting is the role, not the reader, and is never an
  opener.
- **Interest kinds.** Each interest carries `kind`: `talk`, `episode`, `panel`, `post`, `article`
  or `paper` for a dated appearance, and `about`, `headline` or `bio` for a line with no date of
  its own, which gets no `date` (the day you read it isn't one; `outreach check` fails any date
  on one).
- **Leads first.** The person's saved card and experience lines in linkedin.json, and every
  map.md line that names them, are leads: for each, find the public page that dates it before
  searching the name cold (a partner program the person launched at a conference
  was in their own experience lines, and Research found only an undated book listing).
- **Possible ties.** When a source puts the target beside someone from one of their employers or a
  `related` partner (a co-speaker, co-author or fellow panelist), add `- possible tie: <name>,
  <org>, <title>, <source>` under `## Paths` in discovery.md; render lists it for the owner.
- **Investor listings.** An investor or LP page is a lead, not a source: find the same position
  on a professional page, or mark the interest "LP listing" and never name the fund in a draft.
- **Sponsored pages.** An interest from a page labelled sponsored, partner content or "brought to
  you by" gets `sponsored: true`; Write names it as the company's own piece ("Acme's piece in
  Trade Weekly"), never as the outlet's coverage of them.
- **The opener's bridge** obeys the bank's `limits` and Write's reader rules: no bridge through a
  fact the reader's world would question (the Navy work for a public-sector reader), and no opener
  whose topic is a certification or program the bank says they lack (FedRAMP, SOC 2). The bridge
  names the fact ids its claim about them rests on, `opener.bridge_facts: [ids]`.
- **Aggregators.** A name Map took from an org-chart site is a lead to search elsewhere; nothing
  from the site, page or snippet, is a source of a title or a place.

Fill the record and write `people/<slug>.md` for the owner: who they are, the history they share
with them, what they care about (each with its link), the address and how it was found, the opener.
Where the Lead or Relate left a note on where a field came from (`provisional`), replace it with
the sources; don't append to it.

## Verify

A second `employ-outreach` per person, told to find what is wrong. Open each source again; for
LinkedIn, the saved record is `linkedin.json` (Verify has no browser).

- Is every source about this person, not a namesake? Same company, title, city or photo caption.
- Are the title and company current? LinkedIn and one company or self-published page agree; where
  no such page exists, write "LinkedIn only" and pass on LinkedIn. Never a lookup, people-search
  or org-chart site to confirm it, nor its snippet in a search result: that counts as reading it.
- A LinkedIn title that a dated press line contradicts, with no self-published page linking the
  profile, sets `currency: unconfirmed` on the record. A namesake check that reads the company
  and city off the same card confirms nothing (a CEO headline stood against
  press naming another CEO, and the target ranked first).
- Every qualifier on a title ("co-founder per ...", "LinkedIn headline only") carries its page's
  URL and the date the page gives. A directory that relays press is marked "secondary", and the
  first-party byline (an essay the person co-authored on the company's site) is cited beside it.
- Does each shared-history claim hold, by their dates against the owner's?
- Is each interest public, professional or self-published, and not in a private category?
- Does the address evidence say what the record says it says?
- Does the opener's source say what the opener claims? When `opener.read` is `page`, write
  `verify.quotes: {opener: "<the sentence on the page>", interests: ["<sentence>", ...]}`, each
  copied from the page you opened. A claim with no sentence on the page it opened is rewritten from
  what the page does say, or set `specific: false` and `read: summary` (an
  opener Verify called "lightly verified" from a search summary kept ×1.2). `outreach check` fails
  a page opener you passed with no `quotes.opener` (`opener-quote`), and notes that say a claim in
  a specific opener came from a search summary (`opener-summary`). In a
  transcript without speaker labels, quote the line where they name themselves and give the time
  of each line put to them; a line nobody is named for is `attributed: inferred`, and Write gives
  it to the panel ("at Connect, the panel said"), never to them.
- An `activity` resting on one `latest_post` is removed, for everyone alike, from the record and
  from the prose in people/*.md and discovery.md ("posts often" with one post behind it); the
  scorer reads `latest_post` as recency.
- For each claim you remove or narrow, search the record and people/<slug>.md for its words and
  change every occurrence: a scope dropped from the title still stood in the opener.
- Check the opener's bridge against facts.yaml: its claim about them rests on the ids in
  `bridge_facts`, each saying what the bridge says.
- Check the address evidence against `evidence/<date>/emails-<domain>.json`, not by crawling one
  repository again: the tally reads several.

Set `verify: {verdict, notes, quotes}`: `pass`; `fix` (corrected in place, each change noted); or `drop`.
Drop only on evidence against the record: a namesake, a newer employer, a departure. Missing
interests or a missing opener is never a reason; a first-degree intro path needs neither, and its
saved card in `linkedin.json` is enough for its title and company. Leave `degree`,
`mutual_count` and `company_size` as Relate and Map wrote them; correct `activity` where its source
says otherwise, but never add it (the scorer reads `latest_post` the same way for everyone). `render` leaves out a drop.

## Write

One `employ-writer` for each person the owner picked (`pick.json`), and one for the introduction
note when a contact's record, one Verify kept, names a pick in `intro_for`; nobody else at the
company is written to (the owner's ruling of 2026-11-10, one person per application, or each one they
names). Read `people/<slug>.json` and `.md`,
`map.md`, the folder's `posting.md`, their letters, the bank, and both voice files. Their own draft
(`cover-letter.owner-*.md`) is the reference for how they sound; `cover-letter.md` is what the
company has already read, so don't repeat its lines. Where their letter and `outreach check` differ,
the check wins.

`drafts/<slug>.md` is front matter, then one section per channel:

```
---
person: <slug>
name: <Name>
channel: email | message | inmail | connection_note
to: <address, when the channel is email>
email_status: published | inferred
facts: [<fact ids every claim cites: roles[].facts[].id, never a role id>]
roles: [<role ids behind a title or a date, when one is named>]
positioning: [<positioning keys a line quotes>]
opener: true | false
owner_reads: <the source's url, when the opener is a talk or episode read from its title or a summary>
variant: <short-name, an A/B arm the Lead named; optional>
---
## Email
Subject: <under 70 characters>

<70 to 130 words>

## InMail
<600 characters at most>

## Connection note
<200 characters at most>
```

- Open every section, after the greeting, on the owner's clause from `state/outreach.yaml`
  `drafts.opening` (default "I recently applied for {position} (on {date}), and I", this owner's
  ruling of 2026-11-10), {date} written "November 9" from the log's `applied`. What follows "and I" is why they are
  writing to this person: the history they share, or what they want to hear from them. `outreach
  check` fails a section that opens otherwise (`opening`), and where a folder holds two drafts or
  more the company pass varies what follows the clause between them, never the clause. Name the
  position one natural way in both ("Acme's Field CTO role"): the company gate leaves the clause
  out, and a role reworded per draft to dodge it read as applying for a person (rewrite, 2026-11-10).
- One shared fact from the bank, cited in `facts:`; no figure the bank doesn't hold. Where nothing
  is shared, the first choice is the fact nearest the posting's core requirement, from the first
  lines of fit.md's Strengths, in new words (the cover-letter gate still applies): an AI
  data-layer role hears about their inference-caching work before a revenue line. The draft to a
  pick names their book in one clause or closes on a light line of their own, and restates, in new
  words, the position their cover letter takes on the company's product.
  The book clause states only the bank's `thesis` for it or a positioning entry the draft cites,
  never a framing from a cover letter ("finance's oldest problems" came from
  their letter, not the thesis); `outreach check` gates it as `book`.
- A draft to the hiring chain (`relevance: hiring_manager`) carries one clause tying the cited
  fact to the posting's core work, stated as their position, never as experience the bank lacks
  ("the same check is what a task's grader should do").
- The bank's in-house compounds ("must-fix", "nothing binds", "fails on the base", "agent
  crews") are restated in the reader's words unless the record shows the reader builds software:
  an engineering title (engineer, architect, developer, CTO, researcher, technical staff; a
  recruiter for engineers isn't one), or their own technical writing that uses the idea. "A
  second model has to reproduce any bug it flags before I act on it." The check's `jargon` gate
  warns on them and leaves the call to you ("no must-fix binds" went to a
  CEO who came to the job from chief of staff and AI-governance research, while "fails on the
  base" suited a co-author of an essay on RL tasks).
- No fact whose own text ends unresolved (a retired figure, a deal the partner dropped), least of
  all to a reader whose job is that result: `outreach check` fails it unless the front matter
  lists it under `accepts_open:` because the role needs it.
- The opener once, lightly. Where nothing is shared, look first for a parallel the bank supports
  (the same move or the same job: a product leader who became a Field CTO, as they did, say),
  then their freshest interest (six months over eighteen). An opener older than eighteen months is
  named as a topic, never quoted back as "your X". State a position of the owner's own that meets theirs;
  never compliment their work ("I read your post with interest" is the template line).
- An opener whose `read` is `title` or `summary` is one nobody heard: name the topic ("you've
  been talking about banks coming onchain"), never say it is why they are writing, never quote it
  back (`outreach check` gates this as `opener-read`, sentence by sentence, on a draft that uses
  the opener; `opener: false` isn't gated). When it is a talk or episode, add
  `owner_reads: <url>` to the front matter (gate `owner-reads`); render shows "listen before
  sending" in that target's row.
- An ask whose answer is already a target in the folder is rewritten: the top of the chain is
  asked what they want from the role, not who fills the org chart.
- Leave out a fact whose `limits` in the bank would invite a question it can't answer (the Navy
  work in front of a public-sector reader), unless the role needs it.
- One small ask they can say yes to in a line, and it names the role: to anyone outside the hiring
  chain, who leads this function for the segment, or a short conversation about how their team
  works with it. Never ask them to forward a resume or to vouch for the owner. The ask shrinks as the
  reader's seniority rises (fifteen minutes or a written answer for a VP, framed in each draft's
  own words), and every section to one person carries the same ask.
- To a `relevance: sibling` (the role's own title family, or the same title in another segment),
  the parallel is the job, sized as a peer: what their first months in it taught them ("what your
  first months in Edge taught you"), or who leads the function above it. "Seat" is this recipe's
  word, not the owner's; it never goes in a draft.
- A sponsored interest (`sponsored: true`) is the company's own piece: "Acme's piece in Trade
  Weekly", never "Trade Weekly's coverage of you".
- A claim about where the reader or the target sits in the org quotes a line in the record; with
  none, leave it out ("I hoped you might know her" is enough).
- Never edit `people/*.json`. A gate that fails on the record (`brokers`, `channel`) goes back in
  your notes to the Lead, with its line, for Verify to fix.
- A figure the bank's note says is not revenue (engagement growth) goes to no sales leader; it
  invites the question it can't answer.
- To a first-degree contact with no `tie`, no familiarity: never "the first person I thought of",
  "as you know".
- An intro-path message (the record has `intro_for`) carries no achievement and no figure: one
  line on who they are, the person they hope to meet by name and why, the ask, and a two-line note
  the contact can forward as it stands.
- A target reached `via` a contact gets `## After the introduction` (a reply in the thread the
  contact opens, 600 characters at most) and its fallback channel's section, which never names
  the contact: they may have chosen not to make the introduction.
- `## Email` only when the record has an `email`; otherwise the channel's section leads.
- Set `opener: true` in the front matter when the draft uses the record's opener; render scores
  the draft, not the record.
- Write the one draft you were given. Where the pick has an introduction note, or the owner named
  another pick here, another writer drafts it beside yours, and the company pass reads them
  together.
- First person, contractions, no em or en dash, none of the stock lines `outreach check` lists.
  Warm and plain, as their own letter is ("I'd love to"); one light line at the close is theirs, a pun
  is not.
- Every email, InMail and message closes on the line in `state/outreach.yaml` `drafts.closing`
  (default `Kindest regards,`, this owner's ruling of 2026-11-10: "they are personal outreach") and
  the bank's `person.name`, the email with their LinkedIn URL after it; `outreach check` fails one
  without it.
- The InMail is the email cut down, not a copy of it. The connection note is one sentence and the
  ask. A first-degree contact gets `## Message` (600 characters at most) in place of the InMail.
- A positioning line from the bank (`positioning.<key>`) is optional: use one only where it meets
  a sourced position of the reader's, and name it in the front matter's `positioning:`, as a fact
  is in `facts:`. Otherwise its characters go to the fact. It keeps its own subject and frame (their
  release test stays a release test); the bridge to the reader's interest is a clause of its own.
- At most two facts in `facts:`, the shared one and one more; `outreach check` fails a third. A
  fact the cover letter already rests on is a last choice: the hiring chain has read the letter.
- The owner's voice comes from their own letter in the folder (`cover-letter.owner-*.md`); where the folder
  has none, the newest one across applications/.
- Run `employmentcrew outreach check "<folder>" <slug> --ws <ws>` and fix until it passes. It also
  refuses a run of eight words the company's cover letter already holds, and a figure that isn't in
  a fact the draft cites.

**The company pass.** A folder holds one draft, the pick's, or two when the pick is reached
through an introduction: the note to the contact and the message to the pick. Where the owner named
more than one, it holds each pick's draft and each one's introduction note. With two drafts or
more, one `employ-writer` reads them together, since a contact may forward the note and the pick
then reads both, and two picks in one org compare notes. They share no sentence, subject, position,
section's first words or ask's frame ("fifteen minutes, or a written line"); vary the fact, the
position and the ask. With one there is nothing to compare, and no pass runs.

`employmentcrew outreach check "<folder>" --ws <ws>` with no slug adds a `(company)` row. Its
`one-per-application` gate fails drafts for anyone but the picks and the contacts who introduce
them; without a pick, drafts for more than one target fail it (a contact's note counts with the
person it introduces), and it says the owner picks one first; a person pick.json names whose record
is gone or was dropped by Verify fails it too. A writer never moves, deletes or empties a draft to
pass it: the Lead settles it with the owner's pick. With two drafts or more the row also gates an
eight-word run or subject in any two and two opening a section on the same five words or sharing
the ask's frame; with one it skips those. Its `map-sources` and `candidate-titles` gates
run either way.
Reword a shared sentence before swapping a fact; a swapped fact still passes the reader rules
above (no fact whose own text ends unresolved, no non-revenue figure to a sales leader), and a
draft the pass changed is checked again. The pass appends `## Company pass` to discovery.md: each draft it changed and why (the same fact
in two, the same opening words), naming people, never a pronoun. The Lead's report reads
that, not Write's per-draft notes.

The pass leaves a named arm's approach alone (`variants` in the workflow's args) and keeps its
`variant: <level>` in the front matter.

## Person record

`people/<slug>.json`, what `outreach score` reads. Every field the scorer uses is here; leave out
what isn't known rather than guessing.

```json
{"slug": "pat-doe", "name": "Pat Doe", "title": "SVP of Emerging Technology",
 "company": "Acme", "linkedin": "https://www.linkedin.com/in/pat-doe/",
 "degree": "2nd", "mutual_count": 3, "mutual_names": ["..."],
 "relevance": "hiring_manager | function_leader | recruiter | executive | sibling | peer",
 "relevance_source": "<the line that makes it so: a map.md chain, a posting's title>",
 "segment": "same | adjacent | other", "latest_post": "1w",
 "via": "<a first-degree contact's name>", "intro_for": "<the target's name>", "tie": "<how they know them, from the owner>",
 "seniority": "c_suite | vp | director | manager | ic", "company_size": "1K-5K",
 "currency": "unconfirmed",
 "shared": [{"kind": "employer | school | partner | customer | publication | community",
             "what": "Initrode", "role": "globex", "their_start": "2018-04", "their_end": "2022-01",
             "contact": true, "detail": "...", "source": "<url>"}],
 "activity": "weekly | monthly | rare | none", "activity_source": "<url counted from, and the window>",
 "interests": [{"what": "...", "kind": "talk | episode | panel | post | article | paper | about | headline | bio",
                "source": "<url>", "date": "2026-05"}],
 "email": {"address": "...", "status": "published | inferred", "pattern": "first@domain",
           "examples": ["..."], "source": "<url>", "invited": true},
 "channel": "email | message | inmail | connection_note (the one the draft goes on; for a via target, the fallback)",
 "opener": {"text": "...", "source": "<url>", "specific": true, "read": "page | summary | title"},
 "verify": {"verdict": "pass | fix | drop", "notes": "...",
            "quotes": {"opener": "<the sentence on the page>", "interests": ["<sentence>"]}}}
```

`currency` is set only by Verify, and only to `unconfirmed`: dated press contradicts the LinkedIn
title, and no self-published page links the profile. `email.invited` is set only by Research,
when the company's own page publishes the address for contacting this person.

A record merged before 2026-11-10 (linkedin.json's `date`) may have no `opener.read`; it counts as
`page`. One merged since needs it: `outreach check` fails a specific opener without it, and the
scorer counts that opener general.

## Scoring

`employmentcrew outreach score` turns a record into an estimate: a base by connection, times
factors, capped at 65%. The numbers are priors from cold- and warm-outreach norms (cold mail to
executives answers in the low single digits; a first-degree note does many times better), not
measurements; `calibrate` replaces them with the owner's own once outcomes are recorded.

| Base | |
|---|---|
| First-degree connection the owner knows (`tie`), or who overlapped the owner at an employer or worked with the owner at a partner or customer | 30% |
| First-degree connection at a `related` partner or shared employer in their years there, no contact shown | 20% |
| First-degree connection, nothing more | 15% |
| 2nd degree, overlapped at a shared employer, or worked with the owner at a partner or customer | 15% |
| 2nd degree, shares an employer, school or other history | 10% |
| 2nd degree, nothing shared | 6% |
| Not connected, overlapped / shares history / cold | 8% / 5% / 3% (cold 5% at a company of 50 or fewer) |

Factors: mutual connections ×1.05 each up to ×1.5; relevance (hiring manager 1.4, recruiter 1.3,
function leader 1.2, sibling and peer 1.0, executive 0.8 above 200 people or where the size is
unknown); seniority by company size (C-suite 0.5 at over 5,000 people,
0.65 at 201 to 5,000; VP 0.85 and 0.9); activity (weekly 1.2, monthly 1.05, rare 0.85, none 0.8);
channel (email published 1.2, or 1.5 in its place when `email.invited`; inferred 1.0; LinkedIn
message 1.1; InMail 0.9; connection note 0.8); role unconfirmed (`currency: unconfirmed`) 0.7,
which also ranks the target after the confirmed ones in its tier; opener (specific and sourced
1.2, general 1.0, none 0.9). The small-company cold base and the invited address read "a prior
until 20 outcomes" in `base_why` and the channel factor; once 20 messages have a recorded reply
or no-reply, they say how many calibrate has to test them. Where the search card and the record
disagree on the degree, the card's counts unless `degree_source` names the owner or a profile read
dated 2026-11-11 or later, and `base_why` says so; a `2nd` with no mutual connection never stands
against the card. A lone `latest_post` is recency,
never better than monthly. An opener counts as specific only when its `read` is `page` (or absent
on a record merged before 2026-11-10) and, once Verify has run, `verify.quotes.opener` holds the
sentence behind it. The contact who introduces is not also counted as a mutual.

A target reached `via` a contact is two paths: the contact answers (their own estimate) and
introduces (60%), and the target answers a warm thread (30% times relevance, seniority, activity
and a role unconfirmed); otherwise the fallback channel goes cold at the record's own estimate. targets.md shows
both.
