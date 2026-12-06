import datetime
import importlib.util
import json
import os
import re
import shutil
import tempfile
import time
import unittest

import yaml
from pathlib import Path
from unittest import mock

from employmentcrew.brief import brief
from employmentcrew.tools import workspace

ROOT = Path(__file__).resolve().parents[1]
try:  # the CrewAI path needs the `run` extra: uv run --extra run python -m unittest discover -s tests
    from employmentcrew.crew import GATES, TOOLS, config
    from employmentcrew.tools.custom_tool import ats_gate
    HAVE_CREWAI = True
except ModuleNotFoundError as e:
    if (e.name or "").split(".")[0] not in ("crewai", "crewai_tools"):
        raise
    HAVE_CREWAI = False



def have_chrome() -> bool:
    """build_resume's own lookup: $EMPLOYMENTCREW_CHROME, PATH, then the macOS app."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_resume", ROOT / "src/employmentcrew/tools/build_resume.py")
    build_resume = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build_resume)
    try:
        return bool(build_resume.find_chrome())
    except SystemExit:
        return False


FIXTURE = ROOT / "tests/fixtures/workdir"
WS = FIXTURE
BASE = WS / "resumes/base/field-cto.md"


@unittest.skipUnless(HAVE_CREWAI, "needs the run extra")
class Config(unittest.TestCase):
    def test_every_task_names_a_known_agent_and_context(self):
        cfg = config()
        for name, task in cfg.tasks.items():
            self.assertIn(task.get("agent", cfg.manager), cfg.agents, name)
            for prior in task.get("context", []):
                self.assertIn(prior, cfg.tasks, name)
            if task.get("gate"):
                self.assertIn(task["gate"], GATES, name)

    def test_the_crewai_run_builds_without_the_claude_code_tasks(self):
        from crewkit.builder import build_crew

        with mock.patch.dict(os.environ, {"CREW_LLM_BACKEND": "plan"}):
            crew = build_crew(config(), list(config().tasks), {"workspace": str(WS), "posting_url": "-", "folder": "x", "resumes_dir": "-", "owner": "Alex Example", "target_title": "Field CTO", "base_resume": str(BASE)}, TOOLS, GATES)
        self.assertEqual([t.name for t in crew.tasks], ["score_postings", "tailor_resume"])
        self.assertIsNotNone(crew.tasks[1].guardrail)

    def test_the_skill_names_only_tasks_that_exist(self):
        cfg = config()
        flows = "\n".join(p.read_text() for p in (ROOT / "skills/employ").rglob("*.md"))
        for name in re.findall(r"brief\.py (\w+)", flows):
            self.assertIn(name, cfg.tasks)
        for path in re.findall(r"<crew>/([\w./-]+[\w/])", flows):
            self.assertTrue((ROOT / path).exists() or "<" in path or path.startswith(".upload"), path)


class Brief(unittest.TestCase):
    def test_the_tailor_brief_carries_its_rules_and_fills_what_it_is_given(self):
        text = brief("tailor_resume", {"folder": "ws/applications/x", "workspace": str(WS)})
        self.assertIn("Tailor brief: tailor_resume", text)
        self.assertTrue(text.startswith("## Primary edicts\n"), "crewkit's edicts come before the role")
        self.assertIn("1. Never add Claude attribution of any kind (Co-Authored-By,", text)
        self.assertLess(text.index("## Primary edicts"), text.index("# Tailor brief"))
        self.assertIn("ws/applications/x/posting.md", text)
        self.assertIn("for Alex Example", text)
        self.assertIn(str(BASE), text)
        self.assertNotIn("{owner}", text)
        self.assertIn("keywords.txt: the posting's must-have terms that the bank supports", text)
        self.assertIn("Return: 5 lines", text)


class Workspace(unittest.TestCase):
    def test_resolve_finds_the_owner_from_the_folder_a_file_or_the_workspace_itself(self):
        for start in (FIXTURE, BASE, BASE.parent):
            info = workspace.describe(workspace.root_of(str(start)))
            self.assertEqual(info["ws"], str(WS))
            self.assertTrue(info["exists"])
            self.assertEqual(info["file_prefix"], "Alex_Example")
            self.assertEqual(info["base_resume"], str(BASE))

    def test_init_starts_a_fresh_workspace_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "My Resume.pdf").write_bytes(b"%PDF")
            info = workspace.init(Path(tmp))
            ws = Path(info["ws"])
            self.assertEqual(info["resumes"], ["My Resume.pdf"])
            self.assertFalse(info["exists"] and info["owner"])
            for f in ("AGENTS.md", "CLAUDE.md", "state/state.md", "facts/facts.yaml", "state/targets.yaml",
                      "voice/voice.md", "state/workspace.yaml", "applications/log.json",
                      "profile/linkedin.live.md", "journal/README.md", "evidence/README.md", "archive/README.md"):
                self.assertTrue((ws / f).exists(), f)
            self.assertIn("kind: none", (ws / "state/workspace.yaml").read_text())
            self.assertEqual(workspace.describe(Path(tmp))["vcs"]["commit"], "ask")
            (ws / "state/state.md").write_text("mine")
            workspace.init(Path(tmp))
            self.assertEqual((ws / "state/state.md").read_text(), "mine")

    def test_the_voice_directive_is_the_workspaces_own(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace.init(Path(tmp))
            self.assertIsNone(workspace.describe(Path(tmp))["voice_directive"])  # the template leaves it empty
            settings = Path(tmp) / "state/workspace.yaml"
            settings.write_text(settings.read_text().replace("voice_directive:", "voice_directive: ~/styles/alex.md"))
            self.assertEqual(workspace.describe(Path(tmp))["voice_directive"], "~/styles/alex.md")
        rules = (ROOT / "skills/employ/rules.md").read_text() + (ROOT / "knowledge/voice.md").read_text()
        self.assertNotRegex(rules, r"~/\.claude/skills/\w+")  # no owner's directive is named in the crew


class Layout(unittest.TestCase):
    def test_the_crew_holds_no_owner_data(self):
        for old in ("data", "output", "profile", "resumes", "letters"):
            self.assertFalse((ROOT / old).exists(), f"{old}/ belongs in a workspace, not the crew")

    def test_the_template_map_is_the_one_layout_yaml_renders_and_every_path_has_a_place(self):
        text = (workspace.TEMPLATE / "AGENTS.md").read_text()
        self.assertIn(workspace.render_map(), text)
        for row in workspace.LAYOUT["map"]:
            top = row["path"].split("/")[0]
            self.assertTrue((workspace.TEMPLATE / top).exists(), row["path"])
        for name in ("facts", "targets", "state", "settings", "decisions", "voice", "log", "agents"):
            self.assertTrue((workspace.TEMPLATE / workspace.PATHS[name]).is_file(), name)

    def test_every_role_has_a_slice_in_the_template_and_its_brief_reads_it(self):
        from employmentcrew import render
        roles = workspace.TEMPLATE / workspace.PATHS["knowledge"] / "roles"
        index = (workspace.TEMPLATE / workspace.PATHS["knowledge"] / "INDEX.md").read_text()
        for role in yaml.safe_load((render.CONFIG / "agents.yaml").read_text()):
            name = role.replace("_", "-")
            self.assertTrue((roles / f"{name}.md").is_file(), name)
            self.assertIn(f"roles/{name}.md", index)
        self.assertIn("knowledge/roles/<role>.md", render.RULES)
        self.assertIn("state/decisions.md", render.RULES)

    def test_write_map_refreshes_an_old_table_and_leaves_the_rest(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "AGENTS.md"
            f.write_text("# Mine\n\nkept\n\n" + workspace.MAP_OPEN + "\n| old |\n" + workspace.MAP_CLOSE + "\n\ntail\n")
            self.assertTrue(workspace.write_map(Path(tmp)))
            text = f.read_text()
            self.assertIn(workspace.render_map(), text)
            self.assertTrue(text.startswith("# Mine\n\nkept") and text.endswith("tail\n"))
            self.assertFalse(workspace.write_map(Path(tmp)))


class Sdlc(unittest.TestCase):
    """`employmentcrew sdlc` is crewkit's own command; init also maps what it writes."""

    def run_sdlc(self, *args):
        import subprocess
        import sys

        cli = str(Path(sys.executable).with_name("employmentcrew"))
        return subprocess.run([cli, "sdlc", *args], capture_output=True, text=True)

    def files(self, d):
        return {str(p.relative_to(d)): p.read_bytes() for p in Path(d).rglob("*") if p.is_file()}

    def test_init_on_a_live_workspace_writes_the_deliverables_and_its_map_and_nothing_else(self):
        from crewkit.sdlc import DELIVERABLES

        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(WS, tmp, dirs_exist_ok=True)
            agents = Path(tmp) / "AGENTS.md"
            agents.write_text("# Acme search\n\n" + workspace.MAP_OPEN + "\n| old |\n" + workspace.MAP_CLOSE + "\n\ntail\n")
            before = self.files(tmp)
            self.assertIn("no brief.md", self.run_sdlc("--ws", tmp, "status").stdout)
            out = self.run_sdlc("--ws", tmp, "init")
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn("map: ", out.stdout)
            after = self.files(tmp)
            self.assertEqual(set(after) - set(before), set(DELIVERABLES))
            self.assertEqual({k: v for k, v in after.items() if k in before and k != "AGENTS.md"},
                             {k: v for k, v in before.items() if k != "AGENTS.md"})
            self.assertEqual(agents.read_text(), "# Acme search\n\n" + workspace.render_map() + "\n\ntail\n")
            for rel in ("brief.md", "interview.md", "requirements.md", "design/", "development.md"):
                self.assertIn(f"\n- `{rel}`: ", agents.read_text())
            self.assertIn("stage brief", self.run_sdlc("--ws", tmp, "status").stdout)
            self.assertEqual(workspace.describe(Path(tmp))["resumes"], workspace.describe(WS)["resumes"])
            self.assertIn("map: ", self.run_sdlc("--ws", tmp, "init").stdout)
            self.assertEqual(self.run_sdlc("--ws", tmp, "approve", "requirements", "--words", "yes").returncode, 1)
            self.assertEqual(self.run_sdlc("nonsense").returncode, 2)
            self.assertIn("The agent SDLC", self.run_sdlc("guide").stdout)

    def test_workspace_init_scaffolds_only_a_new_folder(self):
        with tempfile.TemporaryDirectory() as new, tempfile.TemporaryDirectory() as live:
            workspace.init(Path(new))
            self.assertTrue((Path(new) / "requirements.md").is_file())
            self.assertTrue((Path(new) / "design/index.md").is_file())
            shutil.copytree(WS, live, dirs_exist_ok=True)
            workspace.init(Path(live))
            self.assertFalse((Path(live) / "brief.md").exists(), "an existing workspace adopts it by `sdlc init`")


class Migrate(unittest.TestCase):
    def test_an_agents_employ_workspace_moves_into_the_layout_and_the_log_follows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            old = root / "agents/employ"
            for rel, text in {"facts.yaml": "person: {name: Alex Example}\n", "targets.yaml": "queries: [cto]\n",
                              "state.md": "s", "workspace.yaml": "vcs: {kind: drive}\n", "voice.md": "v",
                              "facts-prose.yaml": "draft", "record/history.yaml": "positions: []\n",
                              "record/retired-2026-10-24/history.yaml": "old", "evidence-2026-10-20/a.jsonl": "{}\n",
                              "applications/_scout/2026-10-20.md": "scores",
                              "applications/2026-10-20-acme-field-cto/posting.md": "p",
                              "applications/2026-10-21-beta-cto/posting.md": "q"}.items():
                (old / rel).parent.mkdir(parents=True, exist_ok=True)
                (old / rel).write_text(text)
            (old / "applications/log.json").write_text(json.dumps([
                {"date": "2026-10-20", "company": "Acme", "role": "Field CTO",
                 "folder": "applications/2026-10-20-acme-field-cto", "pdf": "2026-10-20 Acme - Field CTO/R.pdf"},
                {"date": "2026-10-21", "company": "Beta", "role": "CTO: Platform", "folder": "applications/2026-10-21-beta-cto"}]))
            (root / "2026-10-20 Acme - Field CTO").mkdir()
            (root / "2026-10-20 Acme - Field CTO/R.pdf").write_bytes(b"%PDF")
            (root / "agents/status.md").write_text("t")
            self.assertTrue(workspace.describe(root)["legacy"])
            dry = workspace.migrate(root)
            self.assertTrue((old / "facts.yaml").exists(), "a dry run moves nothing")
            self.assertEqual(dry["folders"]["2026-10-21-beta-cto"], "2026-10-21 Beta - CTO Platform")
            workspace.migrate(root, apply=True)
            for rel in ("facts/facts.yaml", "state/targets.yaml", "state/state.md", "state/workspace.yaml",
                        "voice/voice.md", "record/history.yaml", "evidence/2026-10-20/a.jsonl",
                        "applications/scout/2026-10-20.md", "applications/2026-10-20 Acme - Field CTO/posting.md",
                        "applications/2026-10-20 Acme - Field CTO/R.pdf", "applications/2026-10-21 Beta - CTO Platform/posting.md",
                        "applications/status.md", "archive/facts-prose.yaml", "archive/record-retired-2026-10-24/history.yaml",
                        "AGENTS.md", "CLAUDE.md"):
                self.assertTrue((root / rel).exists(), rel)
            self.assertFalse((root / "agents").exists())
            self.assertFalse((root / "2026-10-20 Acme - Field CTO").exists())
            log = json.loads((root / "applications/log.json").read_text())
            self.assertEqual(log[0]["folder"], "applications/2026-10-20 Acme - Field CTO")
            self.assertEqual(log[0]["pdf"], "applications/2026-10-20 Acme - Field CTO/R.pdf")
            self.assertEqual(log[1]["folder"], "applications/2026-10-21 Beta - CTO Platform")
            manifest = json.loads(next((root / "archive").glob("migration-*.json")).read_text())
            self.assertIn(["agents/employ/facts.yaml", "facts/facts.yaml"], manifest["moves"])
            info = workspace.describe(root)
            self.assertTrue(info["exists"])
            self.assertFalse(info["legacy"])
            self.assertEqual(workspace.migrate(root)["moves"], 0)


@unittest.skipUnless(HAVE_CREWAI and shutil.which("pdftotext") and have_chrome(), "needs the run extra, pdftotext and Chrome")
class Gate(unittest.TestCase):
    def test_the_base_resume_passes_and_an_unsourced_figure_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(WS, Path(tmp) / "ws")
            folder = Path(tmp) / "ws/applications/2026-10-16 Acme - Field CTO"
            folder.mkdir(parents=True)
            shutil.copy(BASE, folder / "resume.md")
            gate = ats_gate({"folder": folder})
            self.assertEqual(gate("out"), (True, "out"))
            text = BASE.read_text().replace("- ", "- Grew revenue 987% while ", 1)
            (Path(folder) / "resume.md").write_text(text)
            ok, feedback = gate("out")
            self.assertFalse(ok)
            self.assertIn("987%", feedback)


def load_ats_check():
    import importlib.util

    spec = importlib.util.spec_from_file_location("ats_check", ROOT / "src/employmentcrew/tools/ats_check.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Letter(unittest.TestCase):
    TEXT = ("ALEX EXAMPLE\nCTO\nAnytown, CO | j@example.com\n\nDear team,\n\nOne.\n\nTwo.\n\n"
            "Kindest regards,\nAlex Example\nAnytown, CO | j@example.com\n")

    def build(self):
        spec = importlib.util.spec_from_file_location("build_resume", ROOT / "src/employmentcrew/tools/build_resume.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_a_letter_takes_the_resume_header_a_rule_and_spaced_paragraphs(self):
        page = self.build().to_html(self.TEXT, letter=True)
        self.assertIn("<h1>ALEX EXAMPLE</h1>", page)
        self.assertIn('<div class="title">CTO</div>', page)
        self.assertIn(".contact { margin-bottom: 0; border-bottom: 1px solid #000;", page)
        self.assertIn("@page { margin: 0.5in 1.2in; }", page)
        self.assertIn("<p>One.</p><p>Two.</p>", page)
        self.assertIn("<p>Kindest regards,<br>Alex Example</p>", page)  # closing contact line dropped
        self.assertNotIn("<img", page)

    def test_the_signature_sits_between_the_closing_and_the_name(self):
        with tempfile.NamedTemporaryFile(suffix=".png") as png:
            png.write(b"\x89PNG fake")
            png.flush()
            page = self.build().to_html(self.TEXT, letter=True, signature=png.name)
        self.assertRegex(page, r'<p>Kindest regards,<img class="signature" alt="" src="data:image/png;base64,[^"]+">Alex Example</p>')


    def test_a_closing_contact_line_without_the_city_is_dropped_too(self):
        header = "Anytown, CO | j@example.com | +1 555 0100 | linkedin.com/in/j"
        lines = ["One.", "", "Kindest regards,", "Alex Example", "j@example.com | +1 555 0100 | linkedin.com/in/j"]
        with tempfile.NamedTemporaryFile(suffix=".png") as png:
            png.write(b"\x89PNG fake")
            png.flush()
            body = self.build().letter_html(lines, header, png.name)
        self.assertRegex(body, r'<p>Kindest regards,<img class="signature"[^>]+>Alex Example</p>')
        self.assertNotIn("linkedin.com", body)

    def test_a_closing_line_that_is_not_the_contact_line_stays(self):
        body = self.build().letter_html(["One.", "", "Kindest regards,", "Alex Example"], "Anytown, CO | j@example.com")
        self.assertIn("<p>Kindest regards,<br>Alex Example</p>", body)


class Wording(unittest.TestCase):
    def test_a_summary_that_only_swaps_the_role_noun_is_stock(self):
        ats = load_ats_check()
        base = BASE.read_text().replace(
            "must become a system in production.",
            "must become a system in production. I believe customers deserve software that just works.")
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "field-cto.md").write_text(base)
            swapped = base.replace("Experienced Field CTO", "Experienced solutions engineering leader")
            self.assertEqual(ats.stock_summary(swapped, tmp), "field-cto.md")
            tailored = base.replace("just works.", "just works. A sentence written for this posting alone.")
            self.assertIsNone(ats.stock_summary(tailored, tmp))
        self.assertIsNone(ats.stock_summary(BASE.read_text(), BASE.parent))  # one sentence: nothing to repeat

    def test_a_phrasing_the_bank_corrects_is_caught_and_its_fix_named(self):
        ats = load_ats_check()
        facts = {"phrasing": [{"avoid": "(?i)rockstar engineer", "use": "staff engineer"}]}
        hits = ats.phrasing_hits("- Serve as the Rockstar engineer of a crew.", facts)
        self.assertEqual(hits, ["'Rockstar engineer' -> staff engineer"])
        self.assertEqual(ats.phrasing_hits("- Serve as the staff engineer.", facts), [])
        self.assertEqual(ats.phrasing_hits("anything", {}), [])


class Wake(unittest.TestCase):
    """`employmentcrew wake check` runs crewkit.wake, the command the Lead's wake cron names."""

    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home)
        patch = mock.patch.dict(os.environ, {"HOME": str(self.home)})
        patch.start()
        self.addCleanup(patch.stop)

    def transcript(self, sid, rows):
        path = self.home / ".claude/projects/p" / f"{sid}.jsonl"
        path.parent.mkdir(parents=True)
        path.write_text("".join(json.dumps(r) + "\n" for r in rows))
        return path

    def check(self, sid):
        import contextlib
        import io
        import sys

        from employmentcrew import main
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["employmentcrew", "wake", "check", "--session", sid]), \
                contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as e:
            main.main()
        return e.exception.code, out.getvalue()

    def test_wake_check_runs_through_the_dispatch_table(self):
        from crewkit import app

        from employmentcrew.main import COMMANDS
        self.assertEqual(app.table(COMMANDS)["wake"], "crewkit.wake")  # crewkit's, in every crew
        self.transcript("s-idle", [{"type": "user", "timestamp": "2026-11-30T01:00:00Z",
                                    "message": {"role": "user", "content": "hello"}}])
        self.assertEqual(self.check("s-idle"), (0, "nothing in flight\n"))

    def test_an_agent_silent_for_31_minutes_is_flagged_and_exits_1(self):
        at = time.time() - 31 * 60
        stamp = datetime.datetime.fromtimestamp(at, datetime.UTC).isoformat()
        path = self.transcript("s-busy", [
            {"type": "assistant", "timestamp": stamp, "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "t1", "name": "Agent",
                 "input": {"description": "Scout: Example board", "run_in_background": True}}]}},
            {"type": "user", "timestamp": stamp, "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "t1", "content": "launched"}]},
             "toolUseResult": {"status": "async_launched", "agentId": "a1", "description": "Scout: Example board"}}])
        sub = path.with_suffix("") / "subagents" / "agent-a1.jsonl"
        sub.parent.mkdir(parents=True)
        sub.write_text("{}\n")
        os.utime(sub, (at, at))
        code, out = self.check("s-busy")
        self.assertEqual(code, 1)
        self.assertIn("Scout: Example board", out)
        self.assertTrue(out.rstrip().endswith("silent"), out)


class ScoutFlow(unittest.TestCase):
    def test_a_full_run_goes_to_the_background_under_a_timeout(self):
        text = re.sub(r"\s+", " ", (ROOT / "skills/employ/flows/scout.md").read_text())
        self.assertIn("run it with run_in_background as `timeout 45m employmentcrew scouts run <name> --full --ws <ws>`",
                      text)
        self.assertIn("`timeout 45m employmentcrew scouts eightfold <slug> --ws <ws>`", text)
        self.assertNotIn("run a `--full` one in the background", text)


if __name__ == "__main__":
    unittest.main()
