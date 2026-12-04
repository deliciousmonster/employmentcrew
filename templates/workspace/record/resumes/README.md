# Resume specs

One YAML file per base resume, named by its slug (`field-cto.yaml` renders
`../../resumes/base/field-cto.md`): `title`, `summary` (sentence ids from `../summaries.yaml`), `positions` (position id -> the bullet ids
it carries, in order), `skills` (keys of `skill_lines` in `../profile.yaml`, or literal lines) and
`sections` (the headings after SKILLS).
