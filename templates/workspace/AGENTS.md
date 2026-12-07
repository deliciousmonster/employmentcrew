# Job search workspace

This folder is one person's job search, kept by the employment crew (employmentcrew). Any agent
that opens it should start here. The crew itself (roles, flows, tools, the catalog of job boards)
lives in its own repository and holds none of this; everything about the owner lives in this
folder, and nothing about them is written anywhere else.

To work here with Claude Code, run `/employ` in this folder (`/employ status`, `/employ inbox`,
`/employ <posting URL>`, `/employ pangram <file>`). Another agent follows the crew's
`skills/employ/SKILL.md` with this folder as the workspace.

Read `state/state.md` first, then the newest file in `journal/`. Never redo a step they close.
Before any choice the owner may already have made, grep `state/decisions.md`, their standing
rulings by date. `knowledge/INDEX.md` says what each role loads, and `knowledge/roles/<role>.md` is
that role's slice of this folder; `knowledge/` holds the durable notes about this search.

<!-- map: the crew's config/layout.yaml; rewritten by employmentcrew workspace init -->
- `state/state.md`: Where the search stands: what is open, what is next. Rewritten at each milestone.
- `state/targets.yaml`: What the scout reads (sources and companies, chosen from the crew's catalog and state/companies.yaml) and keeps (queries, titles, levels, places, pay, knockouts, fit score).
- `state/companies.yaml`: The company boards this search reads, by name: board, tags, the day each was added. targets.yaml's `companies:` names them.
- `state/workspace.yaml`: How this folder is kept (sync or git) and the inbox rules.
- `state/decisions.md`: The owner's standing rulings, newest first, under Owner decisions of <date> headings, in their words where they gave them. Grep it before any choice they may already have made.
- `state/scout-runs.yaml`: Each scout source's last run (when, cards read, new, seen; for alert mail the newest message), written by `employmentcrew scouts`. The next run starts from it.
- `state/outreach.yaml`: What outreach measures shared history against beyond the bank's employers (partners, customers), and the LinkedIn ids it read once, written by `employmentcrew outreach ids`.
- `journal/<date>.md`: What each session did, appended as it happens.
- `knowledge/`: Durable notes about this search, one fact a file. `INDEX.md` says what each role loads; `roles/<role>.md` is each role's slice: the rulings and notes that bind it. `sources.yaml` declares the search's knowledge sources (the owner's LinkedIn profile first, then `context/`) and `sources.md` lists the notes drawn from them, each source's under `knowledge/<source>/`.
- `facts/facts.yaml`: The fact bank: every role, date, title, figure and claim, each with its source. The only input to any resume, letter, form answer or LinkedIn field. Its `questions:` are what the crew still wants to know from the owner, each beside the role or field it would fill; no resume reads them, and a filed answer moves to interviews/<date>.md.
- `record/`: How the career is told: bullets citing their facts, narratives, LinkedIn's sections and one spec per base resume. LinkedIn and the base resumes are rendered from it.
- `profile/`: `linkedin.md`, rendered from `record/` and never edited by hand, and `linkedin.live.md`, the profile as last read or published.
- `resumes/base/`: One base resume per target title: the `.md` rendered from `record/resumes/<slug>.yaml` and the PDF built from it.
- `letters/`: The base cover letter and the signature.
- `voice/voice.md`: The owner's own voice: approved summary, diction, the names that carry their pedigree.
- `interviews/<date>.md`: Each interview round and each question filed from the bank: the question, the owner's words, the facts they became.
- `applications/`: `log.json` (every posting and its state), `status.md` (the table rebuilt from it), `scout/<date>.md` (each scout survey's scores), and one folder per posting, `<date> <Company> - <Role>/`: the posting, the fit, the tailored resume and letter, the PDFs sent, and `outreach/` (the people there who share the owner's history, each one's sourced research and draft message, and `targets.md`, ranked by the estimated chance of a reply).
- `evidence/<date>/`: What that day's runs read: search results, posting pages, inbox matches.
- `context/`: Background the owner asked the crew to keep. Not a fact source; the bank wins.
- `archive/`: Retired drafts and copies, and each migration's list of moves.
- `sdlc/brief.md`: The owner's narrative of what to deliver: informal requirements, sources, outputs, constraints.
- `sdlc/interview.md`: The agent's questions and the owner's quoted answers, one Q-n entry each.
- `sdlc/requirements.md`: REQ-n entries with success and acceptance, the owner's sign-off, and change requests.
- `sdlc/design/`: The design the owner reviews as a set: index.md, one doc per component, feedback.md by round.
- `sdlc/development.md`: TASK-n rows tracked to done, acceptance per requirement, and the delivery sign-off.
- `sdlc/<slug>/`: The same five deliverables for each project when a workspace holds several.
<!-- /map -->
