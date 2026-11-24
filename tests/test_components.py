"""Design-system components (ui/components.py) and the ?dev=components showcase.

Run from the repo root:  python -m unittest tests.test_components
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402

from ui.components import answer_option_html, feedback_html, path_html, pill_html, progress_ring_html  # noqa: E402


class TestComponentMarkup(unittest.TestCase):
    def test_text_is_escaped(self):
        self.assertIn("&lt;script&gt;", pill_html("<script>"))
        self.assertNotIn("<b>", feedback_html("info", "<b>bold</b>"))
        self.assertIn("Tom &amp; Jerry", answer_option_html("Tom & Jerry", "correct"))

    def test_feedback_never_relies_on_color_alone(self):
        for kind, spoken in (("success", "Correct"), ("error", "Not quite"), ("warning", "Heads up"), ("info", "Note")):
            with self.subTest(kind=kind):
                html = feedback_html(kind, "Message")
                self.assertIn('role="status"', html)
                self.assertIn(f'<span class="qp-sr-only">{spoken}: </span>', html)
                self.assertIn('class="qp-feedback-icon" aria-hidden="true"', html)

    def test_a_title_replaces_the_spoken_label(self):
        html = feedback_html("info", "Qubit 0 is on the right.", title="Tip:")
        self.assertIn("<b>Tip:</b>", html)
        self.assertNotIn("qp-sr-only", html)

    def test_progress_ring_clamps_and_labels(self):
        self.assertIn('aria-label="Elementary: 100%"', progress_ring_html(1.7, "Elementary"))
        self.assertIn('aria-label="Erudite: 0%"', progress_ring_html(-0.2, "Erudite"))
        self.assertIn(">25%<", progress_ring_html(0.25, "Proficient"))

    def test_answer_states_are_spoken(self):
        self.assertIn("Your answer, incorrect: ", answer_option_html("Always 1", "incorrect"))
        self.assertIn("Correct answer, not chosen: ", answer_option_html("Always 0", "missed"))
        self.assertNotIn("qp-sr-only", answer_option_html("Always purple"))

    def test_path_marks_the_current_lesson(self):
        html = path_html([("EL1", "5 min", "done"), ("EL2", "5 min", "current"), ("EL3", "5 min", "todo")])
        self.assertEqual(html.count('aria-current="step"'), 1)
        self.assertIn("Finished: ", html)
        self.assertIn("You are here: ", html)
        self.assertIn('aria-hidden="true">3</span>', html)


class TestShowcase(unittest.TestCase):
    def test_showcase_renders_every_accent(self):
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
        at.query_params["dev"] = "components"
        at.run()
        self.assertFalse(at.exception, [e.value for e in at.exception])
        self.assertTrue(any("Design-system showcase" in c.value for c in at.caption))
        self.assertFalse(at.sidebar.radio, "the showcase shouldn't render the app around it")
        for accent in ("Elementary", "Proficient", "Erudite"):
            with self.subTest(accent=accent):
                at.button_group(key="showcase_accent").set_value(accent).run()
                self.assertFalse(at.exception, [e.value for e in at.exception])


if __name__ == "__main__":
    unittest.main()
