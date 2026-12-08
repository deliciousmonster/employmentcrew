# Changelog

Each release is an annotated git tag, `vX.Y.Z`, with an entry here, newest first. Entries before 0.19.0 are
the release tags' own messages.

## 0.26.4 (2026-12-08)

- crewkit 0.60.1: `crewkit install` lints the crew again.

## 0.26.3 (2026-12-08)

- crewkit 0.60.0: crewkit modules moved into folders (`crewkit.hooks.usage`, `crewkit.workspace.rebuild`, ...); every import, `cli.commands` entry and hook command follows. Reinstall the crew so `~/.claude/settings.json` runs the new hook paths.

## 0.26.2 (2026-12-08)

- crewkit 0.58.0: Claude Code only, fewer lines. `test_grow` drops its `crewkit tool add` test with the command; its lint tests stay.

## 0.26.1 (2026-12-08)

- crewkit 0.57.0. Imports sit at the top of each module, except where the CLI or the guard keeps CrewAI off its path.

## 0.26.0 (2026-12-08)

- crewkit 0.56.0: `workspace apply` replaces `workspace upgrade`; the layout leaves `evidence/` to crewkit's base; the spec drops `version: 2`.

## 0.25.4 (2026-12-08)

- crewkit 0.55.2: the onboard interview's `found_sources` default lists the folders the workspace holds, and
  a role's `model:` reaches the headless run.
- The console's question view runs `employmentcrew questions list`; it ran `facts questions`, a command that no
  longer exists, and showed nothing. The interview flow names `questions list` too.

## 0.25.3 (2026-12-07)

- crewkit 0.55.1: the generated crew's map names every folder a workspace keeps, onboarding records the
  folder's vcs kind, and the vcs defaults keep what a workspace records.

## 0.25.2 (2026-12-07)

- crewkit 0.53.2: a project's own repository, as a source, reads its documentation; outlines index documents only.

## 0.25.1 (2026-12-07)

- crewkit 0.53.1: `workspace init --spec` picks up from the interview's open question.

## 0.25.0 (2026-12-07)

- crewkit 0.53.0: shallow sparse git sources, `knowledge sync` rewrites the outline and the list, a command run
  through a launcher is held by the rule on what it launches, and `credentials exec` gives a command its key.
- Onboarding asks about version control (`vcs`), and its `credentials` answer may name what a file holds and the
  variable it is given as.

## 0.24.1 (2026-12-07)

- `employmentcrew knowledge outline` indexes every source, each page and section linked to the original, and the ingest guide's notes link each key point there. On crewkit 0.52.0.

## 0.24.0 (2026-12-07)

- Onboarding asks whether Claude in Chrome is installed (`browser`; `employmentcrew browser --ws <ws> status | set`), and the skill checks it at every session start: it asks when nothing is recorded, or calls `tabs_context_mcp` and holds the browser flows until the owner reconnects it. On crewkit 0.51.0.

## 0.23.0 (2026-12-07)

- Onboarding asks where keys are kept (`credentials`, after the knowledge sources); `employmentcrew credentials --ws <ws> list | add | remove | ask` names them, the guard keeps every role out of them, and a workspace source behind a login connects with one (`employmentcrew knowledge credential`). On crewkit 0.50.0.

## 0.22.1 (2026-12-07)

- Source notes share the workspace notes' frontmatter (`type: reference`); the knowledge folder's guide says so. On crewkit 0.49.0.

## 0.22.0 (2026-12-07)

- The owner's LinkedIn profile is each workspace's primary knowledge source: onboarding declares it (`record.linkedin_source`) as a web source Profile sync fetches into `profile/linkedin.live.md`, and Profile sync ends with `knowledge sync linkedin`. The map and `knowledge/INDEX.md` name `sources.yaml` and `sources.md`. On crewkit 0.48.1.

## 0.21.0 (2026-12-07)

- The Lead reads `knowledge` from `workspace resolve` and offers `employmentcrew knowledge sync` for a stale source and the ingest flow (`employmentcrew knowledge guide`) for one its notes are behind; a flow that needs the background reads `knowledge/sources.md` first. On crewkit 0.47.0.

## 0.20.0 (2026-12-07)

- The onboarding asks where the search's background lives, defaulting to `context/`, and declares each answer as a knowledge source (crewkit's docs/knowledge.md); the skill names `employmentcrew knowledge --ws <ws> list`. `scripts/push.sh` runs `crewkit denylist` before every push. On crewkit 0.46.2.

## 0.19.2 (2026-12-07)

- crewkit's Lead rules are rendered into a marked block in skills/employ/rules.md instead of pasted; the sdlc commands name --ws before the subcommand, as the CLI requires; scripts/push.sh no longer points at the removed MAINTAINING.md. On crewkit 0.45.2.

## 0.19.1 (2026-12-07)

- The README and docs revised for length and plainness, with no fact or command changed; on crewkit 0.45.1.

## 0.19.0 (2026-12-06)

- On crewkit 0.45.0, and in its standard: README.md in the standard's sections, AGENTS.md as the agent brief in
  its sections, a CHANGELOG, and MAINTAINING.md folded away (the release steps into the README's Development
  section, the scout sources into `docs/sources.md`).
- The workspace layout drops its `*.md` and `.claude/` rules: the SDLC deliverables live in `sdlc/`, and crewkit's
  base names `.claude/`. Onboarding files the resume it started from under `context/`, so nothing is left at the
  top.

## 0.18.1 (2026-12-06)

- On crewkit 0.44.2.

## 0.18.0 (2026-12-06)

- SDLC deliverables in sdlc/.

## 0.17.0 (2026-12-06)

- On crewkit 0.43.0.

## 0.16.0 (2026-12-06)

- On crewkit 0.42.0.

## 0.15.0 (2026-12-06)

- On crewkit 0.41.0.

## 0.14.0 (2026-12-06)

- On crewkit 0.40.0.

## 0.13.0 (2026-12-06)

- On crewkit 0.39.0.

## 0.12.0 (2026-12-06)

- On crewkit 0.38.0.

## 0.11.0 (2026-12-06)

- On crewkit 0.37.0.

## 0.10.1 (2026-12-05)

- On crewkit 0.36.0.

## 0.10.0 (2026-12-05)

- On crewkit 0.35.0.

## 0.9.0 (2026-12-05)

- On crewkit 0.33.0.

## 0.8.0 (2026-12-05)

- On crewkit 0.32.0.

## 0.7.0 (2026-12-05)

- Built from crew.spec.yaml on crewkit 0.31.0; workspaces rebuild to a fixed point; onboarding settings as an interview.

## 0.6.1 (2026-12-04)

- The release's tests pass on a fresh install.

## 0.6.0 (2026-12-04)

- Mail over IMAP, connected from the console; crewkit v0.29.0.

## 0.5.0 (2026-12-04)

- The console and the bank's questions, crewkit v0.27.0.

## 0.4.0 (2026-12-04)

- Models per role and task, crewkit v0.25.0.

## 0.3.0 (2026-12-04)

- On crewkit v0.24.0.

## 0.2.0 (2026-12-04)

- On crewkit v0.22.0.
