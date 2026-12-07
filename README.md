# employmentcrew

A job-search crew, run as `/employ` from a Claude Code session. It scouts job boards and scores each posting against
the owner's fact bank. For the ones worth it, it tailors a resume and cover letter that pass an ATS check and prepares
the application for the owner's approval. Along the way it keeps the inbox, the outreach and the LinkedIn profile in
step. It's built on [crewkit](https://github.com/deliciousmonster/crewkit), which installs and upgrades it and
supplies its renderer, its guard and its workspace layout.

## Quickstart

Once crewkit is installed (one `curl`, then `crewkit` in your agent, as its
[Quickstart](https://github.com/deliciousmonster/crewkit#quickstart) says), type this in Claude Code:

```
/crewkit install deliciousmonster/employmentcrew
```

crewkit clones the crew at its newest release and shows you everything it would add to your agent. It installs
only on your yes. The tests run first. Restart Claude Code, then run `/employ <folder>` with the folder that
holds your resume, and the crew onboards from it. If you'd rather skip crewkit, install from a clone:

```sh
git clone https://github.com/deliciousmonster/employmentcrew && cd employmentcrew
uv run --project . employmentcrew install     # prints the prerequisite check and the crew path
```

Then restart Claude Code and run `/employ <folder>`. `uv run --project . employmentcrew uninstall` removes only
what the install made.

It needs macOS or Linux, with git and [uv](https://docs.astral.sh/uv/). Poppler (`brew install poppler`) runs the
ATS check and Chrome builds the PDF. Since the Claude in Chrome extension drives LinkedIn and Greenhouse, those flows
need Claude Code. On Codex, Cursor, opencode or Gemini CLI the crew installs without them, with its guard advisory
(crewkit's [Agents](https://github.com/deliciousmonster/crewkit#agents)).

## Usage

`/employ <folder>` starts or resumes the search kept in that folder. After it, a word picks the flow:

| You type | What runs |
|---|---|
| `/employ` | The quiet check: new mail and boards due, then a scout of the sources and companies saved in `targets.yaml` |
| `/employ <posting URL>` | Trace the posting to the employer's own, tailor a resume and letter, prepare the application |
| `/employ <company URL>` | Find the company's job board and scout it |
| `/employ scout <source>` | One source: `hn`, `himalayas`, `amazon`, `oracle`, `apple`, `eightfold <host>/<domain>`, `google` or `meta` in Chrome |
| `/employ inbox` | Confirm submissions, file replies, draft the answers that need one |
| `/employ resume <title>` | A base resume for a job title |
| `/employ record` | Gather every telling of the career into the record, then regenerate LinkedIn and the resumes |
| `/employ linkedin` | The live profile against the record, and the edits the owner approves |
| `/employ outreach [<company>]` | The people at an applied-to company who share the owner's history, and a draft to the one picked |
| `/employ interview` | Rounds of questions for what the fact bank is missing |
| `/employ pangram <file>` | A document against Pangram's AI-text detector |
| `/employ status` | Where the search stands |

Nothing is sent or submitted without the owner's word. Mail is drafted and never sent, and an application
stops before Submit. An owner who doesn't use a terminal works from a page on their own machine instead:

```sh
employmentcrew console --ws <their folder> --name <their name> --open
```

It lists the questions the crew has left for them, one form each, beside where the search stands, their
applications, and their targets and company boards. Each answer is saved in their own words at once. **Connect
email** lets the crew read their job mail over IMAP. Their Gmail app password goes to the Mac's Keychain and nowhere
else, so neither the agent nor any file in the workspace ever holds it. One console on port 3000 serves every
workspace added this way, on 127.0.0.1 only. crewkit's
[docs/console.md](https://github.com/deliciousmonster/crewkit/blob/main/docs/console.md) has the design, and
`src/employmentcrew/config/ui.yaml` says what this crew shows.

## How it works

Whichever session runs `/employ` is the Lead, and it asks the owner every question itself while it spawns a
subagent per role for the rest (Scout, Tailor, Applicant, Correspondent, Profile Editor, Reviewer, Outreach, Writer,
Alerts), so the pages and mail a role reads stay out of the Lead's context. Each role holds only the tools its capabilities bind, and
crewkit's guard hook checks every call against `.claude/roles.json`. On top of that, this crew's own checks refuse to
send mail, to let a subagent record an SDLC approval, or to upload a resume without a passing ATS check.

Everything starts from `crew.spec.yaml`. `crewkit spec generate .` writes the config, `main.py`, the guard entry,
the `[tool.crewkit]` tables and the contract test from it. Then `employmentcrew render` writes the role briefs,
agents and policy. Two runtimes read the same `agents.yaml`, `tasks.yaml` and `knowledge/`:

- **Claude Code, on your subscription.** `/employ` runs each task through the flow that names it and drives your
  signed-in Chrome for LinkedIn and Greenhouse, and
  for application forms. Tasks marked `runtime: claude_code` (anything
  needing your Chrome or your approval) run only here.
- **CrewAI, headless.** `run_crew` builds the crew from `config/` (the `run` extra: `uv run --extra run ...`) and
  bills the backend `CREW_LLM_BACKEND` picks. Inputs are `workspace posting_url folder resumes_dir`, `-` for one a
  run doesn't use, then the tasks; `tailor_resume` retries until the ATS check passes:

  ```sh
  CREW_LLM_BACKEND=plan uv run --extra run dry_run <ws> - "<ws>/applications/2026-10-16 Acme - Field CTO" - tailor_resume
  ```

The Lead runs at `deep` (Opus), as do the Tailor and the Writer. Alerts runs at `light` (Haiku), and the rest at
`standard` (Sonnet).
`crewkit model show <clone>` lists them, and crewkit's
[docs/models.md](https://github.com/deliciousmonster/crewkit/blob/main/docs/models.md) says how to move one and who
pays. In the repository:

```
crew.spec.yaml        the one source; edit it, then `crewkit spec generate .`
knowledge/            what the crew knows, read by both runtimes: voice.md (the employment voice and its checklist),
                      catalog.yaml (every board and source the scouts can read)
skills/employ/        the Claude Code runtime: SKILL.md, rules.md, flows/, the rendered roles/
src/employmentcrew/
  main.py guard.py    generated: the console script and the PreToolUse hook
  render.py           `employmentcrew render [--check]`: the agents and .claude/roles.json
  run.py crew.py      the headless CrewAI run
  brief.py            a task's brief for a subagent, from tasks.yaml
  config/             generated from the spec: agents, tasks, crew, models, tools, layout, ui
  tools/              the job search's own code: the record, the scouts, the ATS check and PDF build, the inbox
                      matcher, the tracker, outreach, the Pangram check's offline half
templates/workspace/  what a new owner's folder starts with
interviews/           the onboarding interview
docs/                 sources.md: what the scouts read and what was left out
tests/                unittest; tests/fixtures/workdir is a fictional owner's folder
```

## Workspace

Everything about the person the crew works for (the owner) lives in their own folder, never in this repository, so
several people can each run the crew from their own. In that folder, `AGENTS.md` maps crewkit's `state/`,
`journal/`, `evidence/`, `knowledge/`, `archive/` and `sdlc/` beside the search's own `facts/`, `record/`,
`profile/`, `resumes/`, `letters/`, `voice/`, `interviews/`, `applications/` and `context/`. Its layout is
`src/employmentcrew/config/layout.yaml`, read over crewkit's
[standard](https://github.com/deliciousmonster/crewkit/blob/main/docs/standard.md).

A folder without a fact bank is started from `templates/workspace/` and onboarded from the resume it holds. Its
interview (`interviews/onboard.yaml`) drafts the fact bank from the resume and asks what only the owner can say. Then
it drafts the base resume and the voice, each confirmed in turn. Last, it files the starting resume under `context/`. Its
answers stay in `state/onboard.yaml`, with each answer's provenance and each model draft beside them, so the same
resume and the same recorded answers onboard a fresh folder to exactly the same bytes every time.

Nothing in the folder is orphaned. For the derived files (the map, `applications/status.md`,
`profile/linkedin.md` and the base resumes) the layout names the function that computes each, and for every other
file, the flow that writes it.

```sh
employmentcrew workspace verify <folder>     # rebuild twice in scratch; passes when nothing moves
employmentcrew workspace apply <folder>      # refresh the derived files in place
employmentcrew workspace upgrade <folder>    # bring a folder an older release built up to this one
employmentcrew sdlc --ws <folder> status     # where the search's own project stands
```

## Development

```sh
uv run python -m unittest discover -s tests   # builds and checks the fixture workspace's base resume too
uv run crewkit spec generate . --check        # the generated files match crew.spec.yaml
uv run employmentcrew render --check          # the rendered files match config/
uv run employmentcrew lint                    # config/, the flows' tools and crewkit's standard
```

Build and check a resume by hand, which is the quickest way to see what the Tailor's ATS gate sees:

```sh
uv run python src/employmentcrew/tools/build_resume.py <ws>/resumes/base/field-cto.md -o /tmp/resume.pdf
uv run python src/employmentcrew/tools/ats_check.py /tmp/resume.pdf <ws>/resumes/base/field-cto.md
```

In `pyproject.toml`, `[tool.uv.sources]` pins crewkit to a release tag. A release moves the pin if it needs to,
runs `uv lock` and the tests, bumps `version`, adds its `CHANGELOG.md` entry and is tagged `vX.Y.Z`. Pushes go through
`scripts/push.sh`, which acts as the repository's owner whatever `gh` account is active, and checks the remote first.

So no owner's name, employer or path reaches a commit, `tests/test_private_terms.py` runs crewkit's denylist over the
tracked files ([docs/private-terms.md](https://github.com/deliciousmonster/crewkit/blob/main/docs/private-terms.md)).
`.crewkit-allow` names the vendor addresses its structural check may pass. I'd read
[docs/sources.md](docs/sources.md) before adding a source, since it says how each is tested and which were left out.

## License

MIT; see `LICENSE`. It covers the crew's code and docs, never an owner's folder.
