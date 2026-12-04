"""`employmentcrew sdlc status|next|lint|init|approve|change|retire|guide`: crewkit's agent SDLC on the owner's folder.

Every command is crewkit.sdlc's own, with its arguments and exit codes; `init` then rewrites the map in the
workspace's AGENTS.md, so the deliverables it writes are mapped. Only the Lead runs `approve` (tools/guard.py).
"""
import sys

from crewkit.sdlc import __main__ as kit

try:
    from employmentcrew.tools.workspace import root_of, write_map
except ImportError:  # run by path, as the flows may
    from workspace import root_of, write_map


def main(argv: list[str]) -> int:
    code = kit.main(argv)
    try:
        a = kit.parser().parse_args(argv)
    except SystemExit:
        return code
    if code == 0 and a.cmd == "init":
        ws = root_of(kit.workspace(a.ws))
        print(f"map: {ws / 'AGENTS.md'} " + ("refreshed" if write_map(ws) else "current"))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
