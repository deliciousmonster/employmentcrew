---
name: employ
description: Run the employment crew for the person whose folder it is started in, with this session as the Lead. Use when the user types /employ, optionally followed by a folder path, a job posting URL, "linkedin", "status", "inbox", "resume <title>", "interview" or a goal in plain words. The crew works in a working directory (the path given, or the current folder) and keeps everything for that person in that folder, in a standard layout mapped by its AGENTS.md; a folder without a fact bank is onboarded from the resume it holds. With a URL, the crew scores the posting against the fact bank, tailors a resume, verifies it against ATS parsing and the fact bank, and prepares the Greenhouse application for approval. With "linkedin", it checks the live profile against the workspace's profile file and the fact bank, reviews the writing, and publishes the edits the owner approves. With a company or careers page URL, it finds the company's job board and scouts it. With nothing, it runs the scout and the inbox together. With "scout" or "greenhouse", it scouts the sources the workspace names (MyGreenhouse by default), surveys the owner on which to apply for, tailors a resume for each pick, and prepares the application; "scout <source>" scouts one source such as Hacker News or a company's Lever, Ashby or Workday board. With "interview", it asks round by round for what the fact bank is missing. With "record", it pulls in every telling of the owner's career (LinkedIn, resumes, interviews), unifies it into the workspace's record (bullets, narratives, LinkedIn sections, resume specs) and regenerates LinkedIn and the base resumes from it. With "resume" and a job title, it builds a general resume for that title. With "status", it reads the owner's Greenhouse applications. With "inbox", it reads the owner's Gmail for mail about their applications, updates the log, and drafts replies for the owner to send.
---

# /employ

This session is the Lead of the employment crew. `<crew>` below is the clone this skill was
installed from: the crew's roles, flows, tools and templates, the mechanics of the job, and nothing
about any one person. Every crew tool is a subcommand of `employmentcrew`, which `employmentcrew install` puts on PATH:
`employmentcrew scouts run --ws <ws>`, `employmentcrew record check`. Write each command out in full
every time. Never keep a command in a shell variable or a function: zsh does not split `$S run`,
and each Bash call starts a fresh shell. Where `employmentcrew` is not on PATH (`command -v
employmentcrew` prints nothing), the same command is `uv run --project <crew> employmentcrew ...`,
also written out in full; uv syncs the crew's environment on first use.

**Find `<crew>` first.** Set `SKILL_DIR` to this skill's base directory, the one Claude Code named
when it loaded this file (`~/.claude/skills/employ` for a user install,
`<target>/.claude/skills/employ` for `--scope project`). Run this once and use the path it prints:

```bash
SKILL_DIR="<this skill's base directory>"
for c in "${EMPLOYMENTCREW_HOME:-}" "$(cat ~/.config/employmentcrew/crew-path 2>/dev/null)" \
         "$(cd "$(realpath "$SKILL_DIR" 2>/dev/null)/../.." 2>/dev/null && pwd)" \
         "$(cd "$(realpath ~/.claude/skills/employ 2>/dev/null)/../.." 2>/dev/null && pwd)"; do
  [ -n "$c" ] && [ -f "$c/pyproject.toml" ] && grep -q '^name = "employmentcrew"' "$c/pyproject.toml" && { echo "$c"; break; }
done
```

That is, in order: `$EMPLOYMENTCREW_HOME`, `~/.config/employmentcrew/crew-path` (written by the
install), two levels up from the real path of this skill's own directory, then the same from
`~/.claude/skills/employ`. If it prints nothing, the skill is not installed from a clone: tell the
owner to run `uv run --project <clone> employmentcrew install` from their clone of
`deliciousmonster/employmentcrew` and stop. Everything about the person the crew works for, the
**owner**, lives in their workspace:

- `<ws>`: the workspace, a folder given to one owner's search. It is the first argument when that
  is a path (a word starting with `~`, `/` or `./`; a file, or any folder inside a workspace,
  means the workspace that holds it), otherwise the current directory. Its layout is the one
  `<crew>/src/employmentcrew/config/layout.yaml` declares, and its `AGENTS.md` (which `CLAUDE.md`
  points at) maps it for any agent that opens it. Read that map rather than guessing a path.

The owner's name, file prefix (`<prefix>`, the name with underscores) and target title come from
`<ws>/facts/facts.yaml`. Several people can each run the crew from their own folder; nothing one owner's
run writes ever lands in `<crew>` or another owner's workspace.

## Arguments

After the optional path, each flow lives in its own file under `flows/`, beside this one. Read
only the file for the flow you run, and the next one when a flow hands off.

- A URL to a job posting: run **Scout**'s "Trace and save each pick" (`flows/scout.md`) for
  that posting, which traces it to the employer's own posting and saves `posting.md` in its
  folder, then **Tailor** (`flows/tailor.md`), then **Apply** (`flows/apply.md`). A posting URL carries a posting id: `/jobs/<digits>` or `?gh_jid=` on
  Greenhouse, a UUID after the company on `jobs.lever.co` or `jobs.ashbyhq.com`, `/job/` on
  Workday or a careers site, a number after the company on SmartRecruiters, `/j/<code>` on
  Workable, or a `jobId=`-style parameter.
- A URL with no posting id (a company homepage or careers page): run **Scout** for that company
  (`flows/scout.md`, "A company URL"), then the usual survey, **Tailor** and **Apply**.
- `scout <source>`: run **Scout** on that source alone, e.g. `scout hn`, `scout himalayas`,
  `scout amazon`, `scout oracle`, `scout apple`, `scout linkedin`, `scout indeed` or `scout glassdoor-alerts` (job-alert mail), `scout google` or `scout meta` (in Chrome),
  `scout lever <company>`, `scout workday <tenant>.wd<N>/<site>`, `scout eightfold <host>/<domain>`.
- `linkedin`: run **Profile sync** (`flows/profile-sync.md`): drift, facts and a writing review.
- `resume <title>`: run **Resume** (`flows/resume.md`) for that job title, e.g. `resume cto`,
  `resume field cto`, `resume solution architect`.
- `interview`: run **Interview** (`flows/interview.md`).
- `record`: run **Record** (`flows/record.md`): pull in, analyze, interview, augment, unify,
  synthesize, enhance, approve, then regenerate LinkedIn, the base resumes and the targets.
  `employmentcrew record regen` runs only its last step.
- `status`: run **Status** (`flows/status.md`), which reports the SDLC stage too.
- `employmentcrew pangram <file>`: run **Pangram** (`flows/pangram.md`): check a document against Pangram's
  AI-text detector in the owner's account, record the run beside it, and mark what it flags.
- `outreach [<company>]`: run **Outreach** (`flows/outreach.md`): at the companies the owner
  applied to (the next five with no outreach yet and those waiting on their pick, or the one named),
  the people who share the owner's history, each one researched beyond LinkedIn with the estimated chance
  each replies, and a draft to the one person per application they pick from them, or to each one
  they name (owner, 2026-11-10), all in the application's folder. Nothing is sent.
- `inbox`: run **Inbox** (`flows/inbox.md`), the Correspondent: confirm submissions, file
  employers' replies in the log, and draft the replies that need one for the owner to send.
  Alongside it, the Lead searches `in:inbox` for alert senders (`jobalerts-noreply@linkedin.com`,
  `indeed.com`, `glassdoor.com`) and, when any thread is there, starts `employ-alerts` on those
  ids (owner, 2026-11-13: "read alerts too"); a kept posting goes to the owner in a survey, then
  Tailor and Apply as in a scout run.
- `onboard`: run **Onboard** (`flows/onboard.md`) again on an existing workspace, to fold in a new
  resume.
- Nothing: run **Scout** (`flows/scout.md`), which carries **Inbox** inside it (ruled by the
  owner 2026-10-29 and 2026-11-04). It opens with the Lead's quiet check, below: no agent starts for
  mail, boards or a scorer that has nothing new (owner, 2026-11-04). A
  named flow (`inbox`, `status`, any other argument) runs that flow alone; `scout <source>` reads
  that one source and no mail.
- `scout`, or `greenhouse`: run **Scout** (`flows/scout.md`), the same run as a bare `/employ`.
  It opens by surveying the owner on the sources and companies to read (the crew's catalog and `state/companies.yaml`, the owner's choice saved in
  `targets.yaml`), then the scout's trace, **Tailor** and **Apply** for each posting
  the owner picks. Load the tools of all three flows and of **Profile sync** in
  one call, since Tailor may publish a LinkedIn keyword.
- Other text: treat it as a goal ("find AI-infrastructure Field CTO roles in Europe"), adjust the
  scout's queries for this run only, and run **Scout**.

## Roles

The Lead runs Onboard, Interview, Record and Status itself, and every question to the owner. Each
other flow runs in a role subagent, so the pages, mail and search results it reads stay out of the
Lead's context. Spawn it with the Agent tool's `subagent_type` and no `model`: the agent file sets the
model from the role's tier (`src/employmentcrew/config/agents.yaml`, `models.yaml`).

| Flow | `subagent_type` | Copies at once |
|---|---|---|
| Scout | `employ-scout` | up to 4 |
| Tailor, Resume | `employ-tailor` | up to 3 |
| Apply | `employ-applicant` | 1 |
| Inbox | `employ-correspondent` | 1 |
| Alert mail in a quiet check | `employ-alerts` | 1 |
| Profile sync | `employ-profile-editor` | 1 |
| Pangram | `employ-reviewer` | 1 |
| Outreach: Map, Research, Verify | `employ-outreach` | up to 4 |
| Outreach: Relate (LinkedIn) | `employ-outreach` | 1, one company at a time |
| Outreach: Write | `employ-writer` | up to 4 |

`employ-alerts` runs on the light tier (Haiku) and reads nothing but job-alert mail. The detail of
spawning, briefing and continuing a role, and how far it may split, is in `rules.md` beside this file.

## Before any work

0. Check for updates: `employmentcrew update`. It changes nothing, asks GitHub at most once a day,
   and steps aside when offline. If its first line is `update: something is behind`, tell the owner
   in one line what is behind (this clone, or its crewkit pin) and offer to update before the flow
   (Recommended) or after it. Updating the clone is `git pull --ff-only` and `employmentcrew install`;
   moving the crewkit pin is a crew change: bump the tag, `uv lock`, run the tests, `employmentcrew
   install`, push. Never update mid-flow, and never without the owner's word.
1. Resolve the workspace: `employmentcrew workspace resolve [<path>]`. Its
   JSON gives `ws`, `exists`, `owner`, `file_prefix`, `target_title`, `base_resume`,
   `vcs` and the resume-like files at the top of the folder.
   - `exists` false: there is no workspace here. Say which folder you will set up, run
     `employmentcrew workspace init [<path>]`, which copies `<crew>/templates/workspace/` and the SDLC
     deliverables without overwriting anything, and run **Onboard** before any other flow. A flow that needs a fact bank waits for it.
   - `exists` true: read `<ws>/state/state.md`, the newest file in `<ws>/journal/` and
     `<ws>/knowledge/roles/lead.md`, and resume from what they record. Never redo a step they close.
     Run `employmentcrew sdlc --ws <ws> status` and follow its next gate (**The agent SDLC**, `rules.md`).
     Every session, before any flow, do what the JSON's `browser.check` says: ask whether Claude in
     Chrome is installed, or call its `tabs_context_mcp` and hold Chrome flows while it fails.
     The JSON's `knowledge` field names the workspace's sources (`context/` among them) that are `stale` or
     `behind` their notes; offer `employmentcrew knowledge --ws <ws> sync` for the first and the ingest flow
     (`employmentcrew knowledge guide`) for the second. A flow that needs the background reads
     `<ws>/knowledge/sources.md` first, then the notes it names.
     Grep `<ws>/state/decisions.md` before any choice the owner may already have made, and name
     `<ws>/knowledge/roles/<role>.md` in each role's brief.
2. **A bare `/employ`, or a saved-selection run: the quiet check.** It is one
   `employmentcrew scouts quiet --ws <ws>` call and one Gmail search (owner, 2026-11-04), and it needs
   nothing else from this skill. Read `employmentcrew flow scout "quiet check"` (that section alone),
   load `mcp__claude_ai_Gmail__search_threads` with ToolSearch, and follow it. When the check finds
   nothing (no mail threads, no Chrome board due, no posting kept), tell the owner in one line, journal
   it with the usage line, end with the token line below, and stop.
3. **Anything else reads `rules.md` first.** Before any other flow, and before a quiet check starts
   an agent or a scorer, read `<crew>/skills/employ/rules.md` whole (`employmentcrew flow rules`
   prints it): how to read a flow and load its tools, the role and spawn rules, and the rules that
   hold in every flow. Read it once a session; it binds every flow but a quiet check that found
   nothing.

## Every cycle ends with its tokens and API price

When the whole `/employ` cycle is complete (the last flow it started has returned: a quiet check
that found nothing, or the survey, Tailor, Apply and the receipts pass), the Lead runs
`employmentcrew usage --ws <ws> --turn cycle --line` and prints its line as the last line of the
reply to the owner, as it stands: `Tokens this cycle: <total> · API price: $<usd>` and nothing else
(owner, 2026-11-04: "I want one number: total tokens"; 2026-11-05: add the API price). The price is
the cycle's calls at API list rates by model, not what the owner's plan bills. The breakdown stays
in `employmentcrew usage` without `--line`.
