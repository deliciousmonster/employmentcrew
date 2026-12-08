import json
import tempfile
import unittest
from pathlib import Path

import yaml

from crewkit.crew import flow
from crewkit.hooks import usage as ck

ROOT = Path(__file__).resolve().parents[1]
BUDGETS = yaml.safe_load((ROOT / "crew.spec.yaml").read_text())["usage"]["budgets"]


class usage:  # the report `employmentcrew usage` prints: crewkit.hooks.usage with the spec's command and budgets
    project_dir = staticmethod(ck.project_dir)
    text = staticmethod(ck.text)
    line = staticmethod(ck.line)

    @staticmethod
    def report(s, turn="last", top=5):
        return ck.report(s, turn, top, command="/employ", budgets=BUDGETS)

    @staticmethod
    def main(argv):
        return ck.crew_main(argv, root=ROOT, prog="employmentcrew")


def call(ctx, tool=None, tid="t1"):
    content = [{"type": "tool_use", "id": tid, "name": tool, "input": {"command": "ls"}}] if tool else []
    return {"type": "assistant", "message": {"usage": {"input_tokens": 4, "cache_read_input_tokens": ctx - 4},
                                             "content": content}}


def result(tid, n):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": tid, "content": "x" * n}]}}


class Usage(unittest.TestCase):
    def test_turns_lead_and_subagents(self):
        with tempfile.TemporaryDirectory() as d:
            s = Path(d) / "sess.jsonl"
            rows = [{"type": "user", "message": {"content": "/employ"}, "timestamp": "t0"},
                    call(70_000, "Bash", "b1"), result("b1", 500),
                    {"type": "assistant", "message": {"usage": {"input_tokens": 80_000},
                                                      "content": [{"type": "tool_use", "id": "a1", "name": "Agent", "input": {}}]}},
                    {"type": "user", "message": {"content": "<task-notification>done</task-notification>"}},
                    call(81_000),
                    {"type": "user", "message": {"content": "status?"}, "timestamp": "t1"}, call(82_000)]
            s.write_text("".join(json.dumps(r) + "\n" for r in rows))
            sub = Path(d) / "sess" / "subagents"
            sub.mkdir(parents=True)
            (sub / "agent-x.meta.json").write_text(json.dumps({"agentType": "employ-correspondent",
                                                               "description": "Inbox: test", "toolUseId": "a1"}))
            (sub / "agent-x.jsonl").write_text("".join(json.dumps(r) + "\n" for r in
                                                       [call(44_000, "Read", "r1"), result("r1", 9000), call(70_000)]))
            rep = usage.report(s, "all")
            first, second = rep["turns"]
            self.assertEqual((first["lead"]["start"], first["lead"]["end"], first["lead"]["added"]), (70_000, 81_000, 11_000))
            self.assertEqual(first["lead"]["top"][0]["chars"], 500)
            a, = first["agents"]
            self.assertEqual((a["start"], a["peak"], a["over"]), (44_000, 70_000, True))
            self.assertEqual(a["top"][0], {"chars": 9000, "tool": "Read ls"})
            self.assertEqual((second["prompt"], second["agents"]), ("status?", []))
            self.assertIn("OVER budget", usage.text(rep))
            self.assertEqual(rep["total"]["n_agents"], 1)
            self.assertEqual(rep["total"]["tokens"], 70_000 + 80_000 + 81_000 + 82_000 + 44_000 + 70_000)
            cycle = usage.report(s, "cycle")  # from the /employ prompt to the end, one turn
            self.assertEqual(len(cycle["turns"]), 1)
            self.assertEqual(cycle["total"]["tokens"], rep["total"]["tokens"])
            self.assertEqual(usage.line(cycle), "Tokens this cycle: 427.0k · API price: $0.00 (6 calls unpriced)")


class Session(unittest.TestCase):
    """C4: --session reads the session it names, through crewkit's session_path, not the newest by mtime."""

    def test_c4_session_names_an_older_session_over_the_newest(self):
        import contextlib
        import io
        import os
        from unittest import mock
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"HOME": d}):
            ws = Path(d).resolve() / "ws"
            ws.mkdir()
            pdir = usage.project_dir(ws)
            pdir.mkdir(parents=True)
            other = pdir.parent / "-elsewhere"  # a session started in another folder, which only session_path finds
            other.mkdir()
            for path, inp in ((other / "s0.jsonl", 1_000_000), (pdir / "s1.jsonl", 2_000), (pdir.parent / "trap.jsonl", 9)):
                rows = [{"type": "user", "message": {"content": "/employ"}},
                        {"type": "assistant", "message": {"id": path.stem, "model": "claude-sonnet-4-6",
                                                          "usage": {"input_tokens": inp}, "content": []}}]
                path.write_text("".join(json.dumps(r) + "\n" for r in rows))
            os.utime(other / "s0.jsonl", (1, 1))

            def run(*argv):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    usage.main(["--ws", str(ws), "--turn", "cycle", "--line", *argv])
                return out.getvalue().strip()
            self.assertEqual(run(), "Tokens this cycle: 2.0k · API price: $0.01")
            self.assertEqual(run("--session", "s0"), "Tokens this cycle: 1,000.0k · API price: $3.00")
            with self.assertRaises(SystemExit):
                run("--session", "../trap")


class Flow(unittest.TestCase):
    def test_head_lists_sections_and_a_section_prints_alone(self):
        head = flow.show(ROOT, "scout", [])
        self.assertIn("**Reads:**", head)
        self.assertIn("- Quiet check (", head)
        self.assertIn("- Steps (", head)
        self.assertNotIn("## Bot checks", head)
        one = flow.show(ROOT, "scout", ["bot checks"])
        self.assertTrue(one.startswith("## Bot checks"))
        self.assertLess(len(one), len(head) + 20_000)
        with self.assertRaises(SystemExit):
            flow.show(ROOT, "scout", ["no such section"])


class Due(unittest.TestCase):
    def test_chrome_boards_read_recently_are_skipped_and_mark_sets_the_inbox_window(self):
        from datetime import datetime, timedelta, timezone
        from employmentcrew.tools.scouts import Posting, due, mark, record_run
        now = datetime(2026, 11, 4, 18, 0, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as d:
            ws = Path(d)
            record_run(ws, "google", [Posting(title="x", company="y", url="u", source="google")], now=now - timedelta(hours=3))
            record_run(ws, "meta", [], now=now - timedelta(hours=30))
            got = due(ws, {"sources": ["greenhouse", "google", "meta", "hn", "linkedin"]}, now=now)
            self.assertEqual([r["source"] for r in got["chrome"]], ["greenhouse", "meta"])
            self.assertEqual([r["source"] for r in got["skipped"]], ["google"])
            mark(ws, "greenhouse", now=now)  # the sources: name files under the filter's name
            self.assertEqual([r["source"] for r in due(ws, {"sources": ["greenhouse"]}, now=now)["skipped"]], ["greenhouse"])
            self.assertNotIn("greenhouse", __import__("yaml").safe_load((ws / "state/scout-runs.yaml").read_text()))
            mark(ws, "inbox", now=now)
            self.assertEqual(due(ws, {}, now=now)["inbox_after"], int((now - timedelta(hours=1)).timestamp()))
            q = due(ws, {}, now=now)["inbox_query"]
            self.assertRegex(q, r"^in:inbox \{after:\d+ ")
            self.assertIn("from:jobalerts-noreply@linkedin.com", q)  # alerts behind the mark stay due
            self.assertLessEqual(len(q.split("{")[1].split("}")[0].split()), 15)  # one group keeps the date
