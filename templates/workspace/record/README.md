# Record

The owner's career, told once. `../facts/facts.yaml` says what is true; this folder says how it is told.
The LinkedIn profile file (`../profile/linkedin.md`) and every base resume
(`../resumes/base/<slug>.md`) are rendered from here by
`uv run --project <crew> python -m employmentcrew.tools.record regen --ws <ws>`, so edit these files,
never the outputs.

| Path | What it holds |
|---|---|
| `profile.yaml` | LinkedIn's sections (top card, contact, Featured list, education, publications, skills in LinkedIn's spelling and order, recommendations, causes, LinkedIn-only facts) and the resume's shared lines (name, contact line, skill lines, publications, education). |
| `history.yaml` | Every position, newest first: its LinkedIn entries (heading, dates, intro, which bullets), its resume header lines, and its bullet library. Each bullet cites the facts it rests on and carries `basis`, the hash of those facts when its wording was approved. |
| `narratives/<id>.md` | Long-form prose with front matter (`id`, `title`, `facts`, `status`, `basis`): `about.md`, `featured-<n>.md`, `career.md` (the whole career end to end) and the stories behind signature deals. |
| `summaries.yaml` | The sentences every resume summary is composed from, each citing its facts. |
| `letters.yaml` | Key phrases for cover letters. Letters are the one document written fresh for each posting; these phrases are what they draw on. |
| `resumes/<slug>.yaml` | One base resume: title, summary (sentence ids), the bullet ids per position, skill lines, trailing sections. |

Every channel arranges content from here and adds none of its own. A tailored resume is a spec in
its application folder (`resume.yaml`, with `base:` naming the base it starts from) and
`record tailor <folder>` renders it; ats_check's `record` gate fails any resume line the record
doesn't hold. When a posting needs wording the record lacks, or an interview it prompts adds a
fact, the new bullet or sentence goes into the record first, is approved and stamped (and reaches
LinkedIn on the next regenerate), and only then is chosen for the tailored resume.

`record check` fails a figure the bank lacks, a retired claim, a base resume that conflicts with
LinkedIn (a position, employer, title, date range or same-fact figure that differs), or a LinkedIn
field over its limit; it marks wording `STALE` when a fact under it
changed. `record import` builds this folder from an existing LinkedIn file and base resumes.
