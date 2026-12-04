# Tailor

**Reads:** `<ws>/facts/facts.yaml`, `<ws>/record/`, `<ws>/profile/linkedin.md` and
`<ws>/applications/log.json`, and `<crew>/knowledge/voice.md` with `<ws>/voice/voice.md`. The tailor
subagent reads the record and the bank itself.

A tailored resume is an arrangement of the record, never new writing: `<folder>/resume.yaml` names
the base it starts from and the bullets and summary sentences it carries, and `employmentcrew record tailor`
renders it. When the posting needs wording the record lacks, the wording goes into the record
first (step 3), and only then into the resume.
**Tools:** `Read`, `Grep`, `Glob`, `Edit`, `Write`, `Bash`.
**Tools (lead):** `AskUserQuestion`, `SendMessage`, `SendUserFile`, `Agent`.

The tailor reads no web page and holds no browser or web tool. The Lead asks the owner (steps 3
and 6), sends the PDF (step 7), and runs **Profile sync** (`flows/profile-sync.md`) when step 6
publishes.

0. **Start from the scout's trace.** Tailoring starts from a folder the scout has already made:
   `<ws>/applications/<YYYY-MM-DD> <Company> - <Role>/` holding `posting.md`, the employer's own
   posting, traced from any aggregator and saved by **Scout**, "Trace and save each pick"
   (`flows/scout.md`). The tailor has no web tools and doesn't try to find or read a posting: given
   a posting URL or a folder with no `posting.md`, it stops and returns `needs scout trace` with the
   URL, and the Lead runs that scout step first. The folder (`<folder>` below) is also where the
   PDFs sent are kept (`<out>` is the same folder), and the log's `url` is already the employer's.
1. Read `posting.md`, with its "Application questions" section when the scout saved one.
2. The `employ-tailor` role works from the output of
   `employmentcrew brief tailor_resume folder=<folder> workspace=<ws>`, which
   names the owner's base resume, the record and the bank. It writes `resume.yaml` and the
   `resume.md` rendered from it, `keywords.txt` (the posting's must-have terms that the fact bank
   supports) and `fit.md` (strengths, gaps with at most four ranked gap questions, knockouts and
   "Proposed record additions"), and returns 5 lines.
3. **Integrate before tailoring.** Read "Proposed record additions" and "Gaps" in `fit.md`.
   - A gap the posting makes worth closing (a requirement the bank may support but doesn't say)
     goes to the owner as **Interview** step 2 does, one round, only about this posting's
     requirements. The tailor ranks its gap questions by how far each answer would move the fit
     and returns at most four a round; the rest stay in `fit.md` under "Gap questions held", each
     with its rank, for a later round if the first answers leave the fit short. Each answer
     enters `facts.yaml` the turn it is given.
   - Draft the record wording each proposal or answer calls for: the bullet in the position's
     library in `record/history.yaml` (citing its facts), the sentence in `record/summaries.yaml`,
     the skill line in `record/profile.yaml`, and, when the owner wants it on LinkedIn too, its
     place in the LinkedIn entry. Run the `voice.md` checklist on each and show the owner the wording
     with AskUserQuestion (recommended first). Add what they approve, `employmentcrew record stamp` it, run
     `employmentcrew record check` and `employmentcrew record regen`: the base resumes and LinkedIn file pick it up, and a
     LinkedIn change waits for **Profile sync** step 4 (step 6 below).
   - Then send the new ids back to the same `employ-tailor` agent to choose, or add them to `resume.yaml`
     yourself, and render again with `employmentcrew record tailor <folder> --ws <ws>`.
   With nothing proposed, go on.
4. Build and verify. Name the file `<prefix>_<Title>_Resume.pdf`, using the resume's line-2 title
   with underscores (for example `Alex_Example_Field_CTO_Resume.pdf`). Never put the company name or a version number in it:
   `employmentcrew build_resume <folder>/resume.md -o "<out>/<prefix>_<Title>_Resume.pdf"`
   then
   `employmentcrew ats_check "<out>/<prefix>_<Title>_Resume.pdf" <folder>/resume.md --keywords <folder>/keywords.txt`.
   The `record` gate fails any line the record doesn't hold; fix it by choosing a record bullet
   or by step 3, never by editing `resume.md`. `employmentcrew record tailor` also fails a conflict
   with LinkedIn (step 6) and notes each line LinkedIn doesn't tell as `resume-only`.
   The date, company and role go in the folder name, never the file name: the recruiter and the
   ATS see the file name, and the subfolder keeps each sent version beside its posting.
   On any FAIL, send the failing lines back to the same tailor agent. After two rounds, stop and
   show the owner the failures. Then read the resume yourself: the newest role stays first
   (reverse-chronological order never changes), and the bullets chosen meet the posting's
   must-haves in order.
5. If the application takes a cover letter, draft `<folder>/cover-letter.md` yourself from
   `<ws>/letters/base/cover-letter.md`: fill its slots for this posting and put in `{{snippet}}`
   the key phrase from `<ws>/record/letters.yaml` whose `use:` suits the resume's title. The
   letter is the one document written fresh for each posting; it draws its key phrases from the
   record and adds no claim the bank doesn't hold. Then run the `voice.md` checklist on the resume summary, the
   bullets, the letter and any other prose the posting asks for. The letter and the resume must
   not share a sentence.
6. **Align LinkedIn.** The resume never conflicts with `<ws>/profile/linkedin.md` (`SKILL.md`).
   `record tailor` fails a position LinkedIn doesn't list, an employer, title or date range that
   differs from LinkedIn's, the target title shown as a past job title, and a figure that a resume
   line and a LinkedIn line citing the same fact write differently. Fix a conflict in the record,
   never in `resume.md`; when LinkedIn is the side that's wrong, that is **Profile sync**. A line
   LinkedIn doesn't tell is fine and needs no approval: `record tailor` prints it as
   `note  resume-only: <id>`. An older `resume.yaml` may still list `linkedin_exceptions:`; it is
   read and ignored.
   LinkedIn may still gain what the posting surfaced. Check each line of `keywords.txt` against the
   file, and draft an addition for any the profile lacks:
   - Only fact-backed terms: the keyword must already be in `keywords.txt`, which the tailor
     limits to what the bank supports.
   - A tool or skill name becomes a LinkedIn skill, in LinkedIn's own spelling. Anything else is
     worked into the description of the position whose fact backs it, in one clause that reads as
     part of the sentence, in the owner's voice. Never the headline unless they ask; never a list of
     keywords; one placement per term, at most three additions per posting.
   - Additive only. Never remove or reword text that a resume already sent relies on: for each
     `applied` entry in `log.json`, read that folder's `resume.md` and confirm that its titles,
     dates, employers and figures still agree with the file after the edit. Titles, dates and
     figures never change here; a change to those goes through the fact bank and **Profile sync**.
   Write each addition into the record (a skill in `record/profile.yaml`, a clause in the
   bullet or intro in `record/history.yaml`), run `employmentcrew record check` and `employmentcrew record regen`.
   If nothing is missing, say so and go on. In a delegated run, write proposals to fit.md
   under "Proposed LinkedIn additions" and publish nothing. Otherwise publish with **Profile sync** step 4
   (`flows/profile-sync.md`): the owner approves each field, and each is read back after saving.
7. Send the owner the PDF with SendUserFile, along with the fit summary, anything the bank could not
   support and what step 6 added to LinkedIn. Ask whether to prepare the application; on yes, run
   **Apply** (`flows/apply.md`). In a delegated run, go straight to Apply. Log the posting as
   `tailored` with its folder and PDF, and journal it.
