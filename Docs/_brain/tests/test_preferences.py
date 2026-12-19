import json
from pathlib import Path

from test_brain import Fixture


class PreferenceTests(Fixture):
    def setUp(self):
        super().setUp()
        (self.root / "template.json").unlink(missing_ok=True)
        self.path = self.root / ".agent/preferences.json"
        self.path.unlink(missing_ok=True)

    def cli(self, *args, **kwargs):
        return self.run_python("Scripts/agent.py", "init", *args, **kwargs)

    def saved(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def test_russian_immediately_changes_all_remaining_prompts(self):
        output = self.cli(input="2\n1\n3\n3\n2\n1\n3\n2\n")
        rest = output.split("3. Other / Другой", 1)[1]
        for phrase in ("документацию", "подробно", "тесты", "проверки", "план", "зависимостями", "сохранены"):
            self.assertIn(phrase, rest)
        self.assertNotRegex(rest.split(".agent/")[0], "[A-Za-z]")
        self.assertEqual(self.saved(), dict(language="ru", docs_language="en", detail="detailed",
                                            tests="on-request", verification="fast", planning="complex",
                                            dependencies="avoid", analysis="balanced"))

    def test_english_and_partial_changes(self):
        self.cli("--show")
        self.assertFalse(self.path.exists())
        output = self.cli(input="1\n2\n" + "\n" * 6)
        self.assertIn("When should I add", output)
        self.assertEqual(self.saved()["docs_language"], "ru")
        self.cli("--tests", "on-request")
        self.cli("--defaults")
        self.assertEqual(self.saved()["language"], "en")
        self.assertEqual(self.saved()["tests"], "on-request")
        before = self.path.read_bytes()
        self.cli("--language", "../bad", expected=1)
        self.assertEqual(before, self.path.read_bytes())

    def test_custom_language_and_cancel(self):
        self.cli(input="2\n", expected=1)
        self.assertFalse(self.path.exists())
        self.cli(input="3\nEspañol\n3\n日本語\n" + "\n" * 6)
        self.assertEqual(self.saved()["language"], "Español")
        self.assertEqual(self.saved()["docs_language"], "日本語")
        self.cli("--language", "Русский")
        self.assertEqual(self.saved()["language"], "ru")

    def test_malformed_preferences_are_not_overwritten(self):
        self.path.write_bytes(b'{"tests":"unknown"}')
        self.cli("--defaults", expected=1)
        self.assertEqual(self.path.read_bytes(), b'{"tests":"unknown"}')
        self.run_python("Scripts/agent.py", "doctor", expected=1)

    def test_installer_prompts_only_on_fresh_interactive_install(self):
        if not (self.root / "Scripts/install_template.py").is_file():
            self.skipTest("Release installer only")
        self.run_python("Scripts/refresh_manifest.py", "--version", "3.1.0")
        target = Path(self.temp.name) / "target"
        target.mkdir()
        command = ("Scripts/install_template.py", str(target), "--interactive")
        preview = self.run_python(*command, "--dry-run", input="")
        self.assertNotIn("Reply language", preview)
        self.assertEqual(list(target.iterdir()), [])
        output = self.run_python(*command, input="Русский\n" + "\n" * 7)
        self.assertIn("Когда писать", output)
        path = target / ".agent/preferences.json"
        self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["language"], "ru")
        original = path.read_bytes()
        update = self.run_python(*command, "--update", input="1\n" + "\n" * 7)
        self.assertNotIn("Reply language", update)
        self.assertEqual(original, path.read_bytes())
