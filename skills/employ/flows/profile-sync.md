# Profile sync

**Reads:** `<ws>/facts/facts.yaml`, `<ws>/record/`, `<ws>/profile/linkedin.md`, `<ws>/profile/linkedin.live.md` and
`<crew>/knowledge/voice.md` with `<ws>/voice/voice.md`.
**Tools:** `Read`, `Grep`, `Glob`, `Edit`, `Write`, `Bash`, `mcp__claude-in-chrome__tabs_context_mcp`, `mcp__claude-in-chrome__list_connected_browsers`, `mcp__claude-in-chrome__select_browser`, `mcp__claude-in-chrome__tabs_create_mcp`, `mcp__claude-in-chrome__navigate`, `mcp__claude-in-chrome__get_page_text`, `mcp__claude-in-chrome__read_page`, `mcp__claude-in-chrome__find`, `mcp__claude-in-chrome__computer`, `mcp__claude-in-chrome__form_input`, `mcp__claude-in-chrome__tabs_close_mcp`.
**Tools (lead):** `AskUserQuestion`, `SendMessage`, `mcp__claude-in-chrome__computer`, `mcp__claude-in-chrome__find`, `mcp__claude-in-chrome__javascript_tool`.

The profile editor holds no `javascript_tool`: it reads values back with `read_page` or
`get_page_text`, and the Lead runs any page script (the native `value` setter below) and clicks
each Save.

`facts.yaml` is what is true; `record/` is how it is told; `profile/linkedin.md` is the profile
rendered from the record (`employmentcrew record regen`), and `linkedin.live.md` is the
profile as last read or published. Every run checks for drift, checks facts and reviews the
writing. Every change lands in the record first (the bullet in `history.yaml`, the narrative in
`narratives/`, the section in `profile.yaml`) and reaches `linkedin.md` by regenerating; never
edit `linkedin.md` by hand. With no `record/` yet, run `employmentcrew record import` first.

1. **Check for drift.** Read the live profile one page at a time: the profile page (top card,
   About, Featured, Recommendations, Publications, Education), the contact-info overlay,
   `details/experience/` and `details/skills/`. `get_page_text` on the profile page returns the
   full text of collapsed sections. These pages load lazily; an empty read means "not loaded".
   Scroll with `computer` scroll actions (JS `scrollTo` does not trigger loading); if a details
   page hangs on a spinner, reload. `details/skills/` renders about ten skills per scroll: count
   the `[aria-label="Edit <name> skill"]` links until the total stops growing and matches the
   profile card's count. Save what you read to `<ws>/evidence/<date>/linkedin-<page>.md`, and compare it with
   `linkedin.live.md` and `linkedin.md`, field by field. Skills compare as a set: LinkedIn lists
   newly added skills first while the record keeps its own order, so order alone is no drift
   (2026-10-30), and `record regen` ignores it when it reports pending edits.
   - Where LinkedIn differs from `linkedin.live.md`, the owner edited it there: show both versions
     and ask which wins, one AskUserQuestion option per field. Write the chosen text into the
     record and regenerate; a LinkedIn version the owner rejects becomes an edit to publish in
     step 4.
   - Where `linkedin.md` differs from `linkedin.live.md` and LinkedIn matches the live copy, the
     record changed; that is a pending edit; carry it to step 4.
2. **Check facts.** Run `employmentcrew record check`. Every claim must agree with `facts.yaml` or be listed
   under "LinkedIn-only facts" (`linkedin_only` in `record/profile.yaml`); none may be retired.
   Write any conflict as a proposed fix in the record.
3. **Review the writing.** Work from the record. Read `voice.md` and run its checklist
   on every prose field (headline, About, each Experience description), and read each section as
   a recruiter skimming for the owner's `target.title` in their `target.sectors`. Write the
   rewrites into the record and regenerate. A rewrite rephrases, reorders or drops; it never adds a claim the
   bank or the LinkedIn-only list doesn't hold, and figures stay as the bank writes them. Keep
   each field under LinkedIn's limit (About 2,600 characters, descriptions 2,000). If the
   writing already passes, say so and leave the file alone.
4. **Publish.** Show the owner `diff -u profile/linkedin.live.md profile/linkedin.md` grouped by
   field and survey them (multiSelect, one field per option, the new text in the description).
   Put the fields they don't pick back to the live text in the record and regenerate. Apply the picked fields to
   LinkedIn one at a time: open the edit dialog, set the text, check notify-network is off, and
   stop with the tab id and the Save button's ref; the Lead clicks Save (`SKILL.md`, Roles). Then
   re-read the field and
   compare it with the file character for character. Copy each field into `linkedin.live.md` as it is confirmed. If a save fails or the UI differs
   from what you expect, stop and tell the owner. Stamp the published bullets and narratives
   (`employmentcrew record stamp <id> ...`), update `last_matched` in `record/profile.yaml`, regenerate, copy
   `linkedin.md` to `linkedin.live.md` once every field matches, and journal the fields published. If nothing differs anywhere, say so and stop.
5. **Refresh the source.** The profile is the workspace's primary knowledge source (`knowledge/sources.yaml`, read
   from `linkedin.live.md`): run `employmentcrew knowledge --ws <ws> sync linkedin` once `linkedin.live.md` is
   current, whether this run published or only read.

LinkedIn's quirks:
- Description and headline boxes are DIVs, so `form_input` fails on them. Click the box, press
  cmd+a, then type. `type` can drop characters, so read every typed value back with
  `read_page` before saving. If one is wrong, retype it; if typing keeps dropping characters,
  return it to the Lead, who sets it with the input's native `value` setter and an `input` event
  (`javascript_tool`).
- Adding a position rewrites the headline to "<title> at <company>", and the form has no control
  for it. After adding positions, restore the headline from the file and read it back.
- Dates may be year-only: leave the month select on "Month". Saving a position whose dates are
  year-only can stamp the current month onto them, which also splits a company group. Before
  every Save on such a position, check both month selects read "Month", and read the dates back
  after.
- Description boxes hold paragraphs. Insert new text at a caret placed with a DOM range and
  `document.execCommand('insertText')`; compare the joined paragraph text with the file.
  A DOM-range selection does not survive the `computer` `type` action: the text lands at the
  end of the box (2026-10-15). To replace a phrase, click at the end of its line, press End,
  Backspace its exact length, type the new text, and read the box back.
- Refs go stale when a dialog re-renders; `find` the Save button again right before clicking it,
  or a stale ref can land on a skill chip and tick it.
- Skills: delete from the skill's edit dialog (open it with its `Edit <name> skill` link),
  "Delete skill" at bottom left, then confirm. Add at `/in/<id>/skills/edit/forms/new/`: type the
  name, pick LinkedIn's own entry from the typeahead, then Save. Its spelling may differ from the
  bank's (e.g. "Prometheus.io"); the file records LinkedIn's spelling. A name with no typeahead
  entry saves as typed ("Executive Briefings", 2026-10-15). Linking a skill to positions is
  optional; tick none unless the owner approved it. The dialog pre-ticks "Follow this skill";
  untick it unless the owner wants to follow, and check no checkbox is ticked before Save. The window can resize between actions, so click
  by `find` ref, not by coordinate, in the skill dialogs.
- Every form with a "Share with network" or "Notify network" toggle: set it as
  `person.linkedin_notify_network` in the bank says, and when that is `never`, turn it off before
  Save and never publish a post.
- A position description holds 2,000 characters; the form shows the count under the box
  ("1,956/2,000"). `employmentcrew record check` fails a description over the limit before anything is typed.
- Featured items are posts. Editing one edits the post, which notifies nobody but changes its
  "Edited" label; say so when proposing it.
