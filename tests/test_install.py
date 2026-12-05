# A clean-clone install: copy the repository's files (tracked and new, as a clone would hold them) to
# a temp folder, point HOME at another, run the crew's own install, and check what lands.
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
# The wake hook speaks only in a folder holding the fact bank, the path layout.yaml names for it.
MARKER = yaml.safe_load((ROOT / "src/employmentcrew/config/layout.yaml").read_text())["paths"]["facts"]
UV = os.environ.get("UV") or shutil.which("uv")  # the uv that launched us; the run extra puts an older one in .venv/bin


def uv(clone, home, *args, cwd=None):
    env = {**os.environ, "HOME": str(home), "XDG_CACHE_HOME": str(home / ".cache")}
    env.pop("EMPLOYMENTCREW_HOME", None)
    env.setdefault("UV_CACHE_DIR", subprocess.run([UV, "cache", "dir"], capture_output=True, text=True).stdout.strip())
    return subprocess.run([UV, "run", "--project", str(clone), *args], capture_output=True, text=True, env=env, cwd=cwd)


@unittest.skipUnless(UV, "needs uv")
class CleanClone(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="employ-clone-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.clone, self.home = self.tmp / "clone", self.tmp / "home"
        self.home.mkdir()
        files = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-co", "--exclude-standard", "-z"],
                               capture_output=True, text=True, check=True).stdout.split("\0")
        for f in filter(None, files):
            if (ROOT / f).is_file():
                (self.clone / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / f, self.clone / f)

    def test_install_links_the_skill_resolves_a_workspace_and_a_second_run_changes_nothing(self):
        r = uv(self.clone, self.home, "employmentcrew", "install")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("restart Claude Code", r.stdout)
        link = self.home / ".claude/skills/employ"
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.resolve(), (self.clone / "skills/employ").resolve())
        crew_path = self.home / ".config/employmentcrew/crew-path"
        self.assertEqual(Path(crew_path.read_text().strip()).resolve(), self.clone.resolve())

        target = self.tmp / "owner"
        target.mkdir()
        (target / "Resume.pdf").write_bytes(b"%PDF")
        script = self.clone / "src/employmentcrew/tools/workspace.py"
        r = uv(self.clone, self.home, "python", str(script), "resolve", str(target))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(json.loads(r.stdout)["exists"])
        r = uv(self.clone, self.home, "python", str(script), "init", str(target))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["resumes"], ["Resume.pdf"])
        self.assertTrue((target / MARKER).is_file())
        self.assert_wake_scoped(target)

        before = {p: p.read_text() for p in (crew_path, self.home / ".config/employmentcrew/install.json")}
        r = uv(self.clone, self.home, "employmentcrew", "install")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(before, {p: p.read_text() for p in before})
        self.assertEqual(link.resolve(), (self.clone / "skills/employ").resolve())

        r = uv(self.clone, self.home, "employmentcrew", "uninstall")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(link.exists() or link.is_symlink())

    def assert_wake_scoped(self, workspace):
        """The installed wake hook carries `--workspace`: it blocks in the workspace and is silent outside it."""
        groups = json.loads((self.home / ".claude/settings.json").read_text())["hooks"]["Stop"]
        [cmd] = [h["command"] for g in groups for h in g["hooks"] if "crewkit.wake" in h["command"]]
        self.assertIn(f" --workspace {MARKER} ", cmd)
        ev = {"hook_event_name": "Stop", "session_id": "0b7e6c1e-5f43-4d0a-9c1e-2d4b8a6f0e11",
              "transcript_path": str(ROOT / "tests/fixtures/wake/agent-open.jsonl")}

        def run(cwd):
            return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30,
                                  input=json.dumps({**ev, "cwd": str(cwd)})).stdout
        self.assertEqual(json.loads(run(workspace / "facts"))["decision"], "block")
        self.assertEqual(run(self.tmp), "", "silent outside the workspace")

    def test_the_cli_installs_without_crewai(self):
        r = uv(self.clone, self.home, "python", "-c",
               "import sys; sys.modules['crewai']=None; sys.modules['crewai_tools']=None; "
               "import employmentcrew.main, crewkit.install, employmentcrew.tools.workspace")
        self.assertEqual(r.returncode, 0, r.stderr)


class Helpers(unittest.TestCase):
    def test_upload_stages_in_the_cache_outside_the_crew(self):
        sys.path.insert(0, str(ROOT / "src"))
        from crewkit import upload

        with tempfile.TemporaryDirectory() as tmp:
            os.environ_backup = dict(os.environ)
            try:
                os.environ["HOME"], os.environ["XDG_CACHE_HOME"] = tmp, tmp + "/xdg"
                src = Path(tmp) / "r.pdf"
                src.write_bytes(b"%PDF")
                out = upload.stage("employmentcrew", str(src), "2026-10-16 Acme - Field CTO")
                self.assertTrue(out.is_file())
                self.assertNotIn(str(ROOT), str(out))
                self.assertEqual(out.parent.parent.name, "upload")
                upload.clear("employmentcrew", "2026-10-16 Acme - Field CTO")
                self.assertFalse(out.parent.exists())
                with self.assertRaises(SystemExit):
                    upload.stage("employmentcrew", str(src), "../x")
            finally:
                os.environ.clear()
                os.environ.update(os.environ_backup)
                del os.environ_backup

    def test_build_resume_names_what_is_missing(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("build_resume", ROOT / "src/employmentcrew/tools/build_resume.py")
        build_resume = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(build_resume)

        env = {"PATH": "/nonexistent"}
        with unittest.mock.patch.dict(os.environ, env, clear=True), \
                unittest.mock.patch.object(build_resume, "MAC_CHROME", "/nonexistent/chrome"):
            with self.assertRaises(SystemExit) as e:
                build_resume.find_chrome()
            self.assertIn("EMPLOYMENTCREW_CHROME", str(e.exception))



class StopHook(unittest.TestCase):
    """C2: the crew declares crewkit's stop line and its wake hook, each once, in crewkit's form, and only in
    pyproject.toml; the wake hook names the console command its `wake check` cron runs, and `--workspace` scopes
    it to sessions in a folder holding the fact bank, layout.yaml's `facts` (crewkit 0.20.2)."""

    def test_c2_the_stop_hooks_in_crewkits_form_and_none_in_the_skill(self):
        import tomllib
        from crewkit import stopline, wake
        project = tomllib.loads((ROOT / "pyproject.toml").read_text())
        stops = [h for h in project["tool"]["crewkit"]["hooks"] if h["event"] == "Stop"]
        self.assertIn("employmentcrew", project["project"]["scripts"])
        self.assertEqual(stops, [{"event": "Stop", "command": stopline.COMMAND.replace("{skill}", "employ")},
                                 {"event": "Stop", "command": wake.COMMAND.replace("{crew}", f"employmentcrew --workspace {MARKER}")}])
        front = (ROOT / "skills/employ/SKILL.md").read_text().split("---")[1]
        self.assertNotIn("hooks", front)


if __name__ == "__main__":
    unittest.main()
