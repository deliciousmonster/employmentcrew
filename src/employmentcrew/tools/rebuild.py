"""The generators `employmentcrew workspace rebuild` runs (config/layout.yaml's `generate:`): each reads the workspace
and returns the derived files it computes, {path: text}, writing nothing. Everything else in a workspace is what a flow
wrote, and the layout's `files:` names the flow."""
import json

from crewkit.workspace.rebuild import Ctx

from employmentcrew.tools import record, tracker, workspace


def status(ctx: Ctx) -> dict:
    """applications/status.md, the table rebuilt from applications/log.json."""
    log = ctx.ws / workspace.LOG
    if not log.is_file():
        return {}
    return {str(workspace.STATUS): tracker.render(json.loads(log.read_text(encoding="utf-8") or "[]"))}


def career(ctx: Ctx) -> dict:
    """profile/linkedin.md and each resumes/base/<slug>.md, rendered from record/ and the fact bank."""
    if not (ctx.ws / "record" / "history.yaml").is_file() or not (ctx.ws / workspace.FACTS).is_file():
        return {}
    return record.outputs(record.Record(ctx.ws))
