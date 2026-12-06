# Interview

**Reads:** `<ws>/facts/facts.yaml`, `<ws>/profile/linkedin.md`, the owner's base resume,
`<ws>/state/targets.yaml`, `<crew>/knowledge/voice.md` with `<ws>/voice/voice.md`, the bank's `questions:`
(`employmentcrew questions questions --ws <ws>`), and every file in `<ws>/interviews/`, so nothing the owner already
answered, or still has waiting, is asked again.
**Tools (lead):** `AskUserQuestion`.

The interview finds what the bank doesn't yet say about the owner and asks them for it. The
position it builds toward is `interview_focus:` in `targets.yaml`, with `target:` and
`positioning:` in the bank; without an `interview_focus`, ask for one in the first round. Every
question serves that position or the job search behind it.

1. **Find the gaps.** Map each fact in the bank to the parts of the position. Then list what is
   thin:
   - Facts with no figure where one probably exists (throughput, latency, cost, scale, team size,
     deal size, adoption).
   - Work that touches the position's domain but doesn't say so, or names it with no workload,
     system or outcome.
   - Anything `interview_focus:` asks about by name.
   - Entries under "LinkedIn-only facts" in `profile/linkedin.md` that the owner could confirm into the
     bank.
   - Skills on LinkedIn or in the bank that no fact demonstrates, and posting terms from recent
     `keywords.txt` files that the bank can't support.
   - Proof outside the resume: talks, posts, open source, advisory roles, references.
   Rank the gaps by how much each would move a search for `target.title` in `target.sectors`.
   A gap the bank already asks about in `questions:` is not a new gap; one the owner has answered there is
   step 3's to file.
2. **Ask, in rounds, or leave the questions in the bank.** When the owner isn't in the session (an operator
   runs it, or the owner stops before the gaps run out), each gap left becomes a question in the bank, for the
   owner to answer in the console:

   ```bash
   employmentcrew questions ask --ws <ws> --about <role id, or person.<field>, education, target, positioning, skills> --question "<one question>" --why "<what an answer adds>"
   ```

   One question per entry, about one thing: "How large was your team at Moxie?" and "What were your titles at
   Moxie?" are two entries, never one question with six parts. Write it to the owner in the second person, in
   words they'd use, and put what a yes changes in `--why`. A career question never goes in the SDLC
   `interview.md` at the workspace root: that file holds questions about the search itself (its brief and
   requirements), and an open entry there holds the whole search at the interview stage. With the owner in the
   session, ask in rounds:
 Each round is one AskUserQuestion call with up to four questions, the
   highest-ranked gaps first. For every question:
   - The question names the gap and ends with what a yes leads to, e.g. "Is the platform's CI/CD
     run by agents today? Yes adds an agentic-operations bullet and a LinkedIn skill."
   - Header: the topic in 12 characters or fewer.
   - Two to four options, each a concrete answer you think likely from the bank's context, the
     most likely first and labelled "(Recommended)". Each description says what that answer
     changes (which bullet, which LinkedIn field, which target query). Options are guesses for
     the owner to confirm, never facts; nothing enters the bank until they pick or write it.
   - The owner adds detail in the "Other" field or in notes. Ask for figures there when the gap is a
     missing number.
   - Use multiSelect only where answers can coexist (which AI workloads, which clouds).
3. **Record each round before the next, and file what the owner answered in the console.** Each bank question
   with `state: answered` is the owner's words, verbatim; turn them into facts exactly as an answer given here,
   then run `employmentcrew questions file --ws <ws> <id> --facts <fact ids>`, which moves the question and its answer
   to `<ws>/interviews/<date>.md` with the facts it became. A question an answer here has made moot goes the same
   way with `employmentcrew questions withdraw --ws <ws> <id> --why "<why>"`. For an answer given in this session: Write each confirmed answer into `facts.yaml` as a new
   fact or an edit to one, with `source: answer-<date>` and keywords. Anything not yet true
   (planned, in progress) gets `status: planned` and a `note:` saying resumes may describe it
   only as work in progress. Append the round to `<ws>/interviews/<date>.md`: each question, the
   owner's answer and notes, and the improvement it unlocks. If an answer contradicts a fact, a retired
   claim or a resume already sent (`applied` entries in `<ws>/applications/log.json`), say so and ask which stands
   before writing anything.
   A round prompted by one posting's requirements (**Tailor** step 3) runs the same way. Its
   answers go into the bank, then into the record as bullets or sentences the owner approves,
   and only then into the tailored resume, which chooses them from the record.
4. **Stop** when the owner says so or the gaps run out; offer another round after each one with a
   Continue / Stop question. Then propose the changes, each as one survey option:
   - Bullets and narratives: new or sharper bullets in `record/history.yaml`, citing the new
     facts, and the narratives they change, in the owner's voice (`voice.md` and
     `<ws>/voice/voice.md`), each with the outputs it goes to (LinkedIn entries, resume specs).
   - Run `employmentcrew record check`: answers that changed a fact leave its bullets `STALE`; propose their
     new wording too. Then `employmentcrew record regen --pdf` (**Record** step 9) rebuilds the bases, and
     the LinkedIn edits are published with **Profile sync** step 4; the owner approves each field.
   - Targets: queries or sectors in `targets.yaml` the answers open up.
   Apply only what the owner picks; journal the round and update `state.md`.
