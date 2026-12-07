# Knowledge index: what each role loads here

Paths are relative to the workspace root. A note in `knowledge/` loads only when grep finds it or its
`Load when:` line fires.

## Every role

- **Where things stand.** `state/state.md`, then the newest `journal/<date>.md`. Never redo a step
  they close.
- **Rulings.** Grep `state/decisions.md` before any choice the owner may already have made. Never
  guess a ruling; return a question to the Lead instead.
- **Facts.** `facts/facts.yaml` is the only source of any figure, name, date, title or claim. Honour
  each fact's `note:`; never use anything under `retired:`.
- **Your slice.** `knowledge/roles/<role>.md` names the rulings and notes that bind your role.
- **Sources.** `knowledge/sources.md` lists the notes drawn from the search's sources, the owner's LinkedIn
  profile first (it outranks the rest). Read a note when its description fits the work; `facts/facts.yaml` still decides
  every claim.
- **Claims.** Say whether each was read here (measured) or is expected.

## Roles

| File | Role | Load when |
|---|---|---|
| roles/lead.md | the session that runs `/employ` | always, for the Lead |
| roles/scout.md | `employ-scout` | a survey of any source or board |
| roles/tailor.md | `employ-tailor` | a tailored resume, a letter, a base resume |
| roles/applicant.md | `employ-applicant` | filling or submitting an application |
| roles/correspondent.md | `employ-correspondent` | an inbox pass, a reply draft |
| roles/alerts.md | `employ-alerts` | job-alert mail read in a quiet check |
| roles/profile-editor.md | `employ-profile-editor` | a LinkedIn read or edit |
| roles/reviewer.md | `employ-reviewer` | a Pangram run or a voice review |
| roles/outreach.md | `employ-outreach` | an outreach run: LinkedIn, research, verify |
| roles/writer.md | `employ-writer` | an outreach draft |

## Notes

| File | Load when |
|---|---|
