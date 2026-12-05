# employmentcrew

A job-search crew, run as `/employ` from a Claude Code session. It is built on
[crewkit](https://github.com/deliciousmonster/crewkit), which installs and upgrades it and supplies its renderer and guard.

## Quickstart

Once crewkit is installed (it's one `curl`, then `crewkit` in your agent; see [Getting started](https://github.com/deliciousmonster/crewkit#getting-started)),
type this in Claude Code:

```
/crewkit install deliciousmonster/employmentcrew
```

crewkit clones the crew at its newest release and shows you everything it would add to your agent. It installs
only on your yes, after the crew's tests pass. Restart Claude Code, then run `/employ <folder>` with the folder that
holds your resume. `/crewkit upgrade employmentcrew` and `/crewkit uninstall employmentcrew` manage it from there.

It needs macOS or Linux, with git and [uv](https://docs.astral.sh/uv/). Poppler (`brew install poppler`) runs the
ATS check and Chrome builds the PDF. The Claude in Chrome extension, signed in to claude.ai, drives LinkedIn and
Greenhouse, so those flows need Claude Code. On Codex, Cursor, opencode or
Gemini CLI the crew installs with its guard advisory and without them (crewkit's [Agents](https://github.com/deliciousmonster/crewkit#agents)).

Without crewkit, from a clone:

1. Clone it anywhere and install the skill (or open Claude Code in the clone and say "install the
   skill"):
   ```bash
   git clone https://github.com/deliciousmonster/employmentcrew && cd employmentcrew
   uv run --project . employmentcrew install
   ```
   It prints the prerequisite check (`employmentcrew doctor` repeats it) and the crew path.
2. Restart Claude Code (or open a new session).
3. Run `/employ <folder>` with the folder that holds your resume. After onboarding, `/employ`
   alone asks which boards and companies to read (saved in your `targets.yaml`) and scouts them; `/employ pangram <file>` checks a document against Pangram's AI-text detector; `/employ
   <company URL>` scouts one company's board, and `/employ scout <source>` reads one source (`hn`, `himalayas`,
   `amazon`, `oracle`, `apple`, `eightfold <host>/<domain>`, or `google` and `meta` in Chrome). `uv run --project . employmentcrew
   uninstall` removes only what the install made.

This repository holds the crew's mechanics only. Everything about the person it works for (the
owner) lives in their own folder, so several people can run the crew, each from their own.

The owner's folder has one layout, declared in `src/employmentcrew/config/layout.yaml`: an
`AGENTS.md` at its root (with `CLAUDE.md` pointing at it) mapping `facts/`, `record/`, `profile/`,
`resumes/`, `letters/`, `voice/`, `interviews/`, `applications/`, `evidence/`, `state/`,
`journal/`, `context/` and `archive/`. A folder without a fact bank is started from
`templates/workspace/` and onboarded from the resume it holds (`skills/employ/flows/onboard.md`).
A workspace in the older `agents/employ/` layout is moved into this one by
`employmentcrew workspace migrate --apply`, which records every move in `archive/migration-<date>.json`.

## Rebuilding a workspace

Every file in an owner's folder has a maker. `src/employmentcrew/config/layout.yaml` (from `crew.spec.yaml`) names
the functions that compute the derived files (the map in `AGENTS.md`, `applications/status.md`, `profile/linkedin.md`
and `resumes/base/<slug>.md` from the record) and, for every other file, the flow that writes it.
`employmentcrew workspace verify <folder>` rebuilds the folder twice in a scratch folder, its files linked rather than
copied, and passes when every file has a rule and the second rebuild changes nothing. `workspace rebuild <folder>
<new folder>` writes the rebuilt copy, and `workspace apply <folder>` refreshes the derived files in place.

Onboarding is an interview, `interviews/onboard.yaml`, and three prompts: the resume to start from and its text; the
fact bank drafted from that text (by the agent relaying the interview, or a model in a terminal) and checked by
`employmentcrew facts check`'s rules before the owner confirms it; the name, the email resumes carry, location, work
authorization, the target title, the titles to look for and skip, where the work may be, the lowest fit score, how mail
is read, the sectors, travel and the position they are building toward; then the base resume drafted from the bank
and the voice and letters' key phrase drawn from its approved summary, each checked and confirmed. The answers live in
the folder's `state/onboard.yaml`, their provenance and each draft beside it, so the same resume and the same answers
onboard a folder to the same bytes. `workspace onboard <folder>` writes them into the bank, `targets.yaml`,
`workspace.yaml`, the base resume, `voice/voice.md` and `record/letters.yaml`, comments kept, then builds `record/`
from the base resume; `workspace extract <folder>` reads them back out of any folder.
`workspace upgrade <folder>` brings a folder an older release built up to this one.

`workspace`, `flow`, `upload`, `usage`, `facts` and `mail` are crewkit's commands (crewkit.rebuild, crewkit.flow,
crewkit.upload, crewkit.usage, crewkit.questions, crewkit.mail), named in `crew.spec.yaml`. The few words that are the
job search's own reach them through the layout's `commands:`: `workspace migrate` (the old agents/employ/ layout),
`facts check` (the bank's shape) and `mail pull|check` (the inbox matcher over the mailbox). `src/employmentcrew/tools/`
holds only the job search's code.

## The console

An owner who doesn't use a terminal works from a web page on their own machine:

```sh
employmentcrew console --ws <their folder> --name <their name> --open
```

One console on port 3000 serves every workspace added this way, with a switcher in the header, so two searches on
one Mac share a page; `crewkit console` serves the list alone.

It lists the questions the crew has left for them, one form each (what it still wants to know about their
career, kept in the fact bank's `questions:`, and questions about the search itself), with where the search
stands, their applications, and their search targets and company boards. Each answer is saved in their own
words at once; the crew's next run turns it into facts. It serves 127.0.0.1 only; crewkit's `docs/console.md`
has the design, and `src/employmentcrew/config/ui.yaml` what this crew shows.

**Connect email** in the console lets the crew read the owner's job mail over IMAP instead of through a Claude
Gmail connector. They enter their address and a Gmail app password in the page; the password goes to the Mac's
Keychain and nowhere else, so neither the agent nor any file in the workspace ever holds it. `employmentcrew mail`
reads read-only (`pull`, `check`, `search`, `test`); archiving and drafts still need the connector.

## Layout

The repository is a CrewAI project (`crewai create crew` lays one out the same way), with two
additions: `skills/employ/`, the same crew run by Claude Code, and `templates/workspace/`, the
owner's folder as it starts.

```
crew.spec.yaml             the crew's source: its commands, headless run, guard checks, install tables and every
                           config file. `crewkit spec generate` writes config/, main.py, guard.py, the
                           [tool.crewkit] tables and tests/test_contract.py from it; edit the spec, not those
knowledge/                 what the crew knows, read by both runtimes
  voice.md                 the employment voice and the checklist run on every draft
  catalog.yaml             every job board and source the scouts can read (companies are the owner's)
src/employmentcrew/
  main.py                  generated: run_crew, dry_run, and `employmentcrew <command>` for crewkit's commands
                           and each tool the spec's cli: names, on PATH through the launcher `install` writes
  run.py                   the headless CrewAI run main.py calls
  guard.py                 generated: the PreToolUse hook, crewkit's guard and then the spec's guard: checks
  render.py                `employmentcrew render [--check]`: .claude/agents/employ-<role>.md, one subagent per
                           role crew.yaml gives a claude_code entry, and .claude/roles.json, the guard's policy
  crew.py                  EmploymentCrew().crew(tasks, inputs), built by crewkit from config/
  brief.py                 a task's brief for a Claude Code subagent, from tasks.yaml
  config/
    agents.yaml tasks.yaml CrewAI's schema: Lead, Scout, Tailor, Correspondent; one task list
    crew.yaml              process, manager, inputs, and which knowledge each role inlines
    models.yaml            model tiers per provider and runtime
    tools.yaml             each capability, who holds it, and how it binds per runtime
    layout.yaml            the owner's folder: its paths, its AGENTS.md map, the legacy moves
  tools/
    custom_tool.py         BuildResumeTool, AtsCheckTool and the ATS gate (the only CrewAI import)
    build_resume.py        resume.md to an ATS-safe PDF through headless Chrome
    ats_check.py           parse gates and fact gates against the owner's bank
    record.py              the record: import, check, render, regen, tailor, stamp
    scouts/                job-board readers, the filter, `company.py`; `python -m ...tools.scouts`
    workspace.py           resolve, init and migrate the owner's folder
    sdlc.py                `employmentcrew sdlc`: crewkit's agent SDLC on the owner's folder; init also maps it
    tracker.py inbox.py    applications/status.md from the log; the inbox matcher
    upload.py pangram.py   staging for Chrome uploads; the Pangram check's offline half
    guard.py               the PreToolUse hook: each role's reach (.claude/roles.json), no mail sent, no
                           `sdlc approve` from a subagent, and no resume upload without a passing ats_check
skills/employ/             the Claude Code runtime: SKILL.md (the Lead's rules), flows/, flows/browser/
templates/workspace/       what `workspace.py init` copies into a new folder
tests/                     unittest; fixtures/workdir is a fictional owner's folder
```

## Models and billing

Each role runs at a tier: the Lead, the Tailor and the Writer at `deep` (Opus), the Alerts reader at `light`
(Haiku), and the rest at `standard` (Sonnet). `src/employmentcrew/config/models.yaml` says which model each tier
means. To move a role or one task to another model or provider, give it a `model:` in `agents.yaml` or
`tasks.yaml` (`light`, `openai:standard`, `openai/<model id>`; crewkit's [Models and billing](https://github.com/deliciousmonster/crewkit#models-and-billing)),
then run `employmentcrew render` and the tests. A role at another provider still runs as a Claude subagent, so the
guard checks its tools, and hands its drafting and judging to its model through `crewkit model run`.
`crewkit model show <clone>` lists every role's model.

Run as `/employ`, the crew bills whatever Claude Code is signed in with, which is your Claude plan unless it uses
an API key. Headless runs bill the backend below.

## Two runtimes, one config

`agents.yaml`, `tasks.yaml` and `knowledge/` drive both ways of running the crew; neither keeps a
copy of them.

- **Claude Code, on your subscription.** `/employ` makes the session the Lead, which runs each
  task in `tasks.yaml` through the flow that names it, briefs subagents with `brief.py`, and drives
  your signed-in Chrome for LinkedIn, Greenhouse and application forms. It bills the Claude plan
  Claude Code is signed in to and needs no API key. Tasks marked `runtime: claude_code` (anything
  needing your Chrome or your approval) run only here.
- **CrewAI, headless.** `run_crew` builds the crew from `config/` and kicks it off (needs the `run`
  extra: `uv run --extra run ...`). `CREW_LLM_BACKEND` picks who pays: `api` uses
  `ANTHROPIC_API_KEY` or the key in `~/.config/employmentcrew/ANTHROPIC_API_KEY`; `plan` sends each
  model call through `claude -p`, so the CrewAI run also bills your subscription instead of the
  API; `auto`, the default, takes the key when there is one and the plan otherwise. Inputs are
  `workspace posting_url folder resumes_dir`, `-` for one a run does not use, then the tasks;
  `tailor_resume` retries until the ATS check passes.

```bash
CREW_LLM_BACKEND=plan uv run --extra run dry_run <ws> - "<ws>/applications/2026-10-16 Acme - Field CTO" - tailor_resume
```

Tests: `uv run python -m unittest discover -s tests`.

Build and check a resume by hand:

```bash
uv run python src/employmentcrew/tools/build_resume.py <ws>/resumes/base/field-cto.md -o /tmp/resume.pdf
uv run python src/employmentcrew/tools/ats_check.py /tmp/resume.pdf <ws>/resumes/base/field-cto.md
```

Maintainers: see `MAINTAINING.md`.

## Private terms

The crew holds no owner's name, place, employer, posting or path: those live in the owner's
workspace. `tests/test_private_terms.py` runs crewkit's denylist over the tracked files: a term scan
against a list kept outside the repository (`~/.config/crewkit/private-terms`, or
`$CREWKIT_PRIVATE_TERMS`; one case-insensitive regex a line), which skips with the reason when no list
is installed, and a structural check for home-directory paths and real email addresses, which always
runs. A hit prints as `path:line: term N`, never the term. Run it by hand with
`uv run crewkit denylist --dir .`, or as a pre-commit hook so a hit never reaches a commit:

```yaml
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: private-terms
        name: private terms
        entry: uv run crewkit denylist
        language: system
        pass_filenames: false
```

CI (`.github/workflows/ci.yml`) runs the term scan only when the repository secret `PRIVATE_TERMS`
holds the list: the step writes it to a temporary file and points `CREWKIT_PRIVATE_TERMS` at it.
Without the secret, and on forks, the step skips.
