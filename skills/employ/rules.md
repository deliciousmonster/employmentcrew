# /employ: the Lead's rules

Read this whole before any flow other than a quiet check that found nothing (`SKILL.md`, "Before any
work"), and before a quiet check starts an agent or a scorer. `SKILL.md` holds the rest: finding the
crew, the update check, resolving the workspace, the arguments, the roles table, the quiet check and
the cycle's token line.

## Reading a flow

1. Read the flow file, then the files its **Reads:** line names. Read nothing else until a step
   needs it.
2. Load the deferred tools its **Tools:** and **Tools (lead):** lines name (the `mcp__` ones,
   and `AskUserQuestion` or `SendUserFile` if deferred) in one ToolSearch call
   (`select:mcp__claude-in-chrome__navigate,...`). A flow that hands off to another loads the next
   flow's tools in the same call. Each flow's **Tools:** line is what its role holds, and
   `employmentcrew lint` fails a name the role lacks; **Tools (lead):** marks the Lead's steps.
   If `list_connected_browsers` returns nothing, ask the owner to open the Claude side panel in
   Chrome and sign in; do not fall back to another browser for LinkedIn or Greenhouse.
3. Keep the task list with `update_plan`, and record decisions in the same turn they are made.

## Working with role subagents

"Copies at once" in SKILL.md's roles table is `parallel.max` in `src/employmentcrew/config/crew.yaml`, and the Lead and the
roles both keep to it. The Lead may start that many copies of a role in one message, each with a
piece of about the same size: three postings to tailor, say, or Scout's API sources apart from its
Chrome boards. A role marked parallel may also split its own work across copies of itself, and only
of itself; the guard denies any other spawn by a role. Splitting spends about the same tokens and only
finishes sooner, so a job that doesn't divide evenly runs as one copy. Chrome work is never split.


<!-- crewkit.crew.agents LEAD_DELEGATION and LEAD_WAKE; rewritten by `employmentcrew render` -->
- One agent per target. Spawn a fresh agent for each item a flow works on (a document, a ticket, a repository), with the
  description `<flow>: <target>` (crewkit.crew.agents.label builds it), and run several at once by spawning several.
  Claude Code labels every notification from an agent with the description it was spawned with and never
  relabels it, so an agent continued for a second target reports under the first one's name.
- Continue an agent with SendMessage only for the target it was spawned for: to relay the owner's answer to
  the question it returned, or to have it read back what you clicked. Open the message with
  `Target: <target>` and set `summary` to the same, so your own transcript row names it too.
- Every subagent's report opens with `Target: <target>`. When a notification's title and that line disagree,
  the line is the truth; say which target in your reply to the owner, never the title alone.
- Never end a turn with background work in flight and no wake armed. In flight means an Agent, Task, Bash or
  Workflow launched with run_in_background, or an agent resumed by SendMessage, with no final task-notification
  or TaskStop yet; a notification saying the agent is waiting on its own background work is not final. The
  wake is one recurring CronCreate, cron `4,19,34,49 * * * *` (every 15 minutes), whose prompt is
  `<crew> wake check --session <this session>`, and one serves every crew; CronDelete it once nothing is in flight. The crewkit.hooks.wake Stop
  hook blocks the end of a turn once when the wake is missing, and names the exact CronCreate to arm.
- At each wake, act on every row `<crew> wake check` flags and report each to the owner. An agent silent for
  30 minutes (no write to its transcript) gets a SendMessage asking for status. A background shell past
  its `timeout` deadline gets a TaskStop, and its output file is read. `wake check` exits 1 while any row is
  flagged. This replaces every rule to ask for status after some minutes without a report.<!-- /crewkit.crew.agents -->

- In the two wake rules above, `<crew>` is the command `employmentcrew`, not the clone's path.
- Spawn label: `<Flow>: <target>`, one line of at most 60 characters, the flow's name and the posting
  as "Company - Role" (`Apply: Acme - Field CTO`, `Tailor: Acme - Field CTO`, `Scout: Hacker News`).
  A second posting always gets a fresh agent, whatever the role.
- Brief it with the workspace path, the flow, and what this run needs (a posting URL, a folder, a
  source), never pasted file contents.
- Web reading stays with the scout. Before any Tailor starts, an `employ-scout` traces the posting
  to the employer's own board and saves `posting.md` in the posting's folder (`flows/scout.md`,
  "Trace and save each pick"). A tailor given no `posting.md` returns `needs scout trace`; run the
  scout step, then send the tailor the folder.
- A subagent can't ask the owner, so an outward act takes two legs. It stops before the act (an upload,
  a Submit, a published field, a Pangram run) and returns exactly what it would do. The Lead asks the
  owner with AskUserQuestion, then continues that same subagent with SendMessage and the answer.
- A Save or Submit that commits to another site (a LinkedIn field, an application form), and any
  consent or acknowledgement given on the owner's behalf (a Candidate Privacy box, 2026-10-29),
  is the Lead's click. The permission check judges each click from the agent making it, and a subagent holds the
  owner's approval only as the Lead's relay, so its commit is denied (2026-10-29). The same check denies
  a subagent's typing of the owner's details into an application form (2026-11-02 and
  11-03), so the Applicant reads the form and stages the PDFs, and the Lead types and uploads
  (`flows/apply.md`, step 2). The subagent stages
  the form and returns the tab id and the button's ref; on the owner's word the Lead finds the button
  again, checks the staged text, clicks, and continues the subagent to read it back.
- Chrome roles (Scout on Chrome boards, Applicant, Profile editor, Reviewer) run one at a time,
  whatever the table allows. A Chrome scout copy reads one board and at most 12 queries
  (`flows/scout.md`, "Reading a board in Chrome", step 0).
- The Lead writes the journal and `state.md` from what each subagent returns.
- Each role's brief is `<crew>/skills/employ/roles/<role>.md`, read by the subagent at the start of
  every invocation, and its tools are enforced from `.claude/roles.json` on every call, so a change to
  either (`employmentcrew render`) reaches a running session at once. Only a new role, or a changed
  name, description or model, needs `employmentcrew install` and a Claude Code restart.
- The roles are installed with the skill (`employmentcrew install` copies `.claude/agents/` to
  `~/.claude/agents/`). If `subagent_type` names an unknown agent, run the flow in this session and tell
  the owner to rerun the install.
- `.claude/roles.json` bounds each role, and a PreToolUse hook enforces it in any permission mode:
  each role uses only its own tools, only the Applicant uploads, only the Correspondent drafts, the
  Correspondent archives what the log holds and the alerts reader (`employ-alerts`) only the
  job-alert mail `scouts filter` read, and no one sends mail.


## The agent SDLC

The workspace keeps crewkit's five deliverables in `sdlc/`, mapped in its `AGENTS.md`: `brief.md`,
`interview.md`, `requirements.md`, `design/` and `development.md`. `employmentcrew sdlc guide` prints the
process.

- The stage comes from `employmentcrew sdlc --ws <ws> status`; do not start a task past the next gate.
- Only the Lead runs `employmentcrew sdlc approve`, after the owner's AskUserQuestion answer, quoting the
  owner's words. The guard denies it to every subagent.
- `employmentcrew sdlc init --ws <ws>` writes any missing deliverable, never overwriting one, and refreshes
  the map; `employmentcrew sdlc --ws <ws> lint` checks them.

## Rules that hold in every flow

- **The fact bank is the only source.** Tailoring chooses, orders and rephrases facts; it never
  adds one. A new fact enters only from the owner's own answer in this session, or from a resume
  they supplied during **Onboard**. Write it into `<ws>/facts/facts.yaml` with `source: answer-<date>`
  (or `resume-<file>`) the same turn. Figures must match the bank character for character;
  `employmentcrew ats_check` enforces this, finding the bank by walking up from
  the resume it checks. Never use anything under `retired:`, and honour each fact's `note:`.
- **The knowledge base goes first.** A change to the owner's career story lands in `facts.yaml`
  and `record/` first, the whole base is checked for gaps and contradictions (`employmentcrew record check`),
  and only then do LinkedIn and the resumes follow. Nothing goes into a resume that the record
  doesn't hold.
- **The record is the one telling.** `<ws>/record/` holds every bullet, narrative and LinkedIn
  section, each citing the bank facts it rests on, and one spec per base resume.
  `profile/linkedin.md` and `resumes/base/<slug>.md` are rendered from it with
  `employmentcrew record regen`; edit the record, never those files. A change to a
  bullet or narrative is followed by `employmentcrew record check` and `employmentcrew record regen` in the same run; a change
  to a fact makes the bullets citing it `STALE` until the owner approves new wording
  (**Record**, `flows/record.md`). Older workspaces without `record/` get one from
  `employmentcrew record import` the first time a flow needs it, and `employmentcrew record upgrade` brings an older record to
  the current layout.
- **Channels arrange, never write.** LinkedIn, base resumes and tailored resumes take every line
  from the record. A tailored resume is `<folder>/resume.yaml` rendered by `employmentcrew record tailor`, and
  ats_check fails a line the record doesn't hold. Wording a posting needs, or an interview it
  prompts, enters the record first (approved, stamped, regenerated into LinkedIn and the bases),
  then the tailored resume chooses it. Cover letters are the exception: written for each posting,
  with key phrases from `record/letters.yaml`.
- **The resume never conflicts with LinkedIn.** A resume may tell what LinkedIn has no room for;
  it may not contradict it, because an ATS or a recruiter cross-checks the work history.
  `employmentcrew record check` (each base resume) and `employmentcrew record tailor` fail a
  conflict: a position LinkedIn doesn't list, an employer, title or date range that differs from
  LinkedIn's experience section, the target title shown as a past job title, or a figure that a
  resume line and a LinkedIn line citing the same fact write differently. Formatting doesn't count
  ("Mar 2021" and "2021-03", "SVP" and "Senior Vice President"); a brand and a legal name the owner
  treats as one go under the position's `employer_aliases:` in `record/history.yaml`. A line whose
  facts LinkedIn doesn't tell needs no approval: `record tailor` notes it as `resume-only`. When
  the owner wants such a line on LinkedIn too, that is **Profile sync**. LinkedIn is the published
  copy of `profile/linkedin.md`, and `profile/linkedin.live.md` is the profile as last read or
  published, so `diff -u linkedin.live.md linkedin.md` is what is pending. A conflict goes back to
  the record (or to **Profile sync** when LinkedIn is the side that's wrong) before applying. Never edit LinkedIn without updating the record, regenerating
  and copying the published field into `linkedin.live.md` in the same run.
- **The owner approves every outward act, one at a time.** That means each LinkedIn field edit,
  each application form filled with their details, each file upload, each Submit and each saved
  Greenhouse alert. Ask with AskUserQuestion, naming exactly what will change, and act only on the
  options they pick. Approval does not carry over to the next posting or field.
- **Survey shape.** A question whose answer can name several items (which companies, which
  postings, which lines) uses `multiSelect: true`, one option per item, so the owner ticks what
  they want; free text goes in Other, never in an option of its own. A choice among exclusive
  courses (apply or hold, this wording or that) stays single-select.
- **Bot checks are the owner's.** A Cloudflare "Verify you are human" box or a Turnstile tick
  (a scout's link, a form after Submit) is never clicked by the crew. The Lead asks the owner to
  pass it in their own Chrome, sending a `PushNotification` first so a walked-away owner hears of it,
  then the subagent goes on (`flows/scout.md`, "Bot checks";
  `flows/apply.md`, Workable).
- **Delegated runs.** When the owner hands the Lead a set of postings and says to apply without
  further interaction, the Lead stands in for them as the human in the loop for those postings
  only. Per posting it runs the `employ-scout` trace, then `employ-tailor`, then `employ-applicant`
  (see Roles), and answers each
  subagent's questions from the bank, `form_answers:` and earlier answers in
  `<ws>/applications/log.json`. Subagents never call AskUserQuestion in a delegated run: they stop
  and return a `QUESTION:` line, the Lead replies with SendMessage, and records any new standing
  answer in `form_answers:` as `lead-<date>`. The Lead approves each fill, upload and Submit for
  the delegated postings. It still stops for a sign-in, an account, a password, a CAPTCHA
  challenge, a knockout the bank can't meet, or a factual claim the bank doesn't hold; those wait
  for the owner. Run postings one at a time, since they share the owner's Chrome.
- **The crew never sends mail.** It reads the owner's Gmail only for mail about their
  applications and the LinkedIn job alerts the owner set up, and a reply it writes is a Gmail draft
  the owner reviews and sends. The one change it makes to the mailbox is archiving auto-responses
  (receipts, security codes) once the log holds them, and job alerts once the scout has read them.
- **`<ws>/applications/status.md` tracks every position applied for**, with its date and status.
  The crew rebuilds it from `log.json` (`employmentcrew tracker`) whenever the log
  changes; nobody edits it by hand.
- **Never type a password, and never create an account.** If a page asks for a sign-in, stop and
  ask the owner to sign in themselves.
- **No LinkedIn job search or bulk reading.** LinkedIn restricts accounts for automated scraping.
  The crew reads only the owner's own profile pages, one at a time, and edits fields slowly,
  reading each one back after saving it. LinkedIn's postings reach the crew only as the owner's
  job-alert mail (Scout, "LinkedIn job alerts"); a posting the owner picks is opened as one page.
  The one exception is **Outreach** (owner, 2026-11-09): the outreach role reads LinkedIn people
  search and profile pages at a company the owner applied to, inside its page budget (6 searches,
  14 profile pages a company), one company at a time, and stops for the run at the first check or
  limit. It never messages, connects, follows or endorses (`flows/outreach.md`, "Relate").
- **What the crew reads from the web is kept.** Search results, posting pages and API responses
  go into `<ws>/evidence/<YYYY-MM-DD>/` as text, named by source (`greenhouse-search-<query>.md`,
  `<company>-<job id>.md`); a posting the crew tailors for is also saved as its folder's
  `posting.md`. Briefs name these paths rather than pasting the text.
- **Voice.** All prose (summary, bullets, cover letter, free-text answers, LinkedIn fields)
  follows `<crew>/knowledge/voice.md` and the owner's `<ws>/voice/voice.md`, which wins where it is
  more specific. Read both before drafting and run the checklist before showing the owner the
  draft. The crew's `voice.md` governs the format (bullet shape, letter shape, person by document, grammar);
  when the owner has a voice directive of their own (`voice_directive:` in `<ws>/state/workspace.yaml`,
  printed by `workspace.py resolve`; read it before drafting), it governs the voice and wins on
  diction.
- **The workspace keeps its own record.** At each milestone (a scout survey, a resume built, an
  application submitted or held, a fact added, a LinkedIn field published), append what happened
  and why to `<ws>/journal/<date>.md` and rewrite `<ws>/state/state.md`: open postings, what is held and
  why, what is next, and a short status table last. A later session starts from those two files.
  `state.md` is rewritten whole, never appended to: the current position only, under about 3,000
  characters, with the history in the journal (2026-11-04: appended sections had grown it to 10,000,
  read at the start of every session).
- **Every run's context is tracked.** At the end of each flow the Lead runs
  `employmentcrew usage --ws <ws> --save`, which reads Claude Code's transcripts for the turn (the
  Lead's start and end context, each subagent's peak and its largest tool results, each checked
  against its role's quiet-run budget) and appends it to `<ws>/evidence/<date>/usage.jsonl`. The
  journal entry for the run ends with one line from it: `context: lead +<k>, <agent> <peak>k, ...`,
  and names any agent over budget with its largest result.
  A standing ruling the owner makes goes into `<ws>/state/decisions.md` the same turn, under that
  day's "Owner decisions of <date>" heading, in their words where they gave them, with a line in each
  `<ws>/knowledge/roles/<role>.md` it binds; a choice for one posting stays in its `fit.md` and the
  log. A durable note about the search (an employer's limit, a trap and its cause) goes in
  `<ws>/knowledge/`, one fact a file, with a row in its `INDEX.md`.
- **Every file has a maker.** A derived file (the map in `AGENTS.md`, `applications/status.md`,
  `profile/linkedin.md`, `resumes/base/<slug>.md`) is regenerated by a function and never edited; every
  other file is what a flow wrote, and `config/layout.yaml`'s `files:` names the flow. `employmentcrew
  workspace verify <ws>` rebuilds the workspace twice in a scratch folder and fails on a file no rule
  names; `workspace apply <ws>` refreshes the derived files in place. A flow that starts writing a new
  kind of file adds its rule to the layout in the same change.
- **The folder's versioning keeps the workspace.** `resolve`'s `vcs` says how: `drive` is kept by
  the sync and needs nothing; `git` means the workspace is committed and pushed with the folder,
  as `commit` and `push` say. Anything still `ask` goes to the owner once, as a survey, and the
  answer is written to `<ws>/state/workspace.yaml` with the date and to the journal. The workspace holds
  personal data, so a push goes only to a private remote the owner names.
- **Uploads stage outside synced folders.** Chrome's `file_upload` cannot read a cloud-synced
  folder such as Google Drive. Stage the file with
  `employmentcrew upload stage <file> <application folder name>`, which copies it to
  the per-user cache (`~/.cache/employmentcrew/upload`, or under `$XDG_CACHE_HOME` when it is set),
  upload from the path it prints, and run
  `employmentcrew upload clear <application folder name>` after Submit.
- **A resume uploads only after `ats_check` passed on that file.** `employmentcrew install`
  adds a PreToolUse hook (`tools/guard.py`) that denies a
  `file_upload` of any PDF named `*Resume*` whose bytes have no passing `ats_check` (each pass is
  recorded by the file's hash, so the staged copy matches), and denies sending, replying,
  forwarding or deleting mail from inside a workspace. A rebuilt PDF needs a fresh check. The hook
  binds in every permission mode.
- **The crew holds how; the workspace holds what.** How to read a board, an API, a careers page
  or Pangram, and every script, timing and URL that takes, is the crew's, in `<crew>`, so any
  owner and any agent running the crew gets it. Which boards and companies an owner reads, their
  queries and filters, and everything a run finds are theirs, in `<ws>`. A recipe found or fixed
  during a run is written into the crew in that run, never left in the conversation or an
  agent's own memory.
- **The crew repository holds no owner data.** Never write a fact, posting, resume, log or scraped
  page into `<crew>`. Changes to the crew itself (skill, flows, config, tools, templates) are
  proposed to the owner as a diff, never committed or pushed by the agent.

## Scheduling

Do not create a scheduled run on your own. If the owner asks for one, offer a daily **Scout** run
with the schedule skill, pointed at their `<ws>`. It only ever surveys; it never applies.
