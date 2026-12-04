# Scout

**Reads:** `<ws>/state/targets.yaml` and `<ws>/applications/log.json`. The fact bank is read by the
scout subagent, not here. The crew's catalog of sources, `<crew>/knowledge/catalog.yaml`,
and the owner's companies, `<ws>/state/companies.yaml`, are read through `employmentcrew scouts catalog`.
**Tools:** `Read`, `Grep`, `Glob`, `Edit`, `Write`, `Bash`, `WebFetch`, `WebSearch`, `mcp__claude-in-chrome__tabs_context_mcp`, `mcp__claude-in-chrome__list_connected_browsers`, `mcp__claude-in-chrome__select_browser`, `mcp__claude-in-chrome__tabs_create_mcp`, `mcp__claude-in-chrome__navigate`, `mcp__claude-in-chrome__get_page_text`, `mcp__claude-in-chrome__javascript_tool`, `mcp__claude-in-chrome__browser_batch`, `mcp__claude-in-chrome__find`, `mcp__claude-in-chrome__computer`, `mcp__claude-in-chrome__tabs_close_mcp`, `mcp__claude_ai_Gmail__search_threads`, `mcp__claude_ai_Gmail__get_message`.
**Tools (lead):** `AskUserQuestion`, `Agent`, `SendMessage`, `PushNotification`.

**Inbox rides with every full run** (owner, 2026-11-04: scout and inbox "are disjointed and often
fall out of sync"). A run that reads the saved selection, or any run with no source named, starts
one `employ-correspondent` beside the scout copies, in the same message, for the inbox leg
(`flows/inbox.md`, "In a scout run"). It owns all of the run's mail: it files receipts and replies,
reads the job-alert mail (LinkedIn, Indeed, Glassdoor) and the leads in recruiters' and boards'
mail, puts them through the same filter, and archives what it read in the same pass. The scout
copies read the web, API and Chrome sources only, and skip the mail sources in `sources:`. The
leg's kept postings join the boards' in step 3, so the owner sees one survey. After the run's last
Submit, the Lead starts the receipts pass (`flows/apply.md`, step 5). `scout <source>` naming a
mail source runs that source alone, in a scout copy, as before.

## Quiet check

A bare `/employ` or a saved-selection run starts here, in the Lead, before any agent (owner,
2026-11-04: a run right after a full one should check mail and boards, find nothing, and use very
little context). Every agent costs about 44,000 tokens before its first tool call, so none starts
without work. The check is one `scouts quiet` call and one Gmail search (owner, 2026-11-04);
`scouts due` and `scouts run --quiet` are the commands it calls, not steps of their own.

The Lead reads this section (`employmentcrew flow scout "quiet check"`) alone, and `rules.md` and
`employmentcrew flow scout steps` only when something is new.

1. `employmentcrew scouts quiet --ws <ws>`, in the foreground with `timeout` 600000 (about 7
   minutes on 2026-11-04, against 18 for the old full run: the boards with a `budget:`, in the
   catalog or on a company in `state/companies.yaml` (Eightfold, Workday and Oracle Recruiting Cloud
   boards, Apple, Amazon), read a slice of their queries a run in rotation). If Claude Code moves it to the background, wait for its
   notification and read its output file once. It prints about a dozen lines: `chrome due:` (the Chrome boards in `sources:` not read
   in the last 20 hours) and `chrome skipped:`, each with when it was read; `inbox_query:`; `api:`,
   the totals; a `kept |` line per new posting (everything an earlier run kept drops as `seen`);
   a `rotation:` line per board read in rotation (not an error); and an `error:` line per source that
   failed or read short.
2. Mail: `search_threads` with `inbox_query`, `pageSize` 50, `view: THREAD_VIEW_SUMMARY`. It
   finds the mail since the last inbox run and every job alert still in the inbox, whatever its
   date: `/employ inbox` moves that mark without reading alerts (2026-11-10).
   - No threads: `employmentcrew scouts mark inbox --ws <ws>`; no agent.
   - Every thread from an alert sender (`jobalerts-noreply@linkedin.com`, an `indeed.com` sender,
     `noreply@glassdoor.com`, `info@glassdoor.com`), judged by the sender in the summary: one
     `employ-alerts` (Haiku), labelled `Alerts: <n> threads`, briefed with the workspace and the
     thread ids. It runs `flows/alerts.md`, archives what it filed, marks the inbox and returns the
     kept postings and any `not alerts:` ids; start the Correspondent for those.
   - Any other thread (a receipt, an employer's reply, a recruiter's lead, a board digest from
     another sender): the Correspondent for the inbox leg, naming every thread id, alerts included;
     it reads the alerts in the same pass (`flows/inbox.md`, "In a scout run").
3. Kept postings, from step 1's `kept |` lines and the mail leg's report: none, no scorer. Otherwise
   read `rules.md` and go on at "Steps", step 3.
4. Chrome boards: one scout copy for each board under `chrome due:`, one at a time, as below. A
   board under `skipped` is read only when the owner names it (`scout <source>`).
5. Nothing anywhere: tell the owner in one line (mail threads, boards read and skipped, new
   postings: 0, and any `error:` line), journal it with the usage line, and stop. The survey of
   step 4 below opens only for postings kept this run.

## Steps

Gmail is read for job-alert mail and mail leads only. Only MyGreenhouse, Google
Careers, the Chrome aggregators, a careers page with no known board and the trace of a pick need
Chrome; `employmentcrew scouts run` prints a `next` line for each of those. The Lead asks the
surveys (steps 0 and 4) and starts the scouts.

Every `employmentcrew scouts` command below takes `--ws <ws>`. Each one filters what it read against `targets.yaml` (titles as whole words,
location rules, and the log by URL, id and company plus title), prints the kept postings as JSON
lines (`--table` for a short table), and saves everything it read, kept or dropped with the reason,
to `<ws>/evidence/<date>/<source>[-<slug>].jsonl`. A second run that day adds to that file and
never replaces it: each row's `pass` is the day's run that first read it (1, 2, ...), and a posting
an earlier pass holds (same id, else URL) keeps its first record. A posting an earlier pass that
day already kept, and so printed, is dropped as `seen pass <n>`: a second pass prints only new
cards, so nothing is scored or surveyed twice, and the drop shows in the counts. A posting an
earlier day in the last 30 kept is dropped the same way as `seen <date>` (the first day that kept
it), matched by URL or by company and title, so the same role reposted on another source is seen
too: a run prints only new cards (owner, 2026-11-04). To score those again on purpose (the owner's
targets changed, say), add `--rescore`; it prints them, flagged `seen <date>`, without writing them
twice. Each source's run is written to `<ws>/state/scout-runs.yaml` (when, cards read, new, seen;
for alert mail the newest message read), and `employmentcrew scouts last [<source>...] --ws <ws>`
prints it; a `--queries` or `--rescore` pass doesn't count as a run. Flags are shown to the owner, never a reason to
drop: `location` (outside `location.accept`), `stale` (posted more than `max_posting_age_days` ago,
by ISO date or Workday's "Posted N+ Days Ago") and `company` (a company the log already shows as
applied or tailored, so one company is not applied to across levels).

The crew and the owner hold different halves of the search. The crew holds how to read each
source: the catalog (APIs, URLs, boards, each Chrome recipe's timings) and the scripts in
`flows/browser/`. The owner's `targets.yaml` holds which sources to read and what to keep, and
every run's results go to their workspace. Nothing in this flow writes a source's mechanics into
the owner's file or a posting into the crew.

0. **Choose the sources** (a run with no source named; skip it in a scheduled run).
   `employmentcrew scouts catalog` lists every source the crew can read and every company in the owner's
   `state/companies.yaml`, grouped by tag, marked `chosen` as `targets.yaml` has them, with `decided`
   (the date of the last choice) and `unknown` (entries neither file holds).
   - `decided` empty (a first run, or an older file): survey the owner with AskUserQuestion,
     multiSelect. One question for the cross-company and Chrome sources (MyGreenhouse first), then
     one question per tag group the owner's `target:` sectors suggest, four companies per
     question, chosen ones first. Offer "add a company" as the last option.
   - `decided` set: one question, "Scout the saved selection (N sources, M companies)
     (Recommended)", "Add or drop sources or companies", "Scout one source only".
   Write the answer with `employmentcrew scouts select --add a,b --remove c`, which rewrites only `sources:`,
   `companies:` and `sources_decided:` in `targets.yaml`, keeping its comments, and journal it.
   A company the owner names that `state/companies.yaml` lacks: see "A company the crew doesn't know yet".
1. Read the postings, from the source the run names or, with none, from every entry in
   `targets.yaml`'s `sources:` and `companies:` (`employmentcrew scouts run`; a company is named as
   `state/companies.yaml` names it, or as `<ats>:<slug>`). The sections below say how for each. A source that fails
   prints `<entry>: failed: <error>` and the run goes on; say which failed in the report and
   journal it. Each entry prints a `[n/N]` line as it lands, so a run cut short still shows how far
   it got. A board given a `budget:` (on its company entry, its source or its ATS: a large
   Eightfold tenant, Apple, Oracle Recruiting Cloud) reads its queries in rotation: a slice a run that fits the budget, from the cursor
   `rotation:` in `<ws>/state/scout-runs.yaml`, so every query is read over successive runs, and a
   `rotation:` line says where it stopped. A 429 backs off inside that budget; a query it couldn't
   finish is the next run's first. To read such a board in full on demand, run it with run_in_background as
   `timeout 45m employmentcrew scouts run <name> --full --ws <ws>` (`timeout 45m employmentcrew scouts eightfold
   <slug> --ws <ws>` for one tenant), since a large Eightfold tenant's 429s make it slow; `--queries "<the
   list>"` reads only those, appending to the day's evidence. A full run with every budget should finish
   inside one foreground Bash call. A `--full` run that `timeout` cuts off has printed a `[n/N]` line for
   each entry it finished and saved no evidence: report how far it got, and read the rest by name.
2. The filter has already dropped companies on `company_exclude` (the owner's block list, `blocked`), listings marked Applied, listings in `log.json` and titles that
   fail `title_include` / `title_exclude`, titles naming none of the `levels` (unless `level_implied`
   covers them; `levels_by_company` lowers or lifts the gate at named companies), a source's
   `title_require` when one is set, and a USD annual range whose top falls
below `min_salary` (hourly, foreign, ambiguous or missing pay is kept). Check that the kept list makes sense, nothing more.
   A posting an earlier run in the last 30 days kept is dropped as `seen <date>` or `seen pass <n>`;
   it was already put before the owner or set aside. Report it by count ("15 new, 40 seen before")
   unless the owner asks for them (`--rescore`).
3. Score the survivors not `seen` (up to 12, unflagged first), from the scout copies and the inbox leg together. The scout does this itself, or splits
   them into batches of about the same size across copies of `employ-scout` (its brief, "Working in
   parallel"). Each scorer works from the output of `employmentcrew brief score_postings workspace=<ws>`
   as the brief, the job URLs, and the newest `<ws>/applications/scout/<date>.md` for calibration
   against earlier scores. A posting page that redirects or renders by script is read from its
   board's `posting:` endpoint in the catalog (`employmentcrew scouts catalog` does not print the boards; read
   `boards:` in `catalog.yaml`): Greenhouse's job JSON, and Workday's
   `/wday/cxs/<tenant>/<site>/job/<path>` JSON, which holds the full description. It reads each
   posting, saves its text under `<ws>/evidence/<date>/`, extracts the requirements, scores fit
   against the fact bank, and lists any knockouts. The scout merges the scores, writes
   `<ws>/applications/scout/<date>.md` and returns 12 lines or fewer.
4. Drop anything below `min_fit_score`. Survey the owner with AskUserQuestion, multiSelect,
   putting four postings per question and up to four questions per survey. Each option's label is
   "Company: title"; its description is the fit score, salary, location and knockouts in one line.
   When one posting or none clears the bar, offer the best one or two below it as labelled options
   rather than ending the run silently.
5. Record the picks, and the passes with "declined <date>", in `log.json`, and journal the run.
   A pass is every option the owner left unticked, and every option of a question left unanswered:
   no tick is a decline, logged that turn, never held for a later pick and never offered again
   (owner, 2026-11-04). A below-floor posting is still offered rather than declined on the rule;
   once offered, the same holds.
6. **Trace and save each pick** (below) before any Tailor starts. Then run **Tailor**
   (`flows/tailor.md`) for each pick whose folder holds `posting.md`.

The scout reports what it read and scored, never the mailbox's archive state. Whether an alert or
a receipt has been archived is the Correspondent's to say: application mail carries `archived` in
`log.json` (`emails[]`, listed as pending by `employmentcrew inbox archive --ws <ws>`), and alert
mail is archived in Inbox step 5 and reported in that run. A scout's own earlier Gmail search is
stale the moment the Correspondent runs, so the scout says nothing about archiving unless it reads
it from the log. In a full run the inbox leg reads and archives the alerts in one pass, so none is
left behind.

## Trace and save each pick

The scout holds the crew's web reading, so it traces each posting the owner picks (or names by
URL) to the employer's own posting and saves it, before a Tailor starts. The tailor has no web
tools; given a folder without `posting.md` it stops with `needs scout trace`.

1. **Trace an aggregator's posting to the employer.** A posting found on HiringCafe, Glassdoor,
   Himalayas, Indeed, LinkedIn alerts or Hacker News is a lead; the crew tailors for and applies at
   the employer's own posting. HiringCafe: open its `/job/<slug>` page and run
   `flows/browser/trace-employer.js`, which returns the employer's link from the page's
   `apply_url`. Glassdoor (no such link) and the rest: find the company's board (the catalog's ATS
   readers, `scouts` with its slug, or its careers page, as in "A company URL" below) and match the
   title and place. Take the board's slug from the careers page's own Apply link, not a guess from
   the name: Acme's might be `jobs.ashbyhq.com/acme.ai`, where `acme` answers 404 (2026-10-28).
   If the employer's posting is gone, the lead is closed: log it `closed` and stop. If no employer
   posting can be found (Glassdoor's Easy Apply listings are often hosted only there), say so and
   return it as a question for the owner before anyone applies through the aggregator.
2. Create `<ws>/applications/<YYYY-MM-DD> <Company> - <Role>/`, with the company and role as the
   posting writes them (for example `2026-10-15 Acme - Field CTO`; strip `/` and `:`). Save the
   employer's posting there as `posting.md`: its URL on the first line, then its full text, from
   the evidence file when the scoring step saved one, otherwise from the board (the posting's
   `posting:` endpoint in the catalog). When the board lists the form's questions (Greenhouse's
   `?questions=true`), add them under "Application questions".
3. Write the employer's URL into the log entry (`url`, with the aggregator's as `via`) and the
   folder. Return the folder paths, one line each, with any posting that couldn't be traced.

## Reading a board in Chrome (MyGreenhouse, Google Careers, a careers page)

The same recipe for every board the browser reads; it is written down because improvising it
loses an hour each time (2026-10-17, 2026-10-24). The scripts are in `flows/browser/` beside this
file: `cat` one and paste it as the `text` of `javascript_tool`.

0. **One board a copy, 12 queries a copy.** The Lead starts one `employ-scout` per Chrome board,
   one at a time, and gives each at most 12 queries (`--queries "<12 of them>"`); a board with more
   runs again with the rest. A copy given every Chrome board and the full query list ran out of
   context before filing anything (2026-11-03); one board and 12 queries finished.
1. **Collect in the page, not in the conversation.** For each query: `navigate`, `computer` wait,
   then the board's collect script, which appends the cards to `sessionStorage.__cards` (kept
   per origin across navigations) and returns only a count line. Don't write these steps by hand:
   `employmentcrew scouts batch <source> --tab <id> --fresh` prints the `browser_batch` input for the first
   batch from the catalog's recipe (its URL, wait and queries per batch: two on MyGreenhouse,
   seven on Google, three on Meta), and `--from <next>` the following one; pass its `actions`
   as they are. If a batch times out, the cards it had stored are still there: run
   `JSON.stringify({n: JSON.parse(sessionStorage.getItem('__cards')||'[]').length, q: new URL(location.href).search.length})`
   to see how far it got, then rerun `batch` from the query it stopped on (without `--fresh`).
   If the extension reports "not connected", call `list_connected_browsers` and retry once; the
   tab and its storage survive. If it lists a browser that isn't `inUse`, `select_browser` it (one
   browser: that one; several: return the list to the Lead, who asks the owner). A subagent can see
   "not connected" while the Lead's session sees the browser (2026-11-04); return it to the Lead
   rather than retrying further. When a recipe's timing stops working (the list stays on
   "Loading..."), find the timing that works, change it in `catalog.yaml` with the date, and
   propose that change; don't carry it in the conversation.
2. **Gate in the page, then dump through it.** `javascript_tool` truncates what it returns, and
   `get_page_text` may return at most 50,000 characters inline with no saved file (2026-11-04:
   Glassdoor's 1,859 cards were about 1 MB, and HiringCafe's dump came back cut). So:
   - `employmentcrew scouts gate <source> --ws <ws>` prints a script built from the owner's
     targets.yaml (block list, `title_include`, `title_exclude`, `levels`, `levels_by_company`,
     `level_implied`, the source's `title_require`); run it as the `text` of `javascript_tool`.
     It keeps the passing cards in `sessionStorage.__gated` and returns
     `{cards, distinct, kept, dropped}` (Glassdoor 2026-11-04: 1,859 to 42). Keep that line.
     The script also carries hashes of the cards this source kept in earlier runs (the last 30
     days, and today's earlier passes) and drops those in the page as `seen`, so only new cards
     are dumped; `scouts gate <source> --rescore` leaves them in.
   - `flows/browser/dump.js` (`KEY '__gated'`) replaces the page with 80 of those cards between
     `CARDSDUMP` and `CARDSEND`; then `get_page_text`. Its count line says `last: true` when the
     slice reached the end, otherwise raise `SLICE` by one and repeat. A result without `CARDSEND`
     was cut short: halve `SIZE`. Where `get_page_text` takes `max_chars`, pass 120000 and set
     `PAD` 15000, so each slice is saved to a `.json` file under the session's `tool-results/`
     and nothing is retyped; where it doesn't, the result is inline: save it to the scratchpad
     with a quoted heredoc. `get_page_text` folds the dump's newlines, which is why the markers
     exist and why the reader parses object by object. Never build the dump with `innerHTML`:
     google.com enforces Trusted Types and throws.
   - Never shorten the dump by picking cards by eye or with a gate of your own: `scouts gate` is
     the same rule set as the filter, and the filter still judges every card it passes.
3. **Filter from the file.** `employmentcrew scouts filter <name> <file>... --gated '<the gate's line>'`
   reads JSON lines, a saved tool result or an inline dump saved to a file (any number of
   `CARDSDUMP`...`CARDSEND` slices in one file), runs the full filter (log, seen, salary,
   location) and adds the page's counts to its summary line as `title (in page)` and so on.
   `filter mygreenhouse` for `{"href","text"}` cards, `filter google` or `filter careers-<host>`
   for posting objects. The cards the gate dropped are counted, not listed, in the evidence;
   with `max_chars` and a small board, `KEY '__cards'` dumps every card when the evidence should
   list them all.
4. **Read the summary line, then the kept list.** `in log` drops match by URL, by posting id, or by
   company and title together, so a company that re-posts the same title after a rejection is dropped
   silently, while a different title at a company the log holds is kept (flagged `company` only when
   that company was applied or tailored for, not when it was declined); when a dropped
   title is an exact target (a Field CTO posted this week at a company the log holds), grep the
   evidence file for it and put it in front of the owner with the log's note rather than dropping
   it. A one-letter first line on a card is the company's initial where a logo is missing; the
   parser skips it.

## MyGreenhouse (`greenhouse`, the default)

It needs the owner's signed-in session, so Chrome reads it and the code filters. For each query in
`targets.yaml`, open `https://my.greenhouse.io/jobs/search?query=<query>` and run
`flows/browser/mygreenhouse-cards.js` (`employmentcrew scouts batch greenhouse` writes both). Each listing is a
link under `/jobs/<board>/<id>`. The list loads more as its own scroll container scrolls, not the
window: the script scrolls every element whose `overflowY` is `auto` or `scroll` to its bottom,
waits two seconds, and repeats until the card count holds for three rounds or fifteen rounds pass
(scrolling the window alone stops at 12; the container gives 190 to 320 a query; 19 queries gave
2,519 distinct cards on 2026-10-27). The card's
`innerText` is kept with its newlines: title, company, work type, places, salary, then
"Posted · 2 weeks ago • Applied · Last week". The first script result says `signedIn`; if a
sign-in page shows instead, stop and ask the owner to sign in. Then `scouts gate greenhouse`, `dump.js`,
`get_page_text`, and `employmentcrew scouts filter mygreenhouse <file> --gated '<counts>'`. The Alerts page (`/jobs/alerts`) lists alert
definitions, not cards, so there is nothing to read there; the searches cover the alerts' queries.

## A job board's API (`scout <ats> <slug>`)

`employmentcrew scouts greenhouse <board>`, `lever <company>`, `ashby <org>`, `smartrecruiters <company id>`,
`workable <account>` or `workday <tenant>.wd<N>/<site>` reads that company's public board. Workday
searches each query in `targets.yaml`; the others list every posting. A `companies:` entry written
`<ats>:<slug>` runs the same way.

Two large employers run their own search: `employmentcrew scouts amazon [<business category>]` searches
amazon.jobs (AWS by default), and `employmentcrew scouts oracle [<host>/<site>]` searches an Oracle Recruiting
Cloud site (Oracle's own careers site by default; other companies on Oracle's ATS are detected from
their careers page). Both search each query. `employmentcrew scouts eightfold <host>/<domain>[/pcsx]` searches a
company's Eightfold site, ten postings a page, US only: a site at
`https://careers.acme.com/careers` is `careers.acme.com/acme.com`; an instance that answers only on
the PCSX search path (one large tenant's, since it moved to Eightfold in 2026) takes `/pcsx`, as
`careers.acme.com/acme.com/pcsx`. `employmentcrew scouts apple [<location slug>]` searches
jobs.apple.com (`united-states-USA` by default) by reading the search page, which embeds the
results as hydration data; the JSON API behind it wants a session cookie and a CSRF token. A company
on a plain Greenhouse board is `greenhouse:<slug>`, and one on Workday
`workday:<tenant>.wd<N>/<site>` (`workday:acme.wd5/AcmeExternalCareerSite`).

A board that lists only some of a posting's places ("2 Locations" on Workday, "+ 5 more" on
MyGreenhouse, "Hybrid" on Greenhouse) is read in full before the location rule runs: the scout
reads the posting's detail, or the board's offices.

## Cross-company sources (`scout hn`, `scout himalayas`)

`employmentcrew scouts hn` reads the newest Hacker News "Who is hiring?" thread through the Algolia API, one
posting per top-level comment. The company, places and salary come from its first line
(`Company | Role | Location | Salary`); the title joins the role fields of that line with the short
role lines in the body (up to ten), so a comment headed "Multiple Engineering Roles" still names
its roles. A comment can hold several roles, so score the one the title matched.
`employmentcrew scouts himalayas` searches each query on Himalayas' public API; every listing there is remote.

## A company the crew doesn't know yet

The owner names a company, in the survey or as `/employ <company URL>`, and
`<ws>/state/companies.yaml` has no entry for it. A new ATS's mechanics become the crew's; the company,
the choice and what it finds stay the owner's.

1. Find and read its board: `employmentcrew scouts company <url>` (below). When it finds a board, the board's
   ATS is one the scouts already read, and the result names it (`ashby:acme`).
2. Add it to the owner's `<ws>/state/companies.yaml`: an entry under `companies:` (`name`, `board`,
   `tags` from the existing tags, `added: <date>`), with a dated comment for anything the board
   needed. A board on an ATS the scouts don't read yet, or one
   read only in Chrome, needs a reader in `sources.py` or a recipe and script in
   `flows/browser/` with a test from a synthetic response in the recorded shape (made-up
   companies, titles, places and pay; never a recorded posting); write it, test it, and say so.
   `uv run python -m unittest discover -s tests` must pass. Then the crew change is proposed or
   pushed as `SKILL.md` says for crew changes.
3. Add it to the owner's selection: `employmentcrew scouts select --add <name>`.
4. Its postings go through the filter like any other run, and land in the owner's evidence.

## A company URL (the argument, or a `companies:` entry)

`employmentcrew scouts company <url>` finds the careers page from a homepage or careers URL (the URL itself, its
careers-like links, then `/careers` and `/jobs`), detects the board from the page, and reads it. A
page that loads its board by script names none, so a board named after the domain is tried on
Greenhouse, Lever and Ashby, and the result says `"found": "name"`; tell the owner the match was by
name. With no board, it prints `{"careers_url": ..., "board": null}`: open that URL in Chrome, read
it with `get_page_text`, write each listing as a JSON line `{"title", "url", "company",
"locations"}` and pipe them to `employmentcrew scouts filter careers-<company>`. When the page lists more than a
screen of postings, collect them in the page the way the recipe above does (a script adapted from
`flows/browser/google-cards.js` to the page's own markup, then `dump.js`) and filter from the saved
file.

## Alert mail in batches

A LinkedIn digest runs about 108 KB of plain text, and four scouts reading alerts on 2026-11-03 ran
out of context ("Autocompact is thrashing") before filing anything. Every alert source below reads
its mail this way:

1. List ids only: `search_threads` with `view: THREAD_VIEW_IDS_ONLY`. Never list with message
   bodies.
2. Read one message at a time with `get_message` (`PLAIN_TEXT`). Trim the body to the job blocks
   before writing it to the scratch file: drop the header, the footer and the "jobs you may be
   interested in" tail, and strip each link's query string (`/jobs/view/<id>/` is all the filter
   reads).
3. Run the filter after each message, or after at most 6. It merges by message id, so a scout that
   dies midway leaves its filed messages filed, and the next copy starts at the first id not in the
   day's `*-mail.jsonl`.
4. Grep `facts/facts.yaml` and `applications/log.json` for the companies and ids in hand; never Read
   either whole.
5. A backlog of more than about 12 digests splits across copies (see Roles), each given its own list
   of ids.

## LinkedIn job alerts (`scout linkedin`, from Gmail)

LinkedIn restricts accounts for automated job search, so the crew never searches linkedin.com. The
owner saves searches on LinkedIn with daily email alerts (one per query worth it; the filter does the
narrowing), and the scout reads that mail. Added 2026-10-27.

1. Search Gmail: `from:jobalerts-noreply@linkedin.com after:<gmail_after>`, where `gmail_after` is
   what `employmentcrew scouts last linkedin --ws <ws>` prints: an hour before the newest alert the
   last run read (from `state/scout-runs.yaml`, or that day's evidence when the file has no run
   yet). None printed: `newer_than:14d`.
   No alert mail at all means the owner's searches aren't set to email; say so and move on.
2. `get_message` each with `messageFormat: PLAIN_TEXT`, and write one JSON line per message,
   `{"id", "date", "subject", "body"}` (the `plaintext_body`), to a scratch file with a quoted
   heredoc. A result Claude Code saved to a `.json` file needs no retyping: pass that file instead.
   Never write under `evidence/` by hand: the filter files the messages it read in
   `<ws>/evidence/<run day>/linkedin-mail.jsonl`, merged by message id, and the parsed cards in
   `linkedin.jsonl` beside it, a pass at a time (2026-10-30: mail appended by hand landed in the
   day before's folder).
3. `employmentcrew scouts filter linkedin <file> --ws <ws>`. Every job links to `/jobs/view/<id>`,
   and the reader takes the lines around each link as title, company and place; the posting's URL is
   `https://www.linkedin.com/jobs/view/<id>/`. Kept postings carry `easy-apply` where the alert says
   so, and `also <source>` when another source's evidence from the last 30 days, or the company's own
   board (the one `state/companies.yaml` gives, or one named after the company on Greenhouse, Lever or Ashby), lists the same
   company and title; otherwise `linkedin-only`. Score an `also` posting from its own board's page.
4. A `linkedin-only` posting is scored from the alert's lines alone, and the scorer says so; nobody
   opens it on LinkedIn until the owner picks it, and then Tailor opens that one page.
5. The alert fixtures are synthetic: no recorded mail stays in the crew. When LinkedIn changes its
   layout, copy the new mail's shape into a fixture with made-up jobs, and fix the reader against it.
   `tests/fixtures/scouts/linkedin-alert-2026-10-29.txt` has the plain-text shape seen 2026-10-29; the
   other one stays for the markdown layout a converted HTML alert would have. Markers such as
   "Top applicant", "Fast growing" and "Apply with resume & profile" are dropped before the title,
   company and place are read.

The Correspondent archives an alert once its id is in a `linkedin-mail.jsonl` (Inbox, step 5).

## Indeed mail (`scout indeed`, from Gmail)

Indeed's match mail, never indeed.com. Added 2026-10-29.

1. Search Gmail: `from:donotreply@match.indeed.com after:<gmail_after>`, from
   `employmentcrew scouts last indeed --ws <ws>` (none printed: `newer_than:14d`).
2. Each message is one of two templates; save both the same way, one JSON line per message to a
   scratch file; the filter files them in `<ws>/evidence/<run day>/indeed-mail.jsonl`.
   - **Job match**: one job, subject "<Title> @ <Company>". The plain text holds a "Hi <NAME>" note,
     then the title, company, place and "Salary: ...", then "Benefits:", then "View job", "Apply
     now" and "more jobs like this? No / Maybe / Yes" links (the HTML calls the No link "This is a
     bad match"; never follow it). The description preview is only in the HTML part, so fetch it
     with `messageFormat: FULL_CONTENT` and save `{"id", "date", "subject", "body", "html"}`. That
     result usually exceeds 50 KB, so Claude Code saves it to a `.json` file: pass that file to
     the filter as it is.
   - **Digest**: subject "<Title> at <Company> in <Place> and N more new jobs". `PLAIN_TEXT` is
     enough: each job is a block (title, "Company - Place", pay, markers, a one-line snippet ending
     in "…") followed by its link on a line of its own.
3. `employmentcrew scouts filter indeed <file>... --ws <ws>`. A job match's links go through
   cts.indeed.com, whose path is gzipped JSON naming the real target; the reader decodes it to the
   job key and writes the posting as `https://www.indeed.com/viewjob?jk=<key>`. A digest's links
   are sponsored-ad redirects with no job key, so they stay whole and the id is the link's `jrtk`
   tail. Each posting's `summary` is what the mail says of the job (the preview, or the snippet):
   score from it and say so; open the posting only when the owner picks it. Pay keeps the mail's
   "a year" or "an hour", so an hourly rate is never dropped by `min_salary`.

## Glassdoor mail (`scout glassdoor-alerts`, from Gmail)

Glassdoor's mail, beside the `glassdoor` board read in Chrome. Added 2026-10-29.

1. Search Gmail: `from:(noreply@glassdoor.com OR info@glassdoor.com) -subject:welcome after:<gmail_after>`
   (`employmentcrew scouts last glassdoor-alerts --ws <ws>`; none printed: `newer_than:14d`), and save each
   message's `PLAIN_TEXT` to a scratch file; the filter files them in
   `<ws>/evidence/<run day>/glassdoor-alerts-mail.jsonl`.
2. Gmail writes each job card as one markdown link whose label is the card's cells
   (`[| || Acme || Chief Technology Officer || Springfield, IL || $180K – $240K/yr || 84% ... |](url)`),
   its url carrying `jobListingId`. Four templates; the last two are plain text:
   - **Job matches** ("Now hiring: <Title> at <Company>"): one card, then "Review N new matches",
     a link to the rest that the mail does not list.
   - **Job activity** ("<Company> and <Company>: Apply Now"): jobs the owner recently viewed, the
     company cell ending in its rating ("3.9 ★"); kept postings are flagged `viewed`. Its community
     posts have no jobListingId and are skipped.
   - **Jobs for you** ("<Title> role at <Company>: you would be a great fit!", since 2026-11):
     plain text, no markdown. Each card is one line `<label>: <url>`, its cells run together with
     no separator (`Globex 3.7 ★Senior Solution Engineer (Expansion)Springfield, IL$164K - $210K
     (Employer est.)`), the url still carrying `jobListingId`. The filter peels badges ("Easy
     Apply", "5d"), pay and place from the right, then cuts the company at its rating, at a name
     the intro lists ("See the latest roles at A, B and more"), or at the first lower-to-upper
     join. A "5d" sets the posting's date. Check an unrated company that is itself camel-cased
     ("InGen") against the title before trusting the split.
   - **superMatch** (info@glassdoor.com, "<NAME>, your top job matches are in", "You're an 84%
     match for <Company>", since 2026-11): one cell a line (company, title, place, pay, score,
     rating) above the card's link in angle brackets, then "Review N new matches", which the
     filter returns as a `more` note like a Job matches mail. Before 2026-11-03 these read 0 cards.
   - Some markdown cards put the title first and "Company - Place" second
     (`| Distinguished Widget Engineer |Initrode Credit - Capital City, CA|`); the filter
     splits them, which swapped company and title before 2026-11-03.
3. `employmentcrew scouts filter glassdoor-alerts <file> --ws <ws>`. Each card becomes
   `https://www.glassdoor.com/job-listing/j?jl=<id>`. A match mail's other matches come back as a
   note, `{"more": [{"count", "listed", "companies", "url"}]}`: open that matches page in Chrome
   (signed in; stop if it asks for a sign-in), read its cards with the Glassdoor recipe, and
   `filter glassdoor` them. That page often raises a Cloudflare check first: see "Bot checks"
   below; never click it.

Postings from Indeed and Glassdoor mail are leads, like those from the boards: "Trace and save
each pick" traces each to the employer's own posting before tailoring, and the crew applies there. The Correspondent archives
a mail once its id is in that day's `indeed-mail.jsonl` or `glassdoor-alerts-mail.jsonl` (Inbox,
step 5).

## Google Careers (`scout google`, in Chrome)

Google's `robots.txt` disallows its job search to programs, so the scout reads it in Chrome at a
person's pace, one page per query, with the recipe above. For each query, open
`https://www.google.com/about/careers/applications/jobs/results?q=<query>&location=United%20States`,
wait for the list, and run `flows/browser/google-cards.js`, which writes posting objects
(`{"title", "company", "source", "url", "locations"}`) to `sessionStorage.__cards`. The tool blocks
a result holding a query string, so the script strips `?…` from each URL; it also keeps only
place-shaped lines, since a card's text after "place" runs on into the qualification bullets. Then
`scouts gate google`, `dump.js` (Trusted Types: no `innerHTML` on this origin), `get_page_text`, and
`employmentcrew scouts filter google <file> --gated '<counts>'`. A card shows two places and "+ N more"; for a kept posting
flagged `location`, open its URL and read the full list from "preferred working location from the
following:", then judge the location again. Don't page past the first results page (`page=` is
disallowed too); narrow the query instead. A page returns 20 cards; 19 queries gave 246 distinct
postings on 2026-10-24, none at the target level.

## Meta Careers (`scout meta`, in Chrome)

Meta's `robots.txt` forbids automated collection, so, like Google, the scout reads it in Chrome at
a person's pace with the recipe above: for each query open
`https://www.metacareers.com/jobsearch/?q=<query>`, wait, run `flows/browser/meta-cards.js` (posting
objects with `"source": "meta"` to `sessionStorage.__cards`), then `scouts gate meta`, `dump.js`, `get_page_text` and
`employmentcrew scouts filter meta <file> --gated '<counts>'`. A card is a link to `/profile/job_details/<id>` (title, then
the places one per line with a "⋅" between, then team tags); the page shows ten of its "N Items"
at a time ("Page 1 of 15") and the script clicks the next-page control (its aria-label says "Button
to select next week") until the last page or 15 pages, collecting each. Meta's search is loose (142
items for "head of solutions engineering"), so the filter does the work; three queries per batch. The tool blocks a result
holding a query string, so the script returns none (first run 2026-10-26: 19 queries, six per
batch). The count line carries `said`, the page's own "N Items": 0 cards with `said: 0` is an empty
query (five of the owner's were, 2026-10-28); 0 cards with `said` above 0 means the markup changed:
read the DOM and fix the selector in the script, not in the conversation.

## HiringCafe (`scout hiringcafe`, in Chrome)

HiringCafe gathers postings from employers' own career pages. Cloudflare refuses programs and the
results come rendered with the page, so the scout reads it in the owner's Chrome, signed in (stop
and ask them to sign in if the page asks): `employmentcrew scouts batch hiringcafe --tab <id> --fresh`
opens `https://hiringcafe.com/classic?searchState={"searchQuery":"<query>"}` for each query, waits,
and runs `flows/browser/hiringcafe-cards.js`, which reads the 40 cards of each page, clicks the
numbered page links itself (up to 5 pages) and stores posting objects with `"source": "hiringcafe"`;
then `scouts gate hiringcafe`, `dump.js`, `get_page_text` and `employmentcrew scouts filter hiringcafe <file> --gated '<counts>'` (step 2 above). The list
fills in over 6-12 s (10, 17, then 40 cards on 2026-10-29), so the script waits for the count to hold. Its
page-link clicks sometimes reload the page, and the tool then reports "Inspected target navigated" with
nothing stored. Without the gate, `get_page_text`'s 50k inline cap cut a full dump (2026-11-03);
the gate (2026-11-04) is the first route. The route that also worked (2026-11-03): navigate to the classic
view one page at a time (`https://hiringcafe.com/classic?searchState=<encoded>&page=<N>`), read its
25 cards with the cards script, write that slice to `<ws>/evidence/<date>/hiringcafe-<query>-<N>.jsonl`,
and run `employmentcrew scouts filter hiringcafe <those files> --ws <ws>`. Failing that, read page 0
of each query only (one `navigate` to the catalog's `&page=0` URL with `+`
for spaces, one script run with the click loop removed) and take `said` as what the query left unread. A card
gives the title, places, pay, work type, the posting's age (turned into a date, so `stale` works)
and "<Company>: <what it does>", which is what the scorer reads for the tech-enterprise knockout.
The account's own filters (location) apply to every search. Its "N jobs" headline can count more
than it shows (149 against 129 cards, 2026-10-28); `said` beside `cards` shows the gap.

## Glassdoor (`scout glassdoor`, in Chrome)

Glassdoor needs no sign-in, but Cloudflare refuses programs, so the scout reads it in Chrome:
`employmentcrew scouts batch glassdoor --tab <id> --fresh` opens
`https://www.glassdoor.com/Job/jobs.htm?sc.keyword=<query>&locT=N&locId=1` (the United States),
waits, and runs `flows/browser/glassdoor-cards.js`; then `scouts gate glassdoor`, `dump.js`,
`get_page_text` and `employmentcrew scouts filter glassdoor <file> --gated '<counts>'` (step 2 above). The page shows 30 cards and a "Show more
jobs" button; `robots.txt` forbids the paged result URLs, so the script clicks the button in place
at a person's pace, up to 6 times (210 cards), and closes the "Create job alert" dialog it can open
without filling it. A card (`li[data-jobid]`) gives the employer, title, one place and pay, but no
posting age, so `stale` never fires. Its search ranks loosely ("vp sales ai": 177 cards, 2 kept,
2026-10-28), so the filter does the work. If the page asks for a sign-in, stop; never make an account. A Cloudflare "Just a moment..." /
"Humans only" page that stays through 30 s (2026-10-29) is a bot check: never try to pass it; stop
and hand it to the owner as "Bot checks" below says, or report Glassdoor as blocked.

Postings from HiringCafe and Glassdoor are leads: their URLs are the aggregator's. Before tailoring,
"Trace and save each pick" traces each to the employer's own posting, and the crew applies there.

## Bot checks

A Cloudflare "Verify you are human" box (or "Just a moment...") on a link the scout opens is never
clicked by the scout; passing a CAPTCHA is the owner's. Glassdoor's alert link "Review N new
matches" raised one on 2026-10-29. Stop and return the link as a question: the Lead asks the owner
to open the same link in their own Chrome, pass the check, and say when it loads. Then the scout
opens the link again in a new tab of its own tab group; it usually loads, because the clearance
cookie carries over to the owner's other tabs. Use the link from the mail itself: it carries a
sign-in token, and the copy saved in the evidence file may have lost it, so a reopened saved link
can land on a sign-in page instead. A check that returns after the owner passed it is reported as
blocked, not retried.

The owner may have walked away from a long run, so the Lead sends a `PushNotification` the moment a
scout returns a check or a sign-in, before asking: one line naming the board, the query it stopped at,
and what to do ("HiringCafe: Cloudflare check at query 2 of 12. Pass it in Chrome, then reply.").
One push per check; none for progress or results (owner, 2026-11-03).
