#!/bin/sh
# MAINTAINER ONLY (README.md, Development). Refuses unless gh holds a login for deliciousmonster; anyone
# else pushes through their own fork or branch workflow.
# Push this repository as deliciousmonster, whatever gh account is active. The token goes into the
# environment of the push alone and is never printed.
set -eu
ACCOUNT=deliciousmonster
REPO_DIR=$(cd "$(dirname "$0")/.." && pwd)

GH_TOKEN=$(gh auth token --user "$ACCOUNT") || { echo "push.sh: maintainer only; gh has no login for $ACCOUNT (README.md, Development)" >&2; exit 2; }
export GH_TOKEN

who=$(gh api user --jq .login)
[ "$who" = "$ACCOUNT" ] || { echo "push.sh: token acts as $who, not $ACCOUNT" >&2; exit 2; }

url=$(git -C "$REPO_DIR" remote get-url origin)
[ "$url" = "https://github.com/$ACCOUNT/employmentcrew.git" ] || { echo "push.sh: unexpected origin $url" >&2; exit 2; }
# Public (the owner's ruling of 2026-12-04) or private both push; anything else (internal, or no answer) is a
# visibility nobody chose.
visibility=$(gh repo view "$ACCOUNT/employmentcrew" --json visibility --jq .visibility) || visibility=unknown
case "$visibility" in
    PRIVATE|PUBLIC) ;;
    *) echo "push.sh: repository visibility is $visibility, not PUBLIC or PRIVATE" >&2; exit 2 ;;
esac

# Private names and paths never leave the machine: the denylist scans every tracked file first.
(cd "$REPO_DIR" && uv run --quiet crewkit denylist >/dev/null) || {
    echo "push.sh: crewkit denylist found private terms in tracked files; run it, fix them, then push" >&2; exit 2; }

git -C "$REPO_DIR" push origin "$@"
