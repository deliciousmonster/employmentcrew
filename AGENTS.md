# employmentcrew: agent brief

## What this is

A job-search crew that runs as the `/employ` skill in Claude Code, built on crewkit. `README.md` says what it does
and how; everything about the person it works for (the owner) lives in their own folder, never in this clone.

## Install

If the user opened Claude Code in this clone, or pointed you at it, and asks you to "install the skill" (or anything
like it), do exactly this.

1. Run, from this folder:

   ```bash
   uv run --project . employmentcrew install
   ```

   It checks prerequisites, writes `~/.config/employmentcrew/crew-path`, and links `skills/employ` into
   `~/.claude/skills/employ`. Running it again changes nothing. For one project only:
   `uv run --project . employmentcrew install --scope project --target <dir>`.
2. Report the doctor output it prints as it is. `[warn]` lines are optional pieces (poppler for the ATS check,
   Chrome for the PDF build, `gh`); say which flows each one affects. A `[FAIL]` line is a hard miss: stop and tell
   the user what to install. The `[note]` line about the Claude in Chrome extension is theirs to check: Chrome must be
   running with the extension signed in to the same claude.ai account.
3. Tell the user to restart Claude Code (or open a new session) so the skill loads, then start with
   `/employ <folder>`, where `<folder>` holds their resume.

If `uv run` fails fetching `crewkit`, check the network and that `https://github.com/deliciousmonster/crewkit` is
reachable; both repositories are public. Don't work around a failed fetch. Remove the install with
`uv run --project . employmentcrew uninstall`.

## Layout

- `crew.spec.yaml`: the one source. `src/employmentcrew/config/`, `main.py`, `guard.py`, the `[tool.crewkit]`
  tables and `tests/test_contract.py` are generated from it; edit the spec, then `uv run crewkit spec generate .`.
- `skills/employ/`: the Lead's rules (`SKILL.md`, `rules.md`) and one file per flow; `roles/` and the crewkit block in
  `rules.md` are rendered.
- `src/employmentcrew/tools/`: the job search's own code; `render.py` writes `.claude/agents/` and
  `.claude/roles.json`.
- `knowledge/`: the voice and the catalog of sources, read by both runtimes.
- `templates/workspace/` and `interviews/`: a new owner's folder and its onboarding interview.
- `tests/`: unittest; `tests/fixtures/workdir` is a fictional owner's folder.

## Rules for working here

- Never write owner data (names, resumes, facts, postings, paths) into this repository; `tests/test_private_terms.py`
  checks.
- Changes are proposed to the user as a diff. Don't commit or push them; a maintainer releases through
  `scripts/push.sh`.
- After a change to the spec, run `uv run crewkit spec generate .`; after a change to config, `uv run employmentcrew
  render`. Then run `uv run python -m unittest discover -s tests` and `uv run employmentcrew lint`.
- A source the scouts read is a public, unauthenticated endpoint with a recorded-shape test
  ([docs/sources.md](docs/sources.md)).
