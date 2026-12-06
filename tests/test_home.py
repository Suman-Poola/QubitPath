"""Home's Continue and lesson path (ui/home.py).

Run from the repo root:  python -m unittest tests.test_home
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ui.home import continue_target, lesson_state, minutes_left  # noqa: E402

LESSONS = [{"id": f"EL{i}", "duration": 5} for i in range(1, 5)]


class TestContinue(unittest.TestCase):
    def test_target(self):
        self.assertEqual(continue_target(LESSONS, {})["id"], "EL1")
        self.assertEqual(continue_target(LESSONS, {"completed_lessons": ["EL1"]})["id"], "EL2")
        # A lesson already started wins over the first one not started.
        self.assertEqual(continue_target(LESSONS, {"completed_lessons": ["EL1"], "wt_EL3_step": 2})["id"], "EL3")
        self.assertIsNone(continue_target(LESSONS, {"completed_lessons": ["EL1", "EL2", "EL3", "EL4"]}))

    def test_states(self):
        state = {"completed_lessons": ["EL1"], "wt_EL3_step": 1}
        self.assertEqual([lesson_state(x["id"], "EL3", state) for x in LESSONS], ["done", "todo", "started", "todo"])
        self.assertEqual(lesson_state("EL2", "EL2", {}), "next")

    def test_minutes_left(self):
        self.assertEqual(minutes_left({"id": "EL2", "duration": 5}, {}), 5)
        self.assertEqual(minutes_left({"id": "EL2", "duration": 5}, {"wt_EL2_done": True}), 2)  # 4 of 6 steps done
        self.assertEqual(minutes_left({"id": "EL2", "duration": 5}, {"completed_lessons": ["EL2"]}), 1)


class TestHomePage(unittest.TestCase):
    def app(self, **state):
        from streamlit.testing.v1 import AppTest

        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=180)
        at.session_state["page"] = "Home"
        at.session_state["learner_level_select"] = "Elementary"
        for key, value in state.items():
            at.session_state[key] = value
        return self.run_ok(at)

    def run_ok(self, at):
        at.run()
        self.assertFalse(at.exception, [e.value for e in at.exception])
        return at

    def test_continue_opens_the_lesson_in_progress(self):
        at = self.app(completed_lessons=["EL1"], wt_EL2_step=2)
        button = at.button(key="home_continue_btn")
        self.assertEqual(button.label, "Continue lesson")
        button.click()
        self.run_ok(at)
        self.assertEqual(at.session_state["lesson_open"], "EL2")
        self.assertEqual(at.header[0].value, "Spin the magic coin")  # step 3, where it was left
        at.button(key="lp_dashboard").click()
        self.run_ok(at)
        self.assertEqual(at.session_state["page"], "Home")

    def test_path_shows_every_lesson_with_its_state(self):
        at = self.app(completed_lessons=["EL1"], wt_EL3_step=1)
        keys = [b.key for b in at.button if b.key and b.key.startswith("path_")]
        self.assertEqual(keys, ["path_done_EL1", "path_todo_EL2", "path_started_EL3", "path_todo_EL4"])
        self.assertIn("Done", at.button(key="path_done_EL1").label)
        at.button(key="path_todo_EL4").click()
        self.run_ok(at)
        self.assertEqual(at.session_state["lesson_open"], "EL4")

    def test_finished_pathway_and_explore_links(self):
        at = self.app(completed_lessons=["EL1", "EL2", "EL3", "EL4"])
        self.assertFalse(any(b.key == "home_continue_btn" for b in at.button))
        at.button(key="explore_quiz").click()
        self.run_ok(at)
        self.assertEqual(at.session_state["page"], "Quiz & Games")


if __name__ == "__main__":
    unittest.main()
