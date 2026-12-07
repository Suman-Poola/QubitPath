"""Security hardening: learner text shown as text, CSV cells that can't run, and limits on what can be typed.

Run from the repo root:  python -m unittest tests.test_safety
"""

from __future__ import annotations

import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ui.safety import as_plain_text, spreadsheet_safe  # noqa: E402


class TestPlainText(unittest.TestCase):
    def test_markdown_is_escaped(self):
        self.assertEqual(as_plain_text("![x](https://e.com/t.png)"), r"\!\[x\]\(https\://e\.com/t\.png\)")
        self.assertEqual(as_plain_text("**bold** $x$"), r"\*\*bold\*\* \$x\$")

    def test_plain_words_are_unchanged(self):
        self.assertEqual(as_plain_text("what is entanglement"), "what is entanglement")


class TestSpreadsheetSafe(unittest.TestCase):
    def test_formula_starts_are_neutralised(self):
        for value in ("=HYPERLINK(\"http://x\")", "+1", "-2+3", "@SUM(A1)", "\t=1", "\r=1"):
            with self.subTest(value=value):
                self.assertEqual(spreadsheet_safe(value), "'" + value)

    def test_other_values_are_unchanged(self):
        for value in ("Ada", "Quantum Explorer", 42, -1.5, None, ""):
            with self.subTest(value=value):
                self.assertEqual(spreadsheet_safe(value), value)


class TestServerConfig(unittest.TestCase):
    def test_protections_stay_on(self):
        config = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
        self.assertTrue(config["server"]["enableXsrfProtection"])
        self.assertTrue(config["server"]["enableCORS"])
        self.assertEqual(config["client"]["showErrorDetails"], "none")
        self.assertFalse(config["browser"]["gatherUsageStats"])

    def test_static_folder_serves_only_fonts(self):
        # enableStaticServing publishes everything in static/, so nothing but fonts and their licences may go there.
        files = [p for p in (ROOT / "static").rglob("*") if p.is_file()]
        self.assertTrue(files)
        for path in files:
            with self.subTest(path=path.name):
                self.assertEqual(path.parent, ROOT / "static" / "fonts")
                self.assertIn(path.suffix, {".woff2", ".txt"})

    def test_fonts_load_from_this_site(self):
        # Learners' browsers must not contact Google Fonts or any other outside server for the theme.
        text = (ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8")
        self.assertNotIn("http", text.split("[theme]", 1)[1])
        for face in tomllib.loads(text)["theme"]["fontFaces"]:
            with self.subTest(url=face["url"]):
                self.assertTrue(face["url"].startswith("app/static/fonts/"))
                self.assertTrue((ROOT / face["url"].removeprefix("app/")).is_file())


class TestProfessorChat(unittest.TestCase):
    def app(self):
        from streamlit.testing.v1 import AppTest

        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=180)
        at.session_state["page"] = "AI Professor"
        at.session_state["learner_level_select"] = "Proficient"
        return self.run_ok(at)

    def run_ok(self, at):
        at.run()
        self.assertFalse(at.exception, [e.value for e in at.exception])
        return at

    def test_questions_show_as_typed_text(self):
        at = self.app()
        at.chat_input[0].set_value("![pixel](https://example.com/p.png) what is a qubit?")
        self.run_ok(at)
        shown = at.chat_message[-2].markdown[0].value  # the learner's message, before Professor Qubit's answer
        self.assertTrue(shown.startswith(r"\!\[pixel\]"), shown)

    def test_long_questions_are_cut_and_history_is_capped(self):
        at = self.app()
        self.assertEqual(at.chat_input[0].max_chars, 500)
        at.chat_input[0].set_value("qubit " * 400)
        self.run_ok(at)
        self.assertLessEqual(len(at.session_state["chat_history"][-2]["content"]), 500)
        for _ in range(25):
            at.chat_input[0].set_value("what is superposition?")
            self.run_ok(at)
        history = at.session_state["chat_history"]
        self.assertEqual(len(history), 40)
        self.assertTrue(history[0]["content"].startswith("Welcome! I am Professor Qubit"), "the welcome stays")


if __name__ == "__main__":
    unittest.main()
