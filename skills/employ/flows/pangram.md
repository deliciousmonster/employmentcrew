# Pangram

**Reads:** the document to check (a resume, cover letter, candidate materials, a LinkedIn field),
its application folder's earlier `pangram-*.md` reports, and `<ws>/voice/voice.md`.
**Tools:** `Read`, `Grep`, `Glob`, `Edit`, `Write`, `Bash`, `mcp__claude-in-chrome__tabs_context_mcp`, `mcp__claude-in-chrome__list_connected_browsers`, `mcp__claude-in-chrome__select_browser`, `mcp__claude-in-chrome__tabs_create_mcp`, `mcp__claude-in-chrome__navigate`, `mcp__claude-in-chrome__find`, `mcp__claude-in-chrome__form_input`, `mcp__claude-in-chrome__computer`, `mcp__claude-in-chrome__get_page_text`, `mcp__claude-in-chrome__tabs_close_mcp`.
**Tools (lead):** `AskUserQuestion`, `SendMessage`.

Some employers screen what candidates write with an AI-text detector; Pangram is the one seen so
far, at an employer whose published process discourages LLM-written prose. This flow checks any text
the crew prepares, or the owner writes, against Pangram in the owner's own account, records each
run beside the document, and marks the passages it reads as AI so the owner can rewrite them. It
runs on `/employ pangram <file>`, and Tailor and Apply offer it before a letter, an essay answer
or a materials document goes out (one question: "Check it against Pangram first (Recommended)",
"Send as it is").

1. **Prepare.** `employmentcrew pangram prepare <doc.md>` strips every HTML comment (an earlier run's markers
   included) and the contact line, writes the text to paste beside the document as
   `<stem>.pangram.txt`, and prints the word count and the credits it costs, one per 100 words.
   A document with no markdown source (a PDF the owner sent) is first extracted with
   `pdftotext -layout`.
2. **Check the account.** A signed-out session showed 20 credits on 2026-10-22,
   and a 7,000-word materials document costs about 70. Open `https://www.pangram.com/dashboard` in a new tab and
   read the credit balance. Signing in, the Cloudflare "Verify you are human" box and buying
   credits are the owner's; ask, and wait. When the text costs more than the balance, say so and
   ask whether to run it in parts.
3. **Run it.** In the dashboard, open Text Detection, put the prepared text in the "Text to check
   for AI" box (`form_input`; not the Upload tab), and click Check for AI. A run spends the
   owner's credits, so it waits on their word like any outward act; a standing instruction to
   re-run on every edit of one document covers that document
   until they withdraw it.
4. **Read the result.** `get_page_text` on the result page. Write each segment as one JSON line,
   `{"n", "label", "confidence", "words", "text"}`, to `<folder>/pangram-<doc>-<date>-<run>.jsonl`,
   where `<folder>` is the document's application folder (or `<ws>/evidence/<date>/` for a
   document that has none) and `<run>` counts this document's runs. Then
   `employmentcrew pangram report <that file> --run <run> --verdict "<Pangram's headline and percent>" --doc <name>`
   and save its output as `<folder>/pangram-<doc>-<date>-<run>.md`, with a line on what changed
   since the last run and the credits left.
5. **Mark the document.** `employmentcrew pangram mark <doc.md> <segments.jsonl> --run <run>` replaces the old
   run's markers with this one's: `<!--pangram <run> AI <confidence> <N>w-->…<!--/pangram-->`
   around each flagged span, invisible in the rendered document. It prints the segment numbers it
   could not place; mark those by hand. A document the owner signed or sent is never edited; mark
   a copy.
6. **Report and stop.** Tell the owner the verdict, the flagged spans by paragraph, and the
   credits used. Rewriting is theirs:
   - What cleared Pangram in 2026-10 was the owner's own rewriting. A model rewrite of a sentence
     inside the owner's paragraph sometimes cleared; a model rewrite of a whole paragraph dragged
     the owner's neighbouring sentences into an AI reading. Don't rewrite a flagged paragraph
     unless the owner asks, and then one sentence at a time.
   - A resume in the conventional executive register (no "I", no contractions, verb-first
     bullets) read human; the same facts drafted in the owner's essay hand read as AI. Bullets
     and summaries take the register `voice.md` gives them.
   - When a document reaches the owner's bar (Human Written, 100%, was the bar the first time), and they approve
     it, its new wording flows back the usual way: facts first, then the record, LinkedIn and the
     base resumes (`SKILL.md`, "The record is the one telling").
7. Journal the run and its credits in `<ws>/journal/<date>.md`.
