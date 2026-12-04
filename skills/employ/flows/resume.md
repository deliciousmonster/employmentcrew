# Resume

**Reads:** `<ws>/facts/facts.yaml`, `<ws>/record/` (`history.yaml`, `profile.yaml` and the spec in
`resumes/`), and `<crew>/knowledge/voice.md` with `<ws>/voice/voice.md`.
**Tools:** `Read`, `Grep`, `Glob`, `Edit`, `Write`, `Bash`.
**Tools (lead):** `AskUserQuestion`, `SendUserFile`.

`/employ resume <title>` builds a general resume for a job title, with no posting behind it:
`resume cto`, `resume field cto`, `resume solution architect`. Each title keeps its own spec in
`<ws>/record/resumes/<slug>.yaml` (title, summary, the bullet ids per position, skill lines);
`employmentcrew record regen` renders it to `<ws>/resumes/base/<slug>.md`, which nobody edits by hand. A resume for a
specific posting goes through **Tailor** instead.

1. **Name the title.** Write it the way the industry does, and derive the slug from it:
   `cto` → CTO (`cto`); `field cto` → Field CTO (`field-cto`); `solution architect` or
   `solutions architect` → Solutions Architect (`solutions-architect`). With no title, use
   `target.title` from the bank.
2. **Refresh or draft the base.**
   - If `record/resumes/<slug>.yaml` exists, run `employmentcrew record check`: titles, dates and figures must
     match the bank, every bullet's facts must be told on LinkedIn, and each fact's `note:` holds
     (for example which role a fact belongs to). Fix what has drifted in the record and list each
     fix.
   - If it doesn't exist, copy the nearest spec in `record/resumes/` (or, in a new workspace,
     `employmentcrew record import` the owner's existing base first) and rewrite its `title` and `summary`.
     The title is line 2 of the rendered resume. The summary and the order of facts aim at that title: a CTO reads for
     platform architecture, engineering teams and what the current venture runs on; a Solutions Architect for discovery,
     POCs, designs and customer outcomes; a Field CTO for competitive evaluations, deals and
     executive work. Past titles and dates never change to fit the target.
   - Choose and order bullets from the record's library (`history.yaml`). A bullet that needs
     new wording becomes a new bullet in the library, citing its facts, approved by the owner and
     stamped. It may tell what LinkedIn leaves out; `employmentcrew record check` fails the base only
     where it conflicts with LinkedIn (a position, employer, title, date range or same-fact figure).
     Run the `voice.md` checklist on the summary and the bullets.
3. **Build and check.** `employmentcrew record regen --pdf` renders the base, builds its PDF beside it in
   `<ws>/resumes/base/` and runs `ats_check`. By hand: `<out>` is `<ws>/resumes/base/` (a refresh overwrites the PDF). Then
   `employmentcrew build_resume <ws>/resumes/base/<slug>.md -o "<out>/<prefix>_<Title>_Resume.pdf"`,
   with the title's spaces as underscores, and
   `employmentcrew ats_check "<out>/<prefix>_<Title>_Resume.pdf" <ws>/resumes/base/<slug>.md`.
   On a FAIL, fix the record and regenerate. After two rounds, stop and show the owner the failures.
4. **Deliver.** Send the owner the PDF with SendUserFile. Say whether the base is new or what the refresh
   fixed, and name any part of the title's usual profile the bank can't support. Journal the
   change and update `state.md`.
