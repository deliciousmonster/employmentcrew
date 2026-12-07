# Scout sources

What the scouts read, how each source is tested, and the sources left out.

`knowledge/catalog.yaml` is the crew's list of what it can read: per-ATS
mechanics and the cross-company and Chrome sources with their recipes. Companies, with their boards
and tags, are each owner's, in `<ws>/state/companies.yaml`; a company added during someone's run goes
there with its `added:` date. `tests/test_catalog.py` checks every Chrome recipe names a script that
exists and that the crew's file names no company. Owners' choices never go in it.

Each source in `src/employmentcrew/tools/scouts/sources.py` is a public, unauthenticated JSON endpoint,
read with urllib under the User-Agent `employmentcrew-scout/0.1`. Its test reads a synthetic response in the
shape recorded on 2026-10-17, under `tests/fixtures/scouts/`, with made-up companies, titles, places
and pay; when a test fails after the API changes shape, copy the new shape into the fixture, never a
recorded posting. `EMPLOYMENTCREW_LIVE=1` runs the live smoke test against Hacker News and
`https://ramp.com`.

amazon (amazon.jobs `search.json`) and oracle (Oracle Recruiting Cloud's `recruitingCEJobRequisitions`
REST finder) are public JSON endpoints too, though each serves one employer (or one Oracle-hosted
company). Google Careers is read in Chrome, not from code: its `robots.txt` disallows
`/about/careers/applications/jobs/results` and paging, and it has no public API.

Sources considered and left out, as of 2026-10-17:

- LinkedIn: never as a job source. It restricts accounts for automated reading. Outreach reads
  people pages at the companies applied to, inside a page budget (owner, 2026-11-09; `flows/outreach.md`).
- Remotive: its `robots.txt` disallows `/api/*`, and the public feed held 13 postings.
- RemoteOK: a public API that asks for a link back; left out because its listings are mostly
  developer roles. It can be added as one more adapter.
- Indeed, Glassdoor, ZipRecruiter, Wellfound, Built In, Work at a Startup: no public JSON API;
  reading them means scraping pages or signing in.
- USAJobs, Adzuna: need an API key per user.
- Lever's EU host (`api.eu.lever.co`) is not read; an EU board is detected as `lever:<slug>` and the
  US endpoint returns 404 for it.
