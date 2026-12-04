# employmentcrew: agent brief

This repository is a job-search crew that runs as the `/employ` skill in Claude Code. If the user
opened Claude Code in this clone, or pointed you at it, and asks you to "install the skill" (or
anything like it), do exactly this.

## Install

1. Run, from this folder:

   ```bash
   uv run --project . employmentcrew install
   ```

   It checks prerequisites, writes `~/.config/employmentcrew/crew-path`, and symlinks
   `skills/employ` into `~/.claude/skills/employ`. Running it again changes nothing. For one
   project only: `uv run --project . employmentcrew install --scope project --target <dir>`.
2. Report the doctor output it prints to the user as it is. `[warn]` lines are optional pieces (poppler
   for the ATS check, Chrome for the PDF build, `gh`); say which flows each one affects. A `[FAIL]`
   line is a hard miss: stop and tell the user what to install. The `[note]` line about the Claude in
   Chrome extension is theirs to check: Chrome must be running with the extension signed in to the
   same claude.ai account.
3. Tell the user to restart Claude Code (or open a new session) so the skill loads. Then they start
   with `/employ <folder>`, where `<folder>` holds their resume; the crew keeps everything about
   them in that folder, in a standard layout mapped by the `AGENTS.md` it writes there, never in
   this clone. Later, `/employ <company URL>`
   scouts one company's job board and `/employ scout hn` reads Hacker News "Who is hiring?".

If `uv run` fails fetching `crewkit`, check the network and that
`https://github.com/deliciousmonster/crewkit` is reachable; both repositories are public. Do not
work around a failed fetch.

Remove it with `uv run --project . employmentcrew uninstall`.

## Rules for working in this clone

- Never write owner data (names, resumes, facts, postings) into this repository.
- Changes to the crew are proposed to the user as a diff. Do not commit or push them.
- Tests: `uv run python -m unittest discover -s tests`.
