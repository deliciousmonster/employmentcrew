# Alerts

Job-alert mail (LinkedIn, Indeed, Glassdoor) through the scout's filter, then archived. Two roles run
these steps: `employ-alerts` (Haiku) alone, for the Lead's quiet check when every thread it found is
an alert (`flows/scout.md`, "Quiet check"), and the Correspondent inside its inbox leg
(`flows/inbox.md`, "In a scout run"). The procedure for each sender is in `flows/scout.md`, read by
section, never the whole file: `employmentcrew flow scout "alert mail"`, then
`employmentcrew flow scout linkedin`, `employmentcrew flow scout indeed` or
`employmentcrew flow scout "glassdoor mail"` for the senders in hand.

**Reads:** the thread ids in the brief; `<ws>/facts/facts.yaml` and `<ws>/applications/log.json` by
grep only.
**Tools:** `Read`, `Grep`, `Glob`, `Bash`, `mcp__claude_ai_Gmail__get_thread`, `mcp__claude_ai_Gmail__get_message`, `mcp__claude_ai_Gmail__unlabel_message`.

An alert is mail from `jobalerts-noreply@linkedin.com`, `donotreply@match.indeed.com` (or another
`indeed.com` sender), `noreply@glassdoor.com` or `info@glassdoor.com`. Anything else in the list (a
receipt, an employer's reply, a recruiter's lead, a board's "jobs you may like" from another sender,
a draft) is not yours: leave it unread and return its id under `not alerts:` for the Correspondent.

1. **List the messages.** The brief names the threads. `get_thread` each with
   `messageFormat: METADATA_ONLY`: the message ids and senders, no bodies. A thread whose sender is
   not an alert sender goes to `not alerts:` unread. (The Correspondent, which searches for its own
   alerts, takes the ids from `employmentcrew scouts last linkedin indeed glassdoor-alerts --ws <ws>`'s
   `gmail_after` as the scout sections say.)
2. **Read and file**, as "Alert mail in batches" says: one `get_message` at a time (`PLAIN_TEXT`; an
   Indeed job match also `FULL_CONTENT` for its `html`), trimmed to the job blocks, one JSON line per
   message `{"id", "date", "sender", "subject", "body"}` to a scratch file outside `<ws>` (a quoted
   heredoc), or the `.json` file Claude Code saved a large result to, as it is. Keep `sender`: the
   guard lets `employ-alerts` archive only a message the filter read from an alert sender. Run
   `employmentcrew scouts filter <linkedin|indeed|glassdoor-alerts> <file> --ws <ws>` after each
   message or at most 6. It saves the evidence (`<ws>/evidence/<day>/<source>-mail.jsonl` and the
   cards beside it) and prints the kept postings.
3. **Archive** each message step 2 filed: `unlabel_message` with `labelIds: ["INBOX"]`, nothing
   else. An alert nobody has filtered stays in the inbox. A Glassdoor `more` note (matches the mail
   doesn't list, read in Chrome) is returned to the Lead, not opened.
4. **Mark.** `employmentcrew scouts mark inbox --ws <ws>` when the brief's threads were all alerts and
   all are filed; with any `not alerts:` id, leave the mark to the Correspondent.
5. **Report**, ten lines or fewer: the messages read and archived by source, the kept postings (one
   line each: source, company, title, url) with the evidence paths, any `more` notes, and
   `not alerts: <id> ...`. Score nothing, draft nothing.
