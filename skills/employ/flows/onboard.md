# Onboard

**Reads:** `<ws>/README.md`, `<ws>/facts/facts.yaml` and `<ws>/state/targets.yaml` as `employmentcrew workspace init` left
them, `<crew>/knowledge/voice.md`, and the resume files `employmentcrew workspace resolve` listed at the top of
`<ws>`.
**Tools (lead):** `AskUserQuestion`; in step 3, if the owner offers their LinkedIn profile, the
tools of **Profile sync**.

Onboard turns a folder with a resume in it into a workspace the other flows can run from. It runs
when `/employ` finds no fact bank, and again with `/employ onboard` to fold in a newer resume. It
writes only inside `<ws>`.

1. **Read the resume.** Take the newest resume-like file in `<ws>` (ask with AskUserQuestion
   when there are several, newest first). Extract its text: `pdftotext -layout` for a PDF, the
   docx skill's reader for a Word file, the file itself for text or Markdown. Save the text to
   `<ws>/evidence/<date>/resume-<file>.md`. With no resume in the folder, ask the owner for a path
   or for permission to build the bank from an interview alone.
2. **Draft the bank.** Fill `<ws>/facts/facts.yaml` from the resume: `person:` (name, location, email,
   phone, LinkedIn), each role with its company, dates and titles, each bullet as a fact with an
   `id`, `source: resume-<file>` and keywords, then `education:`, `publications:` and `skills:`.
   Copy figures exactly as the resume writes them. Leave out anything the resume does not say:
   work authorization, sponsorship, clearance, travel, salary and EEO answers come only from the
   owner. On a re-run, add only what the bank lacks and list each conflict with an existing fact
   instead of changing it.
3. **Confirm with the owner.** The settings only the owner can give are an interview, not prose:
   `<crew>/interviews/onboard.yaml` asks for the name, the email resumes carry, the location, work
   authorization and sponsorship, the target title, the titles to look for and to skip, where the work
   may be, the lowest fit score, and how the crew reads their mail, each with what the drafted bank
   already says as its default. Relay it: `employmentcrew workspace interview <ws> next` prints the
   next question as JSON; ask it with AskUserQuestion (the default first, marked "(Recommended)"), then
   `employmentcrew workspace interview <ws> answer <id> "<answer>"` (no answer takes the default) until
   `next` prints `done`. Then `employmentcrew workspace onboard <ws>` writes every answer into
   `facts/facts.yaml`, `state/targets.yaml` and `state/workspace.yaml`. The answers stay in
   `state/onboard.yaml` with their record beside it, so a re-run asks only what changed, and
   `employmentcrew workspace extract <ws>` reads the same answers back out of any workspace.
   What only the owner can answer and the person in the session can't (an operator onboarding for them)
   goes into the bank as questions, as **Interview** step 2 says, never into the SDLC `interview.md`.
   Then survey in rounds of up to four questions, as **Interview** step 2 does, for what the interview
   doesn't hold:
   - The sectors (`target.sectors`), travel, and the position the owner is building toward
     (`interview_focus:`).
   - Any fact the resume states loosely (a range, "several", a figure without its unit), and any
     claim the owner would no longer make, which goes under `retired:` with the reason.
   - Where to look: the sources in the crew's catalog and the companies in `state/companies.yaml`, surveyed as **Scout** step 0
     does and written with `employmentcrew scouts select`.
   - Whether their LinkedIn profile should be read into `profile/linkedin.md` now (**Profile
     sync** step 1 does the reading; it saves both `linkedin.md` and `linkedin.live.md`).
   Write each answer with `source: answer-<date>` the turn it is given.
   - When the interview's mail answer is `imap`, the owner enters the app password themselves, in one of
     two places the agent can't see: the console's **Connect email** form, or the macOS dialog that
     `employmentcrew mail setup --ws <ws> --address <address>` opens when the agent runs it. Never ask
     for the password, or for any password, in the conversation, and never type one anywhere. Setup
     logs in once before it keeps anything, and the password goes to the Keychain, never to a file, so
     the workspace stays safe to commit or sync.
4. **Write the voice and base documents.**
   - Base resume: `<ws>/resumes/base/<slug of target.title>.md`, in the plain-text format of
     `<crew>/tests/fixtures/workdir/resumes/base/field-cto.md`, built from the bank.
     The summary keeps the owner's own wording where the resume has one. Build and check it as
     **Resume** step 3 does, and send the owner the PDF.
   - `<ws>/voice/voice.md`: once the owner approves the summary, quote it under "Approved summary" with
     the date, and note what it shows about their diction and the names that carry their pedigree.
   - `<ws>/record/letters.yaml`: one key phrase per resume title, taken from the approved
     summary, each citing its facts. The letter template in `<ws>/letters/base/` keeps only the
     shape and slots.
5. **Build the record.** Run `employmentcrew record import --ws <ws>`
   once the base resume (and `profile/linkedin.md`, if LinkedIn was read) exist; it builds
   `record/` from them and renders them back unchanged. From then on edits go to the record,
   and `/employ record` unifies the rest of the owner's material into it.
6. **Close.** Write `<ws>/state/state.md` (what the bank holds, what is still unconfirmed, what is next)
   and `<ws>/journal/<date>.md`. Then offer the next flow: **Scout** when `targets.yaml` has
   queries, **Interview** when the bank is thin, **Profile sync** when LinkedIn hasn't been read.
