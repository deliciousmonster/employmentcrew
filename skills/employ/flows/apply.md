# Apply

**Reads:** `<ws>/facts/facts.yaml` (already read if Tailor ran this session) and
`<ws>/applications/log.json`.
**Tools:** `Read`, `Grep`, `Glob`, `Edit`, `Write`, `Bash`, `mcp__claude-in-chrome__tabs_context_mcp`, `mcp__claude-in-chrome__list_connected_browsers`, `mcp__claude-in-chrome__select_browser`, `mcp__claude-in-chrome__tabs_create_mcp`, `mcp__claude-in-chrome__navigate`, `mcp__claude-in-chrome__get_page_text`, `mcp__claude-in-chrome__read_page`, `mcp__claude-in-chrome__find`, `mcp__claude-in-chrome__form_input`, `mcp__claude-in-chrome__file_upload`, `mcp__claude-in-chrome__computer`, `mcp__claude-in-chrome__javascript_tool`, `mcp__claude-in-chrome__tabs_close_mcp`.
**Tools (lead):** `AskUserQuestion`, `SendMessage`, `PushNotification`, `mcp__claude-in-chrome__computer`, `mcp__claude-in-chrome__find`, `mcp__claude-in-chrome__javascript_tool`, `mcp__claude-in-chrome__file_upload`, `mcp__claude-in-chrome__browser_batch`.

The applicant runs `javascript_tool` only to read the form: one script that lists every input,
select, textarea and file input with its id, label, required flag and, for a select, its options.
It never sets a value, clicks or submits from a script (without the list, the
applicant's `read_page` plan missed the required School and Degree). The Lead runs the scripts that
change a page (a careers site's dialog stub), types and uploads the approved fields (step 2) and clicks
Submit (step 3).

1. Apply through the employer's own channel: when the posting is on the company's careers site
   (`careers.example.com/?gh_jid=<id>`), use that URL for the application and the log, not an
   aggregator (HiringCafe, Glassdoor, Himalayas, Hacker News) or the bare ATS board. The scout
   traced it and saved `posting.md` before tailoring (`flows/scout.md`, "Trace and save each
   pick"), and the log's `url` is the employer's; with no `posting.md` in the folder, stop and
   return `needs scout trace`. Never use an aggregator's own apply (Glassdoor's
   Easy Apply) unless the owner chose it for a posting the employer doesn't host. Where the careers page only links out
   to its ATS, the ATS page is the company's site.
   The resume never conflicts with LinkedIn (`SKILL.md`): `employmentcrew record tailor` fails a
   position, employer, title, date range or same-fact figure that differs from LinkedIn's, and
   notes the lines LinkedIn doesn't tell as `resume-only`, which need no approval
   (`flows/tailor.md`, step 6). A FAIL there goes back to Tailor.
   Before a cover letter, an essay answer or a materials document goes out, offer **Pangram**
   (`flows/pangram.md`) once, with "Check it against Pangram first (Recommended)" when the
   employer is known to screen for AI-written text.
   Open the posting's apply page in Chrome. Read the form, and list every field with the value
   the crew would enter from the fact bank. Fill sponsorship, work authorization and travel from `person:`, voluntary
   demographic questions from `eeo:`, and salary, start date, source, referral and consents from
   `form_answers:`, mapping each to the form's nearest option. Mark questions none of these
   answer; those are the owner's to answer (the Lead's, in a delegated run).
   ATS notes:
   - Every ATS: autofill (MyGreenhouse, Ashby's resume parse, the browser) can insert stale
     values, such as a retired email address. Re-read every field before Submit
     and correct it from `person:`.
   - Finding the form: `read_page` with `filter: "interactive"` can miss fields after the Apply
     click. Use `find`, or `read_page` with `filter: "all"`; then the applicant
     enumerates `input, textarea, select, [role=combobox], button` with `javascript_tool` and
     checks its plan covers every required field. Greenhouse lists education (School, Degree) as
     required on some boards; take it from the bank's `education:`. A React select shows its value
     in the nearest ancestor whose class holds `control`, not in the input.
     A form can add fields once a select is answered ("Please identify your
     race" appeared only after the Hispanic/Latino answer). The Lead runs the enumeration again
     after filling the selects, and before Submit, and fills or asks about any new field.
   - Uploading: `file_upload` cannot read a cloud-synced folder. Stage the PDF with
     `employmentcrew upload stage "<out>/<prefix>_<Title>_Resume.pdf" "<folder name>"`,
     which copies it to the per-user cache (outside the clone and any synced folder) and prints the
     path; upload from that path, and run `employmentcrew upload clear "<folder name>"` after Submit.
   - Greenhouse (`job-boards.greenhouse.io`): one page; `file_upload` on the resume input. Text
     fields take `form_input`. Country, Location and the Yes/No questions are React selects:
     click the field, type or wait for the menu, click the option, and read the chosen value back
     from the `singleValue` elements. A cover letter goes in through "Enter manually", which opens
     a textarea; type the letter into it, unless the form has a cover-letter file input
     (`#cover_letter`), which takes the letter PDF. A select also takes keys: focus its input
     with `javascript_tool`, type to filter, press Enter, and read the value back. Enter picks the
     first match, and filtering is by substring ("US" lists Australia first), so press Down to
     reach the exact option. A company careers page can embed the form in a cross-origin iframe;
     open `job-boards.greenhouse.io/embed/job_app?for=<board>&token=<job id>`
     in the tab and fill it there. After Submit, some boards email an 8-character security code
     "to confirm you're a human" and hold the application until it is entered. That is a bot
     check: neither the applicant nor the Lead reads it from the mail or types it. The Lead asks
     the owner to enter it in the tab and click Submit, then reads the confirmation page ("Thank
     you for applying"). A code can lapse; if the owner asks, refill the form and Submit again to
     send a new one.
   - Ashby (`jobs.ashbyhq.com/<co>/<id>/application`): one page; the resume upload may autofill
     fields, so re-read every field after uploading and correct it from the bank. Yes/No questions
     are button pairs, not radios: click the button and read its pressed state back.
     Two file inputs: the autofill input at the top and `_systemfield_resume`; upload to the
     latter. Location is an autocomplete: type the city, then pick the suggestion. Some forms
     carry a honeypot ("If you're a human, leave this blank"); leave it empty. The form renders
     late; wait about 2 seconds before enumerating fields.
     `form_input` can set a text field's DOM value without Ashby's React state seeing it (the
     phone field did this once), so the first Submit fails. Type text fields with `computer`
     (click, cmd+a, type) and check for a validation error after Submit. Ashby limits each
     company to 3 applications per 90 days; check `log.json` before applying twice.
     If the posting page renders no text, read it from Ashby's public API:
     `https://api.ashbyhq.com/posting-api/job-board/<org>` (find the job by its id).
     EEO radios may ignore a click by ref; click by coordinate, take a fresh screenshot before
     each click (a "Clear selection" link appears after each pick and shifts the layout), and
     read every radio group's checked value back before Submit.
   - A five-step careers-site form (`<careers site>/global/en/apply`): the "Upload from PC" parser at
     step 1 raises a JavaScript `alert` when it finishes, which freezes the tab for the browser
     tools until the owner dismisses it. Before uploading, the applicant returns and the Lead stubs
     the page's dialogs with `javascript_tool` (`window.alert = m => console.log(m)`, the same for
     `confirm`); if a tab
     still stops answering after an upload, ask the owner to look for a dialog. The parse
     uppercases the name, prefixes the phone with the country code, and scrapes every noun on
     the resume into the skills box: correct the first two, and replace the skills with terms
     from `record/profile.yaml`'s skill lines. Selects take `form_input`.
   - Workable (`apply.workable.com`): after Submit is clicked, a Cloudflare Turnstile box can
     appear and the button sits at "Submitting..." until it is ticked (2026-10-29). Neither the
     applicant nor the Lead ticks it: the Lead asks the owner to tick the box in that tab, then
     the applicant reads the confirmation. Until the confirmation shows, the application is not
     sent.
   - SmartRecruiters Easy apply (`jobs.smartrecruiters.com/oneclick-ui/...`, 2026-10-30): no
     sign-in. Page 1 takes the contact fields and the resume; Next opens "Preliminary
     questions". The resume's file input sits inside the page's web components, where `find`,
     `read_page` and `file_upload` don't reach it. Don't retry: the applicant stops and returns,
     and the Lead asks the owner to attach the staged PDF, giving the file name and the folder
     `upload stage` printed; once the owner says it's attached, the applicant reads the file's
     name back from the page and goes on. The last page has a required
     privacy-notice consent; the Lead ticks it at the owner's word, as with Submit. The
     application is sent when the URL ends `/success`.
   - Workday (`<tenant>.wd<N>.myworkdayjobs.com`): a dropdown (`button[aria-haspopup=listbox]`)
     moves when the page scrolls, so a click by screen coordinate can pick the wrong option
     (2026-11-03: an age question set to No). Open the dropdown by its ref, or click it and take a
     fresh screenshot before picking; pick the option by ref (`find` the `role=option` by its
     text). After each step, read every dropdown back with `javascript_tool`
     (`[...document.querySelectorAll('button[aria-haspopup=listbox]')].map(b => [b.getAttribute('aria-label'), b.textContent.trim()])`)
     and correct any that differ before Next or Submit.
   - Workday (`<tenant>.wd<N>.myworkdayjobs.com`): after the success message, a "Create Account"
     modal can open (2026-10-29). The application is already submitted; read the success message,
     leave the modal alone, type nothing into it, and close the tab.
   - A company careers page often embeds one of these; find the embedded form or its direct URL
     before filling.
   - Comeet: the careers page embeds an iframe at `www.comeet.co/jobs/<company>/<job>/apply`;
     find the iframe's `src` with `read_page` (or the Lead lists the iframes with
     `javascript_tool`; strip the `?` query before returning URLs, or the tool blocks the result)
     and open that URL directly. It is a plain one-page form; keyboard typing and
     `file_upload` work. Its Personal website field rejects a bare domain ("Invalid web
     address") on Submit: type it with `https://`.
   - Google Careers (`google.com/about/careers/applications/jobs/results/<id>-<slug>`): drop any
     trailing slash from the URL, or Apply lands on "We can't find this application". Apply opens
     "Create your profile" with the email locked to the active Google web account, which may not
     be `person.email`. The lock follows the active Google web account, not Chrome's profile
     sign-in (2026-10-15). The owner must pick `person.email` through the form's "Not you? Switch
     accounts" themselves; the crew never switches accounts. Until the email reads
     `person.email`, tailor anyway and log `held` with reason "Google Careers profile". Once
     it does, the profile is the application form: step 1 takes name, phone, the resume PDF
     (2 MB max; Google parses it into the later steps), "worked for Alphabet" (No), the
     job-recommendations opt-in (decline) and two required consents. Postings in Google Public Sector often require US citizenship and
     clearance eligibility; check knockouts before tailoring.
   - A cover letter sent as a file (a file-only field, or an email application) is a PDF built
     with `employmentcrew build_resume <folder>/cover-letter.md -o <out>/<prefix>_Cover_Letter.pdf --letter
     --signature <ws>/letters/signature.png`: the resume's header with a rule under it, double side
     margins, a blank line between paragraphs, and the signature between "Kindest regards," and
     the name. Without `signature.png`, build without the flag and ask the owner to sign one
     letter in Preview, then cut the signature out of it as a transparent PNG. Check the built
     PDF's text with `pdftotext` before sending, and never overwrite a PDF the owner has opened
     or signed without checking it first.
2. Ask the owner to approve filling those fields, showing the list. The Lead fills only what
   they approve. The permission check denies a subagent's typing of the owner's details into a
   form (an email field, and every field of another form, 2026-11-02 and 11-03), so the Applicant reads the
   form, stages the PDFs and returns each field with its ref or screen coordinates, its id when
   `javascript_tool` shows one, and the planned value; it types nothing. The Lead types each
   text field with `computer` in one `browser_batch` (click, cmd+a, type), sets React selects
   with a click, typed text and Return, and uploads the staged copy of
   `<out>/<prefix>_<Title>_Resume.pdf` with `file_upload`. If the form takes a cover letter and
   `<folder>/cover-letter.md` exists, paste its text (from the salutation to the signature) into
   the field and record its path in `log.json`. Then the Lead reads every value back with
   `javascript_tool` (each input's `value`, each file input's `files[0].name`) before step 3.
3. Stop before Submit. Take a screenshot, show it to the owner, and ask "Submit this application to
   <Company>?". The Lead clicks Submit on their yes in that turn (`SKILL.md`, Roles); the
   applicant returns the tab id and the Submit button's ref and reads the confirmation after. After Submit, read the confirmation page; a form error means it was not
   sent.
   If a permission check blocks the Submit click, do not work around it: leave the filled tab
   open, keep the upload copy, log the posting as `held` with the reason, and tell the owner the tab
   is ready for them to submit.
4. Log the result in `log.json` (date, company, role, URL, folder and the PDF's path, both
   relative to `<ws>`, status `applied` or `held`), rebuild the tracker with
   `employmentcrew tracker --ws <ws>`, journal it and update
   `state.md`.
5. After the last pick of the run is submitted or held, the Lead starts one `employ-correspondent`
   for the receipts pass (`flows/inbox.md`, "Receipts pass"), naming the postings submitted, and
   reports which are confirmed (owner, 2026-11-04). A single `/employ <URL>` application gets the
   same pass.
