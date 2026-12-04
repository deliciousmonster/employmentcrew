# Maintaining employmentcrew

For the maintainer (deliciousmonster) only. Nothing here is needed to install or use the crew, and
the shipped skill does not mention it.

## Pushing

- Push with `scripts/push.sh`, never a bare `git push`. It takes deliciousmonster's token for that
  one command and checks the account, that `origin` is
  `https://github.com/deliciousmonster/employmentcrew.git`, and that the repository is public or private. It
  refuses to run when `gh` has no login for deliciousmonster.
- The machine's active `gh` login may be another persona (helpfulsoftwarecrew), which is why the
  script exists.
- Commits use the author
  `helpfulsoftwarecrew <328022287+helpfulsoftwarecrew@users.noreply.github.com>`, set per command
  with `-c user.name= -c user.email=`, with no Co-Authored-By line or session trailer. That is the
  author only; the push still acts as deliciousmonster through `scripts/push.sh`. Never add another
  remote. The repository is public (owner, 2026-12-04).

## Crew changes

A change to the crew itself (skill, flows, config, tools, templates) that is tested and working is
committed and pushed with `scripts/push.sh` the same turn, no approval needed. Tested means
`uv run python -m unittest discover -s tests` passes; it builds and checks the fixture workspace's
base resume under `tests/fixtures/`. A failure stops the push. This covers the crew's own repository
only, never an outward act such as a LinkedIn edit or an application, which still need the owner's
approval.

## Releases

crewkit is pinned in `pyproject.toml` under `[tool.uv.sources]` to a git tag of
`deliciousmonster/crewkit`. Bump the tag, run `uv lock`, run the tests, then push.

## Scout sources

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
