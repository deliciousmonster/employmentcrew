# Onboard

**Reads:** `<ws>/README.md`; the resume, the bank and the drafts reach the Lead through the onboarding interview's
questions, not file reads.
**Tools (lead):** `AskUserQuestion`; in step 3, if the owner asked for their LinkedIn profile to be read, the tools
of **Profile sync**.

Onboard turns a folder with a resume in it into a workspace the other flows can run from. It runs when `/employ`
finds no fact bank, and again with `/employ onboard` to fold in a newer resume. It writes only inside `<ws>`, and
the Lead's part is relaying questions: every answer, draft and file comes from `<crew>/interviews/onboard.yaml`,
its three prompts (`interviews/prompts/bank.md`, `base_resume.md`, `voice.md`) and `employmentcrew workspace onboard`.

1. **Relay the onboarding interview.** It asks, in order: the resume to start from (the newest resume-like file at
   the top of `<ws>` is the default), then reads its text; the fact bank drafted from that text; the owner's name,
   email, location, work authorization and sponsorship, target title, the titles to look for and to skip, where the
   work may be, the lowest fit score and how the crew reads their mail; the sectors, travel and the position they
   are building toward; whether to read their LinkedIn profile now; then the base resume drafted from the bank, and
   their voice and the cover letters' key phrase drawn from its approved summary. The resume, bank and document
   questions ask only in a workspace whose bank holds no roles yet; a newer resume folds into an existing bank
   through **Record**, never by redrafting it.
   - `employmentcrew workspace interview <ws> next` prints the next question as JSON. Ask it with
     AskUserQuestion, the default first, marked "(Recommended)", then `employmentcrew workspace interview <ws>
     answer <id> "<answer>"` (no answer takes the default), until `next` prints `done`.
   - `"kind": "draft"`: its `prompt` is the brief and everything it may draw on. Write what it asks yourself and
     give it with `answer <id> -` on stdin. Draft only what the sources say: every figure as written, never work
     authorization, sponsorship, clearance, travel, salary or EEO answers. The engine runs the question's check
     (`questions check`'s rules on the bank; every resume figure in a fact; each key phrase citing the bank's facts) and
     prints any problem; fix it and answer again.
   - `"kind": "confirm"`: show the owner the checked draft (`draft`), summarized for the bank and whole for the
     resume and the voice, and ask whether it is right. On yes, `answer <id> --accept`; on a correction, `answer <id>
     --redo "<their note>"` and draft again, or answer with the corrected text.
   - With no resume in the folder, ask the owner for a path (answer `resume` with it).
2. **Write it.** `employmentcrew workspace onboard <ws>` writes every answer into `facts/facts.yaml` (the template's
   comments kept), `state/targets.yaml`, `state/workspace.yaml`, `resumes/base/<title>.md`, `voice/voice.md` and
   `record/letters.yaml`, files the resume it started from under `context/`, then builds `record/` from the base
   resume. The answers stay in `state/onboard.yaml`, their
   provenance in `state/onboard.answers.yaml` and each draft in `state/onboard.replies.yaml`, so the same resume and
   the same answers onboard a folder to the same bytes, and a re-run asks only what changed. Run `employmentcrew
   questions check --ws <ws>` after any hand edit to the bank.
3. **Hand off what the owner does themselves.** When the mail answer is `imap`, run `employmentcrew mail setup --ws
   <ws> --address <address>`: the owner types the app password into the macOS dialog it opens (or the console's
   **Connect email** form). Never ask for a password, or type one. When they asked for LinkedIn to be read, run
   **Profile sync** step 1. What only the owner can answer and the person in the session can't goes into the bank
   as questions (`employmentcrew questions ask`), never into `sdlc/interview.md`.
4. **Close.** Write `<ws>/state/state.md` (what the bank holds, what is still unconfirmed, what is next) and
   `<ws>/journal/<date>.md`. Then offer the next flow: **Scout**, whose first run surveys the sources and companies
   to read; **Resume** to build the base resume's PDF; **Interview** when the bank is thin.
