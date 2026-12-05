# Onboard

**Reads:** `<ws>/README.md` and `<crew>/knowledge/voice.md`; the resume reaches the Lead through the onboarding
interview's draft request, not a file read.
**Tools (lead):** `AskUserQuestion`; in step 2, if the owner offers their LinkedIn profile, the
tools of **Profile sync**.

Onboard turns a folder with a resume in it into a workspace the other flows can run from. It runs
when `/employ` finds no fact bank, and again with `/employ onboard` to fold in a newer resume. It
writes only inside `<ws>`.

1. **Run the onboarding interview.** `<crew>/interviews/onboard.yaml` is the whole of onboarding's data: the
   resume to start from (the newest resume-like file at the top of `<ws>` is the default), its text (read by a
   function: pdftotext for a PDF, the paragraphs of a .docx, the file itself otherwise), the fact bank drafted from
   that text, then the settings only the owner can give: the name, the email resumes carry, the location, work
   authorization and sponsorship, the target title, the titles to look for and to skip, where the work may be, the
   lowest fit score, and how the crew reads their mail, each defaulting to what the drafted bank already says. The
   resume and bank questions ask only in a workspace whose bank holds no roles yet; a newer resume folds into an
   existing bank through **Record**, never by redrafting it. Relay it:
   - `employmentcrew workspace interview <ws> next` prints the next question as JSON. Ask it with AskUserQuestion,
     the default first, marked "(Recommended)", then `employmentcrew workspace interview <ws> answer <id> "<answer>"`
     (no answer takes the default), until `next` prints `done`.
   - When it prints `"kind": "draft"` (the bank), its `prompt` is the drafting brief and the resume's text: write the
     bank it asks for yourself, as YAML, and give it with `answer bank -` on stdin. Draft only what the resume says:
     every figure as it writes it, each bullet one fact with `source: resume-<file>`; never work authorization,
     sponsorship, clearance, travel, salary or EEO answers. The engine runs `employmentcrew facts check`'s rules on
     it and prints any problem; fix it and answer again.
   - `"kind": "confirm"` shows the owner the checked bank (`draft`): summarize it (roles, facts per role, education,
     skills) and ask whether it is right. On yes, `answer bank --accept`; on a correction, `answer bank --redo
     "<their note>"` and draft again, or answer with the corrected YAML.
   Then `employmentcrew workspace onboard <ws>` writes every answer into `facts/facts.yaml` (keeping the template's
   comments), `state/targets.yaml` and `state/workspace.yaml`. The answers stay in `state/onboard.yaml`, their
   provenance in `state/onboard.answers.yaml` and each draft in `state/onboard.replies.yaml`, so the same resume and
   the same answers onboard a folder to the same bytes, a re-run asks only what changed, and `employmentcrew
   workspace extract <ws>` reads the same answers back out of any workspace. Save the resume's text to
   `<ws>/evidence/<date>/resume-<file>.md` from the answers' `resume.text`. With no resume in the folder, ask the
   owner for a path (answer `resume` with it) or for permission to build the bank from **Interview** alone.
2. **Confirm what the interview doesn't hold.** What only the owner can answer and the person in the session can't
   (an operator onboarding for them) goes into the bank as questions (`employmentcrew facts ask`), as **Interview**
   step 2 says, never into the SDLC `interview.md`. Run `employmentcrew facts check --ws <ws>` after any hand edit.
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
3. **Write the voice and base documents.**
   - Base resume: `<ws>/resumes/base/<slug of target.title>.md`, in the plain-text format of
     `<crew>/tests/fixtures/workdir/resumes/base/field-cto.md`, built from the bank.
     The summary keeps the owner's own wording where the resume has one. Build and check it as
     **Resume** step 3 does, and send the owner the PDF.
   - `<ws>/voice/voice.md`: once the owner approves the summary, quote it under "Approved summary" with
     the date, and note what it shows about their diction and the names that carry their pedigree.
   - `<ws>/record/letters.yaml`: one key phrase per resume title, taken from the approved
     summary, each citing its facts. The letter template in `<ws>/letters/base/` keeps only the
     shape and slots.
4. **Build the record.** Run `employmentcrew record import --ws <ws>`
   once the base resume (and `profile/linkedin.md`, if LinkedIn was read) exist; it builds
   `record/` from them and renders them back unchanged. From then on edits go to the record,
   and `/employ record` unifies the rest of the owner's material into it.
5. **Close.** Write `<ws>/state/state.md` (what the bank holds, what is still unconfirmed, what is next)
   and `<ws>/journal/<date>.md`. Then offer the next flow: **Scout** when `targets.yaml` has
   queries, **Interview** when the bank is thin, **Profile sync** when LinkedIn hasn't been read.
