import io
import json
import re
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

from employmentcrew import render
from employmentcrew.tools import guard

POLICY = json.loads(render.roles_file(render.load()))


class Guard(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        patch = mock.patch.dict(os.environ, {"HOME": str(self.tmp), "XDG_CACHE_HOME": str(self.tmp / "cache")})
        patch.start()
        self.addCleanup(patch.stop)
        self.pdf = self.tmp / "Alex_Example_Resume.pdf"
        self.pdf.write_bytes(b"%PDF-1.4 resume")

    def upload(self, *paths):
        return guard.pre({"tool_name": guard.UPLOAD, "tool_input": {"paths": [str(p) for p in paths]}}, POLICY)

    def test_a_resume_uploads_only_after_ats_check_passed_on_those_bytes(self):
        self.assertIn("ats_check", self.upload(self.pdf))
        guard.record_pass(self.pdf, self.tmp / "resume.md")
        staged = self.tmp / "staged" / self.pdf.name
        staged.parent.mkdir()
        staged.write_bytes(self.pdf.read_bytes())
        self.assertIsNone(self.upload(staged))
        staged.write_bytes(b"%PDF-1.4 rebuilt")
        self.assertIn("ats_check", self.upload(staged))

    def test_a_letter_is_not_gated(self):
        letter = self.tmp / "Alex_Example_Cover_Letter.pdf"
        letter.write_bytes(b"%PDF letter")
        self.assertIsNone(self.upload(letter))

    def test_mail_is_never_sent_from_a_workspace(self):
        (self.tmp / "ws/state").mkdir(parents=True)
        (self.tmp / "ws/state/workspace.yaml").write_text("vcs: {kind: none}\n")
        send = {"tool_name": "mcp__claude_ai_Gmail__send_message", "cwd": str(self.tmp / "ws/applications")}
        self.assertIn("never-list", guard.pre(send, POLICY))
        self.assertIsNone(guard.pre(send | {"cwd": str(self.tmp)}, POLICY))
        self.assertIsNone(guard.pre(send | {"tool_name": "mcp__claude_ai_Gmail__create_draft"}, POLICY))

    def test_only_the_applicant_uploads_and_only_the_correspondent_drafts(self):
        guard.record_pass(self.pdf, self.tmp / "resume.md")
        upload = {"tool_name": guard.UPLOAD, "tool_input": {"paths": [str(self.pdf)]}}
        self.assertIsNone(guard.pre(upload | {"agent_type": "employ-applicant"}, POLICY))
        self.assertIn("file_upload", guard.pre(upload | {"agent_type": "employ-scout"}, POLICY))
        draft = {"tool_name": "mcp__claude_ai_Gmail__create_draft"}
        self.assertIsNone(guard.pre(draft | {"agent_type": "employ-correspondent"}, POLICY))
        self.assertIn("create_draft", guard.pre(draft | {"agent_type": "employ-tailor"}, POLICY))

    def test_the_alerts_reader_archives_only_alert_mail_the_filter_read(self):
        from employmentcrew.tools.scouts import record_alert_ids

        def archive(mid, labels=("INBOX",), agent="employ-alerts", tool="mcp__claude_ai_Gmail__unlabel_message"):
            return guard.pre({"agent_type": agent, "tool_name": tool,
                              "tool_input": {"messageId": mid, "labelIds": list(labels)}}, POLICY)

        self.assertIn("not job-alert mail", archive("m1"))
        record_alert_ids([{"id": "m1", "sender": "LinkedIn Job Alerts <jobalerts-noreply@linkedin.com>"},
                          {"id": "m2", "sender": "Acme Recruiting <jobs@acme.example.com>"},  # an employer's reply
                          {"id": "m3"}])  # saved without its sender
        self.assertIsNone(archive("m1"))
        self.assertIn("not job-alert mail", archive("m2"))
        self.assertIn("not job-alert mail", archive("m3"))
        self.assertIn("INBOX", archive("m1", labels=("INBOX", "UNREAD")))
        self.assertIn("unlabel_thread", archive("m1", tool="mcp__claude_ai_Gmail__unlabel_thread"))
        self.assertIsNone(archive("m2", agent="employ-correspondent"))  # the Correspondent archives what the log holds
        self.assertIn("unlabel_message", archive("m1", agent="employ-scout"))

    def test_main_prints_a_deny_and_fails_open(self):
        event = {"tool_name": guard.UPLOAD, "tool_input": {"paths": [str(self.pdf)]}}
        with mock.patch("sys.stdin", io.StringIO(json.dumps(event))), mock.patch("sys.stdout", new=io.StringIO()) as out:
            guard.main()
        self.assertEqual(json.loads(out.getvalue())["hookSpecificOutput"]["permissionDecision"], "deny")
        with mock.patch("sys.stdin", io.StringIO("nope")), mock.patch("sys.stdout", new=io.StringIO()) as out:
            guard.main()
        self.assertEqual(out.getvalue(), "")


class Render(unittest.TestCase):
    def test_the_rendered_files_are_current(self):
        for path, text in render.render().items():
            self.assertEqual((render.ROOT / path).read_text(), text, f"{path}: run employmentcrew render")

    def test_every_brief_and_agent_file_opens_with_the_primary_edicts(self):
        edict = "1. Never add Claude attribution of any kind (Co-Authored-By,"
        for path, text in render.render().items():
            if path.endswith(".md") and path.startswith((render.AGENTS, render.BRIEFS)):
                body = text.split("\n---\n", 1)[1] if path.startswith(render.AGENTS) else text
                first = next(l for l in body.splitlines() if l.strip() and not l.startswith("<!--"))
                self.assertEqual(first, "## Primary edicts", path)
                self.assertIn(edict, text, path)
                self.assertLess(text.index("## Primary edicts"), text.index("\n# ") if "\n# " in text else len(text), path)

    def test_the_hook_sees_every_tool_a_role_can_be_denied_and_the_agents_name_no_tools(self):
        import tomllib

        hooks = tomllib.loads((render.ROOT / "pyproject.toml").read_text())["tool"]["crewkit"]["hooks"]
        matcher = re.compile(next(h["matcher"] for h in hooks if h["event"] == "PreToolUse"))
        for agent in POLICY["agents"].values():
            for tool in set(POLICY["bound"]) - set(agent["tools"]):
                self.assertTrue(tool.startswith("mcp__") or matcher.fullmatch(tool), f"{agent['role']}: {tool}")
        for path, text in render.render().items():
            self.assertNotIn("\ntools:", text, path)
            if path.startswith(render.BRIEFS):
                self.assertNotIn("{crew_path}", text, path)

    def test_the_skill_table_and_the_briefs_follow_crew_yaml_parallel(self):
        c = render.load()
        skill = (render.ROOT / "skills/employ/SKILL.md").read_text()
        for name, role in render.roles(c).items():
            n = (c["crew"]["roles"][role]["claude_code"].get("parallel") or {}).get("max", 0)
            self.assertRegex(skill, rf"`{name}` \| {f'up to {n}' if n else '1'} \|")
            self.assertEqual(POLICY["agents"][name]["parallel"], n)
            self.assertIn("## Working in parallel" if n else "## Working alone", render.brief_file(c, role))

    def test_a_parallel_role_spawns_only_itself(self):
        def spawn(agent, wanted):
            return guard.pre({"agent_type": agent, "tool_name": "Agent", "tool_input": {"subagent_type": wanted}}, POLICY)

        self.assertIsNone(spawn("employ-scout", "employ-scout"))
        self.assertIn("only its own role", spawn("employ-scout", "general-purpose"))
        self.assertIn("does not run in parallel", spawn("employ-applicant", "employ-applicant"))

    def test_only_the_lead_records_an_sdlc_approval(self):
        def sub(typed, **extra):
            return guard.pre({"tool_name": "Bash", "tool_input": {"command": typed}, "cwd": "/nowhere", **extra}, POLICY)

        approve = "employmentcrew sdlc approve requirements --words 'yes, go'"
        for typed in (approve, f"cd /w && {approve}", f"bash -c \"{approve}\"", "crewkit sdlc --ws . approve design --words ok",
                      "python -m crewkit.sdlc approve design --words ok", "uv run python -m crewkit.sdlc approve CR-001 --words ok"):
            self.assertIn("subagent never-list", sub(typed, agent_id="a1") or "", typed)
            self.assertIn("subagent never-list", sub(typed, agent_id="a1", agent_type="employ-scout") or "", typed)
            self.assertIn("sdlc-approve", sub(typed, agent_type="employ-tailor") or "", typed)
            self.assertIsNone(sub(typed), "the Lead, the main session, runs it")
        self.assertIsNone(sub("employmentcrew sdlc status --ws .", agent_id="a1", agent_type="employ-scout"))
        self.assertEqual(POLICY["subagents_never"], ["Bash(* sdlc approve*)", "Bash(* sdlc * approve*)",
                                                     "Bash(* crewkit.sdlc approve*)", "Bash(* crewkit.sdlc * approve*)"])

    def test_a_role_is_held_to_its_tools_without_a_restart(self):
        self.assertIn("binds `WebFetch`", guard.pre({"agent_type": "employ-tailor", "tool_name": "WebFetch"}, POLICY))
        self.assertIsNone(guard.pre({"agent_type": "employ-scout", "tool_name": "WebFetch"}, POLICY))
        js = "mcp__claude-in-chrome__javascript_tool"
        self.assertIsNone(guard.pre({"agent_type": "employ-scout", "tool_name": js}, POLICY))
        self.assertIsNone(guard.pre({"agent_type": "employ-applicant", "tool_name": js}, POLICY))  # reads the form's fields
        self.assertIn("binds", guard.pre({"agent_type": "employ-tailor", "tool_name": js}, POLICY))
        self.assertIn("binds", guard.pre({"agent_type": "employ-scout", "tool_name": "mcp__linear__save_issue"}, POLICY))

    def test_every_flow_a_role_runs_exists_and_each_role_has_a_tier_model(self):
        c = render.load()
        flows = render.ROOT / "skills" / "employ" / "flows"
        for name, role in render.roles(c).items():
            for f in c["crew"]["roles"][role]["claude_code"]["flows"]:
                self.assertTrue((flows / f"{f}.md").is_file(), f"{name}: {f}")
            self.assertIn("model: claude-", render.agent_file(c, role))
        self.assertEqual(set(render.roles(c)), {"employ-scout", "employ-tailor", "employ-applicant", "employ-correspondent",
                                                "employ-alerts", "employ-profile-editor", "employ-reviewer",
                                                "employ-outreach", "employ-writer"})

    def test_the_alerts_reader_runs_on_haiku_with_the_narrowest_tools(self):
        c = render.load()
        self.assertEqual(c["models"]["providers"]["anthropic"]["light"], "claude-haiku-5-5")
        self.assertEqual(c["models"]["runtimes"]["claude_code"]["aliases"]["light"], "haiku")
        self.assertIn("model: claude-haiku-5-5", render.agent_file(c, "alerts"))
        self.assertIn("name: employ-alerts", (render.ROOT / ".claude/agents/employ-alerts.md").read_text())
        agent = POLICY["agents"]["employ-alerts"]
        self.assertEqual(agent["tools"], ["Read", "Grep", "Glob", "Bash", "mcp__claude_ai_Gmail__get_thread",
                                          "mcp__claude_ai_Gmail__get_message", "mcp__claude_ai_Gmail__unlabel_message"])
        self.assertEqual((agent["archive"], agent["parallel"]), ("alerts", 0))
        self.assertNotIn("archive", POLICY["agents"]["employ-correspondent"])
        for tool in ("Write", "Edit", "WebFetch", "mcp__claude_ai_Gmail__search_threads",
                     "mcp__claude_ai_Gmail__create_draft", "mcp__claude_ai_Gmail__unlabel_thread"):
            self.assertIsNotNone(guard.pre({"agent_type": "employ-alerts", "tool_name": tool}, POLICY), tool)


class FlowTools(unittest.TestCase):
    """Each flow a role runs declares its tools, and the role holds every one (crewkit's lint)."""

    def test_every_role_flow_holds_the_tools_it_declares(self):
        self.assertEqual(render.lint_flows(), [])

    def test_the_lint_fails_a_tool_the_role_lacks(self):
        c = render.load()
        c["tools"]["capabilities"]["web-read"]["roles"] = []
        self.assertTrue(any("scout:" in p and "WebFetch" in p for p in render.lint_flows(c)))

    def test_the_tailor_flows_declare_no_web_or_browser_tool(self):
        from crewkit.crew.lint import flow_tools
        for f in ("tailor", "resume"):
            found, _ = flow_tools((render.ROOT / render.FLOWS.format(flow=f)).read_text())
            self.assertEqual(found[None], ["Read", "Grep", "Glob", "Edit", "Write", "Bash"], f)


class Background(unittest.TestCase):
    """crewkit 0.20's background rule reaches every employ call, and the wake tools are the Lead's alone."""
    INCIDENT = ("( while true; do echo $(date) >> mem-run2.txt; sleep 20; done ) & echo $! > memloop2.pid; "
                "nohup docker run --rm img sh /src/run2.sh > run2.log 2>&1 &")

    def bash(self, command, background=False, agent="employ-scout"):
        tool_input = {"command": command} | ({"run_in_background": True} if background else {})
        return guard.pre({"agent_type": agent, "agent_id": "a1", "tool_name": "Bash", "tool_input": tool_input,
                          "cwd": tempfile.gettempdir()}, POLICY)

    def test_detached_and_unbounded_work_is_denied_and_a_bounded_full_run_is_not(self):
        self.assertIn("`while true` never ends", self.bash(self.INCIDENT, background=True) or "")
        self.assertIn("`nohup` detaches", self.bash("nohup employmentcrew scouts run x --full &") or "")
        self.assertIn("must start with `timeout",
                      self.bash("employmentcrew scouts run acme --full --ws /tmp/ws", background=True) or "")
        self.assertIsNone(self.bash("timeout 45m employmentcrew scouts run acme --full --ws /tmp/ws", background=True))
        self.assertIsNone(self.bash("employmentcrew scouts run acme --full --ws /tmp/ws"))

    def test_the_wake_tools_are_bound_to_the_lead(self):
        for tool in ("CronCreate", "CronDelete", "TaskStop"):
            event = {"tool_name": tool, "tool_input": {}}
            self.assertIn(f"binds `{tool}`", guard.pre(event | {"agent_type": "employ-scout", "agent_id": "a1"}, POLICY) or "", tool)
            self.assertIsNone(guard.pre(event, POLICY), tool)


class Labels(unittest.TestCase):
    def test_the_lead_and_every_brief_carry_crewkits_target_rules(self):
        from crewkit.crew import agents as kit
        rules = (render.ROOT / "skills/employ/rules.md").read_text()
        self.assertIn(kit.LEAD_DELEGATION, rules)
        self.assertIn(kit.LEAD_WAKE, rules)
        c = render.load()
        for role in render.roles(c).values():
            self.assertIn(kit.SUBAGENT_TARGET, render.brief_file(c, role))
            self.assertIn(kit.BACKGROUND, render.brief_file(c, role))
        self.assertEqual(kit.label("Apply", "Acme - Field CTO"), "Apply: Acme - Field CTO")


class LeadSkill(unittest.TestCase):
    """A bare /employ loads only SKILL.md; every other flow reads rules.md first (owner, 2026-11-04: the Lead
    started at 71k after /clear, partly from a 334-line SKILL.md loaded on every /employ)."""

    def test_skill_is_slim_says_when_to_read_the_rules_and_the_rules_print_whole(self):
        from crewkit.crew import flow
        skill = (render.ROOT / "skills/employ/SKILL.md").read_text()
        rules = (render.ROOT / "skills/employ/rules.md").read_text()
        self.assertLess(len(skill), 14000)
        self.assertIn("employmentcrew scouts quiet --ws <ws>", skill)
        self.assertIn("read `<crew>/skills/employ/rules.md` whole", skill)
        self.assertIn("Tokens this cycle", skill)
        self.assertNotIn("## Rules that hold in every flow", skill)
        for heading in ("## Rules that hold in every flow", "## Working with role subagents", "## Scheduling"):
            self.assertIn(heading, rules)
        self.assertEqual(flow.show(render.ROOT, "rules", []), rules)


class Commands(unittest.TestCase):
    def test_the_skill_writes_every_command_out_and_each_tool_is_a_subcommand(self):
        from crewkit.crew.lint import check_skills

        from employmentcrew.main import COMMANDS, ROOT

        self.assertEqual(check_skills(ROOT / "skills"), [])
        text = "\n".join(p.read_text() for p in (ROOT / "skills").rglob("*.md"))
        from crewkit import app

        named = set(re.findall(r"`employmentcrew (\w+)", text)) - {"render"}
        self.assertEqual(named - set(app.table(COMMANDS)), set())  # crewkit's installer and commands, then the crew's
