# Record

**Reads:** `<ws>/facts/facts.yaml`, everything under `<ws>/record/`, `<ws>/state/targets.yaml`, every file in
`<ws>/interviews/`, and `<crew>/knowledge/voice.md` with `<ws>/voice/voice.md`.
**Tools (lead):** `AskUserQuestion`, `Agent`, `SendMessage`; for steps 1 and 9, the tools of
`flows/profile-sync.md`.

The record is the owner's career told once, in one place they can version. The fact bank says what
is true; `record/` says how it is told: every position's bullet library and LinkedIn entries, the
narratives (About, Featured posts, the career history, the stories behind the big deals), the
LinkedIn sections (skills, publications, education, contact) and one spec per base resume. The
LinkedIn profile file and the base resumes are rendered from it, so nobody edits them by hand:

```
facts.yaml  ->  record/ (bullets, narratives, profile, resume specs)  ->  profile/linkedin.md
                                                                       ->  resumes/base/<slug>.md -> PDFs
                                                                       ->  targets.yaml (proposed)
```

`employmentcrew record <command> --ws <ws>` does the mechanics:
`import`, `check`, `render`, `regen [--pdf]`, `stamp <id>|--all`, `tailor <folder>`, `contained <md>` and `upgrade`. Its docstring gives the
file layout. `/employ record` runs the whole cycle below; the other flows run step 9 whenever they
change the record.

1. **Pull in.** Gather every telling of the owner's career the workspace can reach: the live
   LinkedIn profile (**Profile sync** step 1, saved to `evidence/<date>/`), the base resumes, the
   resumes they sent (`applications/*/resume.md`), their cover letters, the resume files at the top of
   `<ws>`, and the interviews. With no `record/` yet, run `employmentcrew record import`, which builds it
   from `profile/linkedin.md` and `resumes/base/*.md` and renders them back unchanged; check that
   `employmentcrew record render` says `same` for every resume before going on.
2. **Analyze.** Run `employmentcrew record check` and read each source against the record:
   - `FAIL`: a figure the bank doesn't hold, a retired claim, a corrected phrasing, a resume
     bullet whose facts LinkedIn never tells, a field over LinkedIn's limit.
   - `STALE`: a fact changed under a bullet or narrative; its wording needs another look.
   - `WARN`: a bullet that cites no facts (link it to the facts it rests on), a narrative still
     in draft, a resume title the scout's `title_include` would miss.
   - Claims a source makes that the record doesn't (a sent resume's bullet, a LinkedIn-only
     detail), and facts the bank holds that no bullet or narrative tells.
   - Where two tellings of one fact disagree (a figure, a date, a role), which is right.
3. **Interview.** Take what the analysis can't settle to the owner, through **Interview** step 2
   (`flows/interview.md`): conflicts first, then facts nothing tells, then gaps against the
   target. Record each answer in the bank the turn it is given.
4. **Augment.** Write the new facts into `facts.yaml` with `source: answer-<date>`; link each
   unlinked bullet to the facts it rests on (`facts: [...]`), and move a confirmed
   "LinkedIn-only" detail into the bank.
5. **Unify.** One telling per claim. Where two bullets say the same thing for different outputs,
   keep both only if they differ for a reason (LinkedIn's fuller detail, a resume's shorter line)
   and both cite the same facts; otherwise merge them and point every output at the survivor.
   Every resume bullet's facts must also be told on LinkedIn (`employmentcrew record check` enforces it).
   A bullet is a short base sentence that stands alone, with optional `clauses:` (`id`, `text`,
   `facts`, `join`, `basis`) that tailored resumes chain onto it ("acme-17 + acme-17-rag").
   LinkedIn and the base resumes use the base sentence; the clauses are added detail, so only the
   base sentence's facts must be on LinkedIn. A new detail a posting asks for becomes a clause
   on the bullet it details, approved and stamped like a bullet, and every later resume may
   choose it. Never grow a bullet by rewording it.
6. **Synthesize.** Write the narratives in `record/narratives/`, each with front matter
   (`id`, `title`, `facts`, `status: draft`):
   - `career.md`: the whole career end to end, one section per position, newest first: what the
     company did, why the owner was there, what they built or changed, and how it led to the
     next role. It is the long form every other telling cuts down from.
   - One story per signature deal or rescue the owner would tell in an interview (situation,
     what they did, the result in the bank's figures).
   - `about.md` and the Featured posts already live here; a rewrite of either starts from
     `career.md`.
7. **Enhance.** Run the `voice.md` checklist over every bullet, intro and narrative, and read
   them as a recruiter for `target.title` would. Rephrase, reorder or drop; never add a claim the
   bank doesn't hold. Keep LinkedIn's limits (headline 220, About 2,600, a description 2,000).
8. **Approve.** Show the owner each change, grouped by output: new and changed bullets, each
   narrative, each LinkedIn section, each resume spec, and any proposal for `targets.yaml`. Survey
   them (multiSelect, one change per option, the recommended first). Apply what they pick, mark
   approved narratives `status: approved`, and stamp what was approved:
   `employmentcrew record stamp <id> ...`. Journal the decisions.
9. **Regenerate.** `employmentcrew record check` must show no FAIL. Then `employmentcrew record regen --pdf` writes each output
   that differs, rebuilds the changed base resumes' PDFs in `<ws>/resumes/base/` and runs `ats_check` on
   each; fix the record and regenerate on any failure. If it reports pending LinkedIn edits,
   publish them with **Profile sync** step 4: the owner approves each field, and each is read back
   and copied into `linkedin.live.md`. Apply the `targets.yaml` changes the owner picked. Update
   `state.md`.

Channels arrange; they never write. Each takes content from the record and lays it out for its
format:
- **LinkedIn**: `profile.yaml`, each position's LinkedIn entry, `about.md` and the Featured
  narratives, rendered to `profile/linkedin.md` and published field by field.
- **Base resumes**: `resumes/<slug>.yaml` choosing bullets and summary sentences, rendered to
  `resumes/base/<slug>.md` and built to PDF.
- **Tailored resumes**: `<application folder>/resume.yaml`, a spec over a base, rendered by
  `employmentcrew record tailor`. ats_check's `record` gate fails any line the record doesn't hold.
- **Cover letters** are the exception: written fresh for each posting from the letter template,
  drawing their key phrases from `record/letters.yaml`.
- **Search**: `targets.yaml` is checked against the resume titles; changes go to the owner.
When a posting needs something new, or an interview it prompts adds a fact, the wording goes into
the record first (approved and stamped), reaches LinkedIn and the bases on regenerate, and only
then is chosen for the tailored resume.

Rules for the record:
- It never holds a claim the bank lacks. A narrative may tell the bank's facts in prose and give
  context ("whose DynamoDB costs were climbing"); context the bank lacks goes to the owner as a
  question, or under "LinkedIn-only facts" in `profile.yaml` until they confirm it.
- A bullet's `basis` is approval: stamp a bullet or narrative only after the owner has approved
  its current wording.
- Changing a fact makes its bullets `STALE`. A flow that edits the bank runs `employmentcrew record check` and
  takes stale wording to the owner before the next regenerate.
- The record is the owner's data. It lives in `<ws>/record/` and is kept by the folder's own
  versioning (`workspace.yaml`); nothing of it goes into `<crew>`.
