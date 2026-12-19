import contextlib
import io
import json
import shutil
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from test_brain import Fixture, SOURCE

sys.path.insert(0, str(SOURCE / "Scripts"))
sys.path.insert(0, str(SOURCE / "Docs/_brain/lib"))
import stale
from agentlib.common import run
from agentlib.scope import scope


class WorkflowTests(Fixture):
    def cli(self, *args, expected=0):
        return self.run_python("Scripts/agent.py", *args, expected=expected)

    def test_context_and_impact_are_bounded_and_read_only(self):
        (self.root / "src").mkdir()
        (self.root / "src/Win.cs").write_text("public class VictoryRule {}\n", encoding="utf-8")
        self.cfg(lambda cfg: cfg["symbols_index"].update(roots=["../src"]))
        self.add_doc("victory.md", "---\ncode: [src/]\n---\n\n# Victory\n\n## Победа\n",
                     {"domain": "Project", "hint": "условия"})
        with (self.root / "Docs/_brain/glossary.md").open("a", encoding="utf-8") as handle:
            handle.write("\n| победа | VictoryRule | src/Win.cs |\n")
        self.build()
        before = self.snapshot()
        result = self.cli("context", "победа")
        self.assertIn("VictoryRule src/Win.cs:1", result)
        self.assertIn("victory.md:", result)
        self.assertIn("stale", result)
        self.assertLessEqual(len(self.cli("context", "победа", "--budget", "64")), 64)
        self.assertEqual(len(self.cli("context", "победа", "--limit", "1").splitlines()), 1)
        self.assertIn("victory.md", self.cli("impact", "src/Win.cs"))
        self.assertNotIn("victory.md", self.cli("impact", "src2/Win.cs"))
        self.assertIn("victory", self.cli("status", "--compact", "--domain", "Project"))
        self.assertEqual(before, self.snapshot())

    def test_affected_runs_global_checks_and_falls_back(self):
        (self.root / "template.json").unlink(missing_ok=True)
        self.build()
        path = self.root / ".agent/project.json"
        config = json.loads(path.read_text(encoding="utf-8"))
        config["verification"]["fast"] = [
            {"name": "global", "argv": ["{python}", "-c", "print('x'*5000)"]},
            {"name": "module", "paths": ["src/a"], "argv": ["{python}", "-c", "pass"]},
            {"name": "other", "paths": ["src/ab"], "argv": ["{python}", "-c", "print('Q'*5000);exit(1)"]}]
        path.write_text(json.dumps(config), encoding="utf-8")
        result = self.cli("verify", "affected", "--compact", "--path", "src/a/file")
        self.assertIn("PASS global", result)
        self.assertIn("PASS module", result)
        self.assertNotIn("other", result)
        self.assertLess(len(result), 500)
        log = Path(self.temp.name) / "check.log"
        result = self.cli("verify", "affected", "--compact", "--log", str(log),
                          "--path", "src/a", "--path", "misc", expected=1)
        self.assertIn("FAIL other", result)
        self.assertIn("Q" * 5000, log.read_text(encoding="utf-8"))
        self.assertLess(len(result), 2500)
        self.assertIn("fast module", self.cli("impact", "src/a/file"))
        self.cli("verify", "affected", "--path", "../escape", expected=1)

    @unittest.skipUnless(shutil.which("git"), "requires git")
    def test_scope_detects_staged_untracked_and_preexisting(self):
        root = self.root.resolve()
        cache = Path(self.temp.name) / "cache"

        def git(*args):
            result = run(root, ["git", "-c", "core.hooksPath=disabled-hooks", *args])
            self.assertEqual(0, result.returncode, result.stderr)

        git("init", "-q")
        git("add", ".")
        git("-c", "user.email=test@example.invalid", "-c", "user.name=Test", "-c",
            "commit.gpgsign=false", "commit", "-qm", "test")
        file = root / "AGENTS.md"
        file.write_text("before\n", encoding="utf-8")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            scope(root, "start", "test", ["AGENTS.md", "src"], cache)
            self.assertEqual(scope(root, "check", "test", [], cache), 0)
            file.write_text("after\n", encoding="utf-8")
            git("add", "AGENTS.md")
            self.assertEqual(scope(root, "check", "test", [], cache), 0)
            (root / "src2").mkdir()
            (root / "src2/тест.txt").write_text("outside", encoding="utf-8")
            self.assertEqual(scope(root, "check", "test", [], cache), 1)
        report = json.loads(output.getvalue().splitlines()[-1])
        self.assertEqual(report["outside"], ["src2/тест.txt"])
        self.assertEqual(report["review_preexisting"], ["AGENTS.md"])

    def test_git_directory_dates_and_dirty_paths(self):
        doc = {"meta": {"title": "test", "verified": "2020-01-01"}, "id": "test",
               "path": "doc", "auto": {"code": ["Scripts/"]}}
        for dirty in ("", "Scripts/lib/new.py"):
            responses = [str(self.root), "DATE:2026-01-01\nScripts/main.py", dirty, "", ""]
            with patch.object(stale, "_git", side_effect=responses):
                report, _ = stale.scan([doc], self.root, ".", lambda *_: "doc")
                self.assertEqual(report["test"]["file"], dirty or "Scripts/main.py")

    def test_metrics_dont_leak_or_invent_counters(self):
        trace = self.root / "trace.jsonl"
        events = [{"type": "item.completed", "item": {"type": "command_execution", "exit_code": 1,
                                                       "command": "private"}},
                  {"type": "turn.completed", "usage": {"input_tokens": 10, "cached_input_tokens": 2}},
                  {"type": "turn.completed", "usage": {"input_tokens": 8}}]
        trace.write_text("\n".join(map(json.dumps, events)), encoding="utf-8")
        result = self.run_python("Scripts/eval_agents.py", "metrics", str(trace))
        self.assertEqual(json.loads(result), {"command_count": 1, "failed_commands": 1, "observed_tool_items": 1,
                                              "turn_count": 2, "input_tokens": 18})
        trace.write_text('{"type":"turn.started"}', encoding="utf-8")
        self.run_python("Scripts/eval_agents.py", "metrics", str(trace), expected=1)
