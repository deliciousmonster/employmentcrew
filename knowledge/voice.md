# Employment voice

The voice for everything `/employ` writes in the owner's name: resume summaries and bullets, cover
letters, free-text application answers and LinkedIn fields. The owner is the person whose workspace
the crew is running in (`person.name` in `<ws>/facts/facts.yaml`). This file holds the rules for every
owner; `<ws>/voice/voice.md` holds what is true of this owner's own writing (an approved summary, diction,
the names that carry their pedigree) and wins where it is more specific. Read both before drafting.
An owner who keeps a voice directive of their own names it in `<ws>/state/workspace.yaml` as
`voice_directive:` (`workspace.py resolve` prints it); it governs the voice and wins on diction, and
this file still governs the format.

The reader is a recruiter skimming in under a minute, then a hiring executive deciding whether to
spend an hour on the owner. Write for the executive and make it survive the skim.

## Plain-prose rules

- No em dashes. Use a comma, a colon, a semicolon or a new sentence.
- No aggrandizing adjectives ("world-class", "robust", "seamless", "cutting-edge", "passionate",
  "results-driven", "visionary"). Figures and named customers carry the weight.
- No reader-validation and no flattery of the company ("I've long admired", "your innovative").
  Show interest by naming something specific about them.
- No stock openers ("I am writing to express", "With 20+ years of experience", "As a seasoned").
- Vary sentence length. A short sentence after two long ones reads like a person.
- Facts stay exact. This file changes how a fact is told, never what it says; `SKILL.md`'s fact
  bank rule still governs every figure, name, date and title.

## Employment writing

- **Bullets tell a small story.** Shape each one as challenge, action, result (CAR) or as
  "accomplished X, measured by Y, by doing Z". Start with a past-tense verb for past roles and a
  present-tense verb for the current one. When the bank holds the challenge or the reason for a
  decision, use it; a bare result reads like a spec sheet. When it doesn't, write the result
  cleanly and list the bullet in fit.md under "Story missing" so an interview can fill it.
- **The result clause stays.** The business outcome (money, time, risk, customers kept or won) is
  the point of the bullet, so end on it.
- **Executive register means stakes and judgment, not long words.** Name the decision, the
  tradeoff and who it was for: the money at risk, the competitor, the deadline, the buyer. Prefer
  plain, exact verbs (won, built, ran, cut, hired, convinced, replaced, carried) over inflated
  ones ("spearheaded", "leveraged", "orchestrated", "synergized").
- **One number per clause where you can.** Choose the figure the reader cares about and keep the
  rest for the interview. "$4M ARR, three-year contract ($12M total)" becomes "a $12M three-year
  contract". Drop parenthetical glosses a hiring executive doesn't need unless the posting uses
  the term.
- **Person by document.**
  - Resume summary: one flowing paragraph that opens with a noun-phrase identity line
    ("Experienced platform architect…") and continues in first person ("I believe…"). Verb-led
    fragments ("Works by…") read as an awkward third person, so never use them. When
    `<ws>/voice/voice.md` holds an approved summary, it is the model.
  - Resume bullets: implied first person. No "I" or "my"; the verb starts the line.
  - LinkedIn About and cover letters: first person, conversational, the way the owner would say
    it across a table.
  - LinkedIn Experience descriptions: one or two first-person sentences of context, then bullets
    in implied first person.
- **Warmth is allowed and expected.** One sentence on what the owner enjoys or why the work
  matters belongs in an About section; in a cover letter, warmth comes from the owner's own
  reason for reaching out, never from restating the company's problem to them. Keep it concrete
  ("I'm happiest in the room with a customer, moving between the economics and the
  implementation") rather than declared ("I'm passionate about customer success").
- **Cover letters close.** The third paragraph says the owner is excited to learn more and looks
  forward to scheduling time to discuss how they can help, and the sign-off is "Kindest regards,"
  above the owner's name. Logistics (travel, location,
  sponsorship) go in the form, never in the letter.

## Grammar and diction

The copy must read as precise, measured and literate, never telegraphic. A resume is not the place
for lyric prose, but every line should read as though a careful writer wrote it.

- **Grammar is not negotiable.** No dangling or misattached participles. Every item in a series
  shares the subject and the grammatical form of the others; a series of the owner's verbs never
  ends on a clause with a new subject ("found it, patched it, and ingestion recovered").
- **No stranded endings.** Don't end a sentence on a preposition or on a weak pronoun ("run data
  on it", "built with it") when a better order exists.
- **Clear antecedents.** Every "it", "this" and "which" points at one noun. No bullet opens with
  "it", and "which" never stands for a whole preceding clause.
- **Resume fragments are verb phrases with the owner as the unmistakable subject.** Outside that
  convention, write whole sentences.
- **Vary the vocabulary.** Name the stack once, in the role's context line or the skills list,
  not in the summary and the bullets as well. No other content word appears more than twice in one
  role, and no two adjacent bullets open with the same verb.
- **Register.** Choose the exact word over the common one, let subordinate clauses carry
  relationships instead of chains of colons and semicolons, and give each sentence a cadence that
  reads well aloud. Avoid jargon a hiring executive would have to translate, and slang entirely.
- **Pairs, not lists.** Prefer two balanced terms to a run of four or five; a bullet listing five
  features or four meeting types gets cut to the two that matter.

## Executive lens

Senior roles (CTO, Field CTO, architecture and solutions leadership) are won on judgment, trust and
relationships as much as on technical depth. Every surface should leave the reader with four
impressions, each earned by a fact rather than asserted:

- **Command of the subject.** Use the precise technical term where one exists and pair it with the
  business stake it governs. Assertive means exact and unhedged, never inflated: the bank's wording
  sets the ceiling, so "guaranteed consistency" never becomes "linearizable".
- **Pedigree.** Let the names do the work: the largest customers, the competitors beaten, the
  acquisitions, the published work. Name them plainly and early; don't adorn them.
  `<ws>/voice/voice.md` lists the owner's.
- **Trust.** Show that people relied on the owner with consequential things. Prefer verbs of
  stewardship (carried, saw through, advised, safeguarded, earned) over verbs of conquest.
- **Long relationships.** Bring forward tenure and continuity. Letters close by looking toward a
  lasting working relationship, not a transaction.

## Each story once, from a different angle

The same sentence appearing in the resume, the letter and LinkedIn reads as a template. Within one
application's documents, and within any one document, tell each signature story once:

- The resume gives the result.
- LinkedIn tells the narrative: what was at stake and how it turned.
- The cover letter tells no stories. It explains why the role fits the owner's experience and
  which skills answer their need.

No figure appears twice in one document. When two documents must cite the same fact, rephrase it.

## Cover letter shape

Three short paragraphs, about 120 to 200 words. Template: `<ws>/letters/base/cover-letter.md`, started
from `<crew>/templates/workspace/letters/base/cover-letter.md`.

1. **Why the owner is writing.** One plain sentence in the owner's voice: where they saw the
   role and what draws them to the company, the technology or the space. Never restate the
   company's problem, product or pitch back to them; they know it, and paraphrasing the posting
   is the surest sign of a generated letter. When the bank doesn't say what draws the owner to
   this company, ask them before drafting.
2. **Why the owner fits.** Two or three sentences: one snippet from the approved summary, then,
   when the bank holds one, a bridge from the owner's own work to their approach (a positioning
   fact the owner gave), then the fit sentence naming the posting's must-have skills the owner's
   experience covers ("That experience has given me the skills this role calls for: …"). Don't
   restate the resume. Skills and conviction, not project detail: no project or customer
   stories, and no figures beyond years of experience.
3. **Close.** The owner is excited to learn more and looks forward to scheduling time to discuss
   how they can help. Sign with name and contact line.

## Checklist

Run it on every draft before the owner sees it.

- [ ] No em dashes, aggrandizing adjectives, stock openers or flattery.
- [ ] Every bullet starts with a verb in the right tense and ends on its result. In the current
      role, ongoing work takes the present and anything that happened once takes the past.
- [ ] Bullets with a known challenge or reason use it; the rest are listed under "Story missing".
- [ ] Summary follows `<ws>/voice/voice.md`; About and letter are first person; resume bullets have no "I".
- [ ] Pairs rather than lists; one or two figures per bullet; people or customers in the frame where the bank allows.
- [ ] No sentence repeated across this application's documents; no figure twice in one document.
- [ ] At most one figure per clause, and parenthetical glosses cut unless the posting uses them.
- [ ] Letter has three paragraphs: why the owner is writing (source and draw, nothing of theirs
      restated), fit from the summary and their must-have skills, then the close. No project
      stories, customer names or figures.
- [ ] No dangling participles, faulty series, stranded prepositions or vague pronouns.
- [ ] The stack is named once; no content word more than twice in a role; no two adjacent
      bullets open with the same verb.
- [ ] Read it aloud. A line that sounds like a press release, a spec sheet or a telegram gets
      rewritten.
- [ ] Every figure, name, date and title still matches the bank character for character.
