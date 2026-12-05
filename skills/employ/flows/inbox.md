# Inbox

The Correspondent's flow: keep `log.json` true to the owner's mail. Brief:
`python3 employmentcrew brief check_inbox workspace=<ws>`.

**Reads:** `<ws>/applications/log.json`, `<ws>/facts/facts.yaml` (`person:` and `form_answers:`),
`<ws>/voice/voice.md` and `<crew>/knowledge/voice.md` before drafting.
**Tools:** `Read`, `Grep`, `Glob`, `Edit`, `Write`, `Bash`, `mcp__claude_ai_Gmail__search_threads`, `mcp__claude_ai_Gmail__get_thread`, `mcp__claude_ai_Gmail__get_message`, `mcp__claude_ai_Gmail__list_drafts`, `mcp__claude_ai_Gmail__create_draft`, `mcp__claude_ai_Gmail__unlabel_message`.

`unlabel_message` removes `INBOX` only, to archive (step 5). Never `send_message`, `reply`,
`forward`, another label, spam or trash tool.

0. **Mail over IMAP.** When `state/workspace.yaml` has `mail: source: imap`, read the mail with the
   crew's own tool instead of the connector: `employmentcrew mail pull --ws <ws> > <file>` runs step 2's
   searches itself (same `--since` and `--all`) and writes one message per line, and step 3 files
   that file as it stands. It is read-only: archiving (step 5) and drafts (step 7) still go through
   the connector when one is on, and are left for the owner when none is. `employmentcrew mail check
   --ws <ws>` shows what a run would file without writing anything. A login failure means the app
   password was revoked or changed: ask the owner to use **Connect email** in the console again;
   never ask for the password.
1. **Check the account.** The connector must be signed in to the bank's `person.email`; the
   `toRecipients` of the first thread say which account it is. If it is another account, stop and
   ask the owner to reconnect Gmail; mail for the owner may also land in a retired address the
   bank lists, which the connector cannot read.
2. **Search.** `employmentcrew inbox query --ws <ws>` prints the
   Gmail queries, one per line: mail from hiring systems or naming an open application's company,
   since two days before the newest mail the log has filed (the last run), with job-alert senders
   left out; that is the scout's mail. `--since <date>` sets the day; `--all` goes back to the
   oldest open application, for a deliberate sweep only. An unscoped run (from 2026-04-09, with
   names like "google" and "alice") overflowed the Correspondent's context before it filed anything
   (2026-11-04); scoped, the same day's names query returned 2 threads. Senders and company names sit in separate OR groups
   of at most 15 terms, because the Gmail connector silently drops the `after:` date from a longer
   group and the `from:` terms from a mixed one. Run `search_threads` on each line, `pageSize` 50,
   `view: THREAD_VIEW_SUMMARY`, following `nextPageToken` until it is empty, and merge the threads
   by id. Append each page to the scratch file of step 3 as it comes rather than holding the pages
   in the conversation. Past about 60 threads, file what you have (steps 3 to 5) and say how many
   remain; read threads with `get_thread` one at a time, `PLAIN_TEXT`, only those step 3 names.
3. **File.** Write the messages, one JSON object per line (`id`, `date`, `sender`, `subject`,
   `snippet`, `toRecipients`, as `search_threads` returns them; a whole thread object works too),
   to a scratch file, and run `employmentcrew inbox match --ws <ws> --table < <file>`. Each line is date, company,
   role, kind (`confirmation`, `code`, `rejection`, `assessment`, `interview`, `offer` or
   `message`), `check`, subject and next step. Replace a security code in a snippet with `[code]`
   before writing it; codes are never kept.
   - `check`: the company has two open applications the message doesn't tell apart, or it matched
     on the role alone (a board under a parent's or a new name). Read the thread with `get_thread`
     (`PLAIN_TEXT`) and file it by hand.
   - `?`: a hiring system's mail matches no application in the log. It is an application sent
     outside the crew, or a company renamed. Tell the owner; add it to the log only with their
     word. When they rule it spam, add the sender to `<ws>/state/workspace.yaml` under
     `inbox: ignore_senders:` and the matcher skips that sender from then on.
   - The keyword kind is a first guess, made from the subject and snippet alone. Read every
     `rejection`, `assessment`, `interview`, `offer` and `message` thread in full before you report
     it, and any receipt whose subject says "Update". Where the body says otherwise, add `"kind"` to
     that message's line in the scratch file and the matcher keeps it. A `message` that asks nothing
     of the owner (an EEO-survey invitation, an interview-process guide) is a `notice`.
4. **Write the log.** Re-run with `--apply` once the kinds are right. It adds each message to the
   application's `emails`, sets `confirmed`, and moves `status` to `rejected <date>`,
   `assessment <date>`, `interviewing <date>` or `offer <date>`. It skips `check` and `?` lines;
   edit those applications' entries yourself. The write also rebuilds `<ws>/applications/status.md`,
   the tracker of every position applied for; after a hand edit to the log, rebuild it with
   `employmentcrew tracker --ws <ws>`.
5. **Archive.** `employmentcrew inbox archive --ws <ws>` lists the mail the log now holds that the owner doesn't
   need to act on: receipts and security codes by default, plus any kinds `<ws>/state/workspace.yaml`
   names under `inbox: archive:` (an owner who wants only next steps in the inbox lists
   `[confirmation, code, rejection, notice]`). Archive each with `unlabel_message`
   (`labelIds: ["INBOX"]`), then record them with `employmentcrew inbox archived --ws <ws> <id> ...`. Mail is
   archived only after step 4 has written it to the log, which is where it stays filed; interviews,
   assessments, offers, messages that ask for something and anything unmatched stay in the inbox.
   Job-alert mail the scout has read is archived the same way, each sender against its own
   evidence file: `in:inbox from:jobalerts-noreply@linkedin.com` against
   `<ws>/evidence/*/linkedin-mail.jsonl`, `from:donotreply@match.indeed.com` against
   `indeed-mail.jsonl`, and `from:(noreply@glassdoor.com OR info@glassdoor.com)` against `glassdoor-alerts-mail.jsonl`.
   Archive each whose id appears there; an alert nobody has read stays (in `/employ inbox` the
   Lead starts `employ-alerts` beside this pass, so none should be left unread). In a scout run the
   Correspondent reads the alerts itself ("In a scout run", below), so this pass archives them all.
6. **Unconfirmed.** `employmentcrew inbox unconfirmed --ws <ws>` lists open applications sent more than a day ago
   with no mail about them. For each, say which account the form was sent from if `answers` record
   it, and suggest the owner check MyGreenhouse (**Status**) or the address that form used.
7. **Draft replies.** For each thread that asks the owner for something (times to meet, a
   question, documents, a salary figure), draft a reply with `create_draft` and
   `replyToMessageId` set to the message it answers. A draft states only what the bank,
   `form_answers:` or the owner's answer this session holds. It never offers meeting times the
   owner hasn't given, never accepts or declines an offer, and never attaches a file. Show each
   draft to the owner with its Gmail link; they send it. A rejection gets no draft unless the
   owner asks for one.
8. **Report** in one table: company, role, latest message (date and kind), next step. Then the
   auto-responses archived, the drafts written, the `?` mail and the unconfirmed applications.
   Journal the changes and rewrite `state.md`. Last, `employmentcrew scouts mark inbox --ws <ws>`,
   so the Lead's next quiet check (`flows/scout.md`) searches only mail after this run.
   When the Lead's brief names the threads its quiet check found, read only those (`get_thread`)
   and skip step 2's searches. The scout's mail sections are read by name, never the whole file:
   `employmentcrew flow scout linkedin`, `employmentcrew flow scout indeed`,
   `employmentcrew flow scout "glassdoor mail"`, `employmentcrew flow scout "alert mail"`.

## In a scout run

Every full scout run starts the Correspondent beside the scout copies (`flows/scout.md`, owner
2026-11-04). It runs steps 1 to 7 as above, and before step 5 it also does the scout's mail work:

1. **Alerts.** Read the LinkedIn, Indeed and Glassdoor alert mail since the last run
   (`employmentcrew scouts last linkedin indeed glassdoor-alerts --ws <ws>` prints each one's
   `gmail_after` for the `after:` term, or the Lead's brief names the threads) with the steps
   `employmentcrew flow alerts` prints, the same ones `employ-alerts` runs: read and file each
   message through `employmentcrew scouts filter`, then archive what it filed. Its evidence holds the
   ids, so step 5 archives every alert read.
2. **Leads.** Mail that offers a role the log doesn't hold is a lead: a recruiter's or hiring
   team's outreach, a board's "recommended for you" or "jobs you may like" digest, a referral.
   Write one posting per role, `{"title", "company", "url", "summary", "locations", "salary"}`,
   with the posting's link as `url` (the Gmail thread, `https://mail.google.com/mail/u/0/#all/<id>`,
   when the mail links none) and who sent it in `summary`, to a scratch file, and run
   `employmentcrew scouts filter inbox-leads <file> --ws <ws>`. A lead stays in the inbox; when it
   asks for an answer, draft one in step 7 as usual.
3. **Report** the kept postings from both, by source and count, with the evidence paths, so the
   Lead hands them to the scorers with the boards' (`flows/scout.md`, step 3). Score nothing.

## Receipts pass (after Apply)

After the run's last Submit (`flows/apply.md`, step 5), the Lead starts one Correspondent with the
postings it submitted. Run steps 2 to 5 with `--since <today>`: file each receipt, archive it, and
report each of those postings as `confirmed` or `no receipt yet`. A posting with no receipt yet is
named in the journal; the next scout run's inbox leg looks for it again, and step 6 reports it
after a day.

