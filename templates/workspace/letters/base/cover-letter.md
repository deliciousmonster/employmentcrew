# Base cover letter

The cover letter each application starts from, as `resumes/base/` is for resumes. Tailor copies
the letter below the line into the posting's folder as `cover-letter.md`, fills every `{{slot}}`
and puts one key phrase from `../../record/letters.yaml` in `{{snippet}}`. Shape and checklist: the crew's `knowledge/voice.md`.

Three short paragraphs, about 120 to 200 words once filled. The letter says, in the owner's own voice,
why they reached out and how their work connects to theirs. It does not tell project stories
(no project or customer detail), and no figures beyond years of experience. The resume carries those.

Never restate the company's problem, product or pitch back to them; they know it, and a letter
that paraphrases the posting reads as generated. Open with the owner's reason for writing.

The letter opens with the same three header lines as the resume it goes with (name in capitals,
the resume's title, the contact line) and closes with "Kindest regards,", the owner's name and the
contact line. Typed into a form, it is pasted from the salutation to the contact line; built as a
file, `build_resume.py --letter --signature <ws>/letters/signature.png` lays it out with a rule
under the header, drops the closing contact line and puts the signature above the name.

Rules for the slots:
- `{{source}}`: where the owner saw the role, plainly ("I saw your ad on Reddit", "I came across
  the opening on your careers page"), from the log's `heard_from` or the scout's source.
- `{{draw}}`: what draws the owner to the company, the technology or the space, in their own words.
  Take it from the owner's answer in this session or from `facts/facts.yaml` `positioning:`; when neither
  says why this company, ask the owner one question before drafting. Never a compliment and never
  a summary of their product.
- `{{bridge}}`: one sentence connecting the owner's own work to their approach, from a positioning
  fact the owner gave (for example how their company solves the parallel problem one layer up).
  Leave it out when the bank holds no such parallel; the paragraph then has two sentences.
- `{{fit}}`: one sentence, opening "That experience has given me the skills this role calls for:"
  and naming the posting's must-have skills the owner's experience covers, as skills, drawn from
  `facts/facts.yaml` `skills:` and `positioning:`. No project or customer names.
- `{{close_topic}}`: their product, team or initiative, named the way they name it.
- If the posting requires something the bank can't support, leave it out of the letter; the gap
  belongs in fit.md and in the owner's answer, not here.

---

{{NAME IN CAPITALS}}
{{the resume's title line}}
{{contact line from facts.yaml person}}

Dear {{company}} hiring team,

{{source}}, and {{draw}}

<!-- Paragraph two: the snippet, then the bridge (when the bank holds one), then the fit
     sentence. Don't restate the resume; they already have it. -->
<!-- {{snippet}}: one key phrase from ../../record/letters.yaml, chosen by `use:`. When the resume
     sent with this letter carries the phrase's clause, pick another so the two documents don't
     share it. -->
{{snippet}} {{bridge}} {{fit}}

I am excited to learn more about {{close_topic}}, and I look forward to scheduling time to discuss how I can help.

Kindest regards,
{{name}}
{{contact line from facts.yaml person}}
