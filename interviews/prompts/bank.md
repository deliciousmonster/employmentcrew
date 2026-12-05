Draft a job seeker's fact bank from the text of their resume below. The bank is the only source every later
resume, cover letter and form answer is built from, so it holds what the resume says and nothing more.

Reply with one YAML mapping, these keys only:

- `person`: `name`, `location` (City, ST), `email`, `phone`, `linkedin` (linkedin.com/in/<id>), `languages` (a list),
  `years_experience` (as the resume states it, e.g. "20+"). Leave out any the resume doesn't give.
- `target`: `title`, the title the resume leads with.
- `roles`: one entry per position, newest first: `id` (the company in lowercase letters, digits and dashes), `company`,
  `location`, `start` and `end` (YYYY-MM, or `present`), `titles` (a list of `{title, start, end}`), `context` (one line
  on what the company does, only if the resume says), and `facts`: one per bullet, each with an `id` (the role's id,
  a dash, and a short slug), `text` (the bullet's claim in plain words, every figure exactly as the resume writes it),
  `source: resume-{resume.file}` and `keywords` (the tools, skills and domains it names).
- `education`: a list of `{school, degree, field, year}`, as the resume gives them.
- `publications`: a list of `{title, year, publisher}`, if any.
- `skills`: a mapping of a group name to a list of skills, as the resume groups them.

Never infer work authorization, sponsorship, clearance, travel, salary or self-identification answers; only the
owner gives those. Never combine two bullets, round a figure, or add a claim the text doesn't make. An id is used once.

The resume is `{resume.file}`; its text is `resume.text` in the answers below.
