# Generated from crew.spec.yaml by `crewkit spec generate`; edit the spec, then generate.
# `employmentcrew <command>`: crewkit's installer, `sdlc`, `wake` and `console`, then this crew's commands
# (crewkit.app). Arguments that name no command are the headless run.
import sys
from pathlib import Path

from crewkit import app

ROOT = Path(__file__).resolve().parents[2]
INSTALLER = app.INSTALLER
COMMANDS = {
    "scouts": "employmentcrew.tools.scouts",
    "record": "employmentcrew.tools.record",
    "tracker": "employmentcrew.tools.tracker",
    "inbox": "employmentcrew.tools.inbox",
    "upload": "employmentcrew.tools.upload",
    "workspace": "employmentcrew.tools.workspace",
    "pangram": "employmentcrew.tools.pangram",
    "ats_check": "employmentcrew.tools.ats_check",
    "build_resume": "employmentcrew.tools.build_resume",
    "usage": "employmentcrew.tools.usage",
    "flow": "employmentcrew.tools.flow",
    "outreach": "employmentcrew.tools.outreach",
    "facts": "employmentcrew.tools.facts",
    "mail": "employmentcrew.tools.mail",
    "brief": "employmentcrew.brief",
    "render": "employmentcrew.render:main",
    "sdlc": "employmentcrew.tools.sdlc",
    "wake": "crewkit.wake",
    "path": "employmentcrew.main:path",
}


def path(argv=None) -> int:
    """This crew's clone, for a skill to read its flows from."""
    print(ROOT)
    return 0


def headless(args: list, dry: bool = False):
    """The headless run: employmentcrew.run:kickoff."""
    from employmentcrew.run import kickoff

    return kickoff(list(args), dry=dry)


def run() -> None:
    headless(sys.argv[1:])


def dry_run() -> None:
    headless(sys.argv[1:], dry=True)


def main(argv=None):
    sys.exit(app.main("employmentcrew", ROOT, COMMANDS, argv, default=headless))


if __name__ == "__main__":
    main()
