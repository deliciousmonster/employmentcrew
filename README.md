# employmentcrew

A job-search crew, run as `/employ` from a Claude Code session. It scouts job boards, scores each posting against
the owner's fact bank, tailors a resume and cover letter that pass an ATS check, prepares the application for the
owner's approval, and keeps the inbox, the outreach and the LinkedIn profile in step. It's built on
[crewkit](https://github.com/deliciousmonster/crewkit), which installs and upgrades it and supplies its renderer,
its guard and its workspace layout.

## Quickstart

With crewkit installed (one `curl`, then `crewkit` in your agent; crewkit's
[Quickstart](https://github.com/deliciousmonster/crewkit#quickstart)), type this in Claude Code:

```
/crewkit install deliciousmonster/employmentcrew
```

crewkit clones the crew at its newest release and shows you everything it would add to your agent. It installs
only on your yes, after the crew's tests pass. Restart Claude Code, then run `/employ <folder>` with the folder that
holds your resume; the crew onboards from it.

Without crewkit, from a clone:

```sh
git clone https://github.com/deliciousmonster/employmentcrew && cd employmentcrew
uv run --project . employmentcrew install     # prints the prerequisite check and the crew path
```

Then restart Claude Code and run `/employ <folder>`. `uv run --project . employmentcrew uninstall` removes only
what the install made.

It needs macOS or Linux, with git and [uv](https://docs.astral.sh/uv/). Poppler (`brew install poppler`) runs the
ATS check and Chrome builds the PDF. The Claude in Chrome extension, signed in to claude.ai, drives LinkedIn and
Greenhouse, so those flows need Claude Code; on Codex, Cursor, opencode or Gemini CLI the crew installs with its
guard advisory and without them (crewkit's [Agents](https://github.com/deliciousmonster/crewkit#agents)).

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

Nothing is sent or submitted without the owner's word: mail is drafted, never sent, and an application stops before
Submit.

An owner who doesn't use a terminal works from a page on their own machine:

```sh
employmentcrew console --ws <their folder> --name <their name> --open
```

It lists the questions the crew has left for them, one form each, with where the search stands, their applications,
and their targets and company boards; each answer is saved in their words at once. **Connect email** lets the crew
read their job mail over IMAP: the Gmail app password goes to the Mac's Keychain and nowhere else, so neither the
agent nor any file in the workspace holds it. One console on port 3000 serves every workspace added this way, on
127.0.0.1 only; crewkit's [docs/console.md](https://github.com/deliciousmonster/crewkit/blob/main/docs/console.md)
has the design, and `src/employmentcrew/config/ui.yaml` what this crew shows.

## How it works

The session that runs `/employ` is the Lead. It asks the owner every question and spawns a subagent per role for the
rest (Scout, Tailor, Applicant, Correspondent, Profile Editor, Reviewer, Outreach, Writer, Alerts), so the pages and
mail a role reads stay out of the Lead's context. Each role holds only the tools its capabilities bind, and crewkit's
guard hook checks every call against `.claude/roles.json`; this crew adds its own checks there: no mail is sent, no
subagent records an SDLC approval, and no resume is uploaded without a passing ATS check.

`crew.spec.yaml` is the one source. `crewkit spec generate .` writes the config, `main.py`, the guard entry, the
`[tool.crewkit]` tables and the contract test from it, and `employmentcrew render` writes the role briefs, agents and
policy. The same `agents.yaml`, `tasks.yaml` and `knowledge/` drive two runtimes:

- **Claude Code, on your subscription.** `/employ` runs each task through the flow that names it and drives your
  signed-in Chrome for LinkedIn, Greenhouse and application forms. Tasks marked `runtime: claude_code` (anything
  needing your Chrome or your approval) run only here.
- **CrewAI, headless.** `run_crew` builds the crew from `config/` (the `run` extra: `uv run --extra run ...`) and
  bills the backend `CREW_LLM_BACKEND` picks. Inputs are `workspace posting_url folder resumes_dir`, `-` for one a
  run doesn't use, then the tasks; `tailor_resume` retries until the ATS check passes:

  ```sh
  CREW_LLM_BACKEND=plan uv run --extra run dry_run <ws> - "<ws>/applications/2026-10-16 Acme - Field CTO" - tailor_resume
  ```

The Lead, the Tailor and the Writer run at `deep` (Opus), Alerts at `light` (Haiku), the rest at `standard`
(Sonnet); `crewkit model show <clone>` lists them, and crewkit's
[docs/models.md](https://github.com/deliciousmonster/crewkit/blob/main/docs/models.md) says how to move one and who
pays.

The repository:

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
several people can each run the crew from their own. The folder's layout is `src/employmentcrew/config/layout.yaml`,
read over crewkit's [standard](https://github.com/deliciousmonster/crewkit/blob/main/docs/standard.md): `AGENTS.md`
maps it, with crewkit's `state/`, `journal/`, `evidence/`, `knowledge/`, `archive/` and `sdlc/` beside the search's
own `facts/`, `record/`, `profile/`, `resumes/`, `letters/`, `voice/`, `interviews/`, `applications/` and `context/`.

A folder without a fact bank is started from `templates/workspace/` and onboarded from the resume it holds. The
onboarding interview (`interviews/onboard.yaml`) drafts the fact bank from the resume, asks what only the owner can
say, then drafts the base resume and the voice, each confirmed in turn, and files the starting resume under
`context/`; its answers stay in `state/onboard.yaml`, so
the same resume and answers onboard a folder to the same bytes.

Every file in the folder has a maker: the layout names the functions that compute the derived files (the map,
`applications/status.md`, `profile/linkedin.md` and the base resumes) and, for every other file, the flow that
writes it.

```sh
employmentcrew workspace verify <folder>     # rebuild twice in scratch; passes when nothing moves
employmentcrew workspace apply <folder>      # refresh the derived files in place
employmentcrew workspace upgrade <folder>    # bring a folder an older release built up to this one
employmentcrew sdlc status --ws <folder>     # where the search's own project stands
```

## Development

```sh
uv run python -m unittest discover -s tests   # builds and checks the fixture workspace's base resume too
uv run crewkit spec generate . --check        # the generated files match crew.spec.yaml
uv run employmentcrew render --check          # the rendered files match config/
uv run employmentcrew lint                    # config/, the flows' tools and crewkit's standard
```

Build and check a resume by hand:

```sh
uv run python src/employmentcrew/tools/build_resume.py <ws>/resumes/base/field-cto.md -o /tmp/resume.pdf
uv run python src/employmentcrew/tools/ats_check.py /tmp/resume.pdf <ws>/resumes/base/field-cto.md
```

crewkit is pinned in `pyproject.toml` under `[tool.uv.sources]` to a release tag. A release moves the pin if it
needs to, runs `uv lock` and the tests, bumps `version`, adds its `CHANGELOG.md` entry and is tagged `vX.Y.Z`.
Pushes go through `scripts/push.sh`, which acts as the repository's owner whatever `gh` account is active and checks
the remote first. `tests/test_private_terms.py` runs crewkit's denylist over the tracked files, so no owner's name,
place, employer or path reaches a commit (crewkit's
[docs/private-terms.md](https://github.com/deliciousmonster/crewkit/blob/main/docs/private-terms.md));
`.crewkit-allow` names the vendor addresses the structural check may pass. How the scouts' sources are tested, and
the ones left out, is in [docs/sources.md](docs/sources.md).

## License

MIT; see `LICENSE`.
