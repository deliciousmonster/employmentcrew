# Resumes

`base/` holds one base resume per target title, `<title-slug>.md`, rendered from `../record/resumes/<title-slug>.yaml` by `record regen`; edit the spec, not the file. `record regen --pdf` builds each
base's PDF beside it. A tailored resume, and every PDF sent, lives in its application's folder
under `../applications/`.
