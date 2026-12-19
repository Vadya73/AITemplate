import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from test_brain import Fixture, SOURCE

sys.path.insert(0, str(SOURCE / "Scripts"))
from agentlib.common import brain
from agentlib.benchmark import benchmark, report
from agentlib.evals import prepare, score


class AnalysisTests(Fixture):
    def cli(self, *args, **kwargs):
        return self.run_python("Scripts/agent.py", *args, **kwargs)

    def test_content_cache_tracks_renames_same_size_edits_and_corruption(self):
        symbols = brain(self.root).symbols
        src = self.root / "src"
        src.mkdir()
        file = src / "Type.cs"
        file.write_text("public class Alpha {}")
        cache = self.root.parent / "cache.json"
        stats = {}

        def scan():
            return symbols.render(symbols.scan(self.root / "Docs", ["../src"], cache=True, stats=stats))

        with patch.object(symbols, "cache_path", return_value=cache):
            self.assertIn("Alpha", scan())
            self.assertIn("Alpha", scan())
            self.assertEqual(stats["reused"], 1)
            clock = file.stat()
            file.write_text("public class Bravo {}")
            os.utime(file, ns=(clock.st_atime_ns, clock.st_mtime_ns))
            self.assertIn("Bravo", scan())
            self.assertEqual(stats["parsed"], 1)
            file = file.rename(src / "Renamed.cs")
            self.assertIn("src/Renamed.cs", scan())
            cache.write_text("{bad")
            self.assertIn("Bravo", scan())
            file.unlink()
            self.assertNotIn("Bravo", scan())
            self.assertEqual(json.loads(cache.read_bytes()), {})

    def test_no_implicit_provider_or_architecture_pass(self):
        self.assertIn("Approximate", self.cli("symbol", "Architecture", expected=2))
        self.assertIn("unavailable", self.cli("architecture", "src", expected=2))
        self.assertIn("unavailable", self.cli("references", "Foo", "--trusted-project", "../a.csproj", expected=2))
        self.cli("impact", "src", "--trusted-project", "file.csproj", expected=2)
        (self.root / ".agent/preferences.json").write_text('{"analysis":"lightweight"}')
        self.assertIn("Lightweight", self.cli("callers", "Foo", "--lsp", "missing", expected=2))

    def test_stdio_navigation(self):
        stub = self.root / "server.py"
        stub.write_text("""import json, sys
while True:
    header = sys.stdin.buffer.readline()
    size = int(header.split(b':')[1])
    sys.stdin.buffer.readline()
    req = json.loads(sys.stdin.buffer.read(size))
    if req['method'] == 'exit':
        break
    if 'id' not in req:
        continue
    result = {}
    if req['method'] == 'textDocument/references':
        assert req['params']['position'] == {'line': 0, 'character': 1}
        result = [{'uri':req['params']['textDocument']['uri'], 'range':{'start':{'line':1,'character':3}}}]
    msg = json.dumps({'jsonrpc':'2.0','id':req['id'],'result':result}).encode()
    sys.stdout.buffer.write(b'Content-Length: %d\\r\\n\\r\\n' % len(msg) + msg)
    sys.stdout.buffer.flush()
""")
        out = self.cli("references", "server.py:1:2", "--lsp", sys.executable, "-B", str(stub))
        self.assertIn("server.py:2:4", out)

    def test_plain_suite_and_retrieval_scoring(self):
        output = self.root.parent / "plain"
        self.assertEqual(prepare(self.root, output, "plain", "test", plain=True), 25)
        case = output / "overload"
        self.assertFalse((case / "workspace/AGENTS.md").exists())
        (case / "retrieval.json").write_text('["src/Combat.cs","src/Other.cs"]')
        metrics = score(self.root, case)["metrics"]
        self.assertEqual(metrics["retrieval_precision"], .5)
        self.assertEqual(metrics["retrieval_recall"], .5)
        self.assertIsNone(report(self.root, [output])["variants"]["plain"]["success_rate"])

    def test_small_benchmark(self):
        row = benchmark(self.root, None, 3, [5])["index"][0]
        self.assertEqual(row["warm"]["parsed"], 0)
        self.assertEqual(row["edit"]["parsed"], 1)

    @unittest.skipUnless(os.environ.get("AITEMPLATE_TEST_ROSLYN") == "1", "Optional .NET SDK integration")
    def test_roslyn(self):
        import subprocess
        self.cli("semantic", "setup")
        sdk = subprocess.check_output(["dotnet", "--version"], cwd=self.root, text=True).split(".")[0]
        (self.root / "Demo.csproj").write_text(f'<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>'
            f'<TargetFramework>net{sdk}.0</TargetFramework></PropertyGroup></Project>')
        (self.root / "NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>")
        subprocess.run(["dotnet", "restore", "Demo.csproj", "-p:NuGetAudit=false"], cwd=self.root, check=True,
                       capture_output=True, timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        (self.root / "Core").mkdir()
        (self.root / "UI").mkdir()
        (self.root / "Core/Item.cs").write_text("interface IItem { void Buy(int n); }\n"
            "class Item : IItem { public void Buy(int n) {} public void Buy(string s) {} }")
        (self.root / "UI/View.cs").write_text("class View { void Click() { new Item().Buy(5); } }")
        config = self.root / ".agent/project.json"
        obj = json.loads(config.read_bytes())
        obj["architecture"] = {"rules": [{"from": "UI", "forbid": ["Core"]}]}
        config.write_text(json.dumps(obj))
        opts = ["--trusted-project", "Demo.csproj"]
        self.assertIn("2 candidates", self.cli("symbol", "Item.Buy", *opts, expected=2))
        self.assertIn("UI/View.cs", self.cli("references", "Item.Buy(int)", *opts))
        self.assertNotIn("UI/View.cs", self.cli("references", "Item.Buy(string)", *opts))
        self.assertIn("View.Click", self.cli("callers", "Item.Buy(int)", *opts))
        self.assertIn("implementation", self.cli("implementations", "IItem", *opts))
        self.assertIn("UI/View.cs", self.cli("impact", "Core/Item.cs", "--semantic", *opts))
        self.assertIn("violation", self.cli("architecture", "UI", *opts, expected=1))
        self.assertIn("No matching", self.cli("architecture", "Core", *opts))
