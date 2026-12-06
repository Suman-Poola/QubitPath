"""The focus-mode lesson player (ui/lesson_player.py): where a lesson resumes, the answer feedback ladder,
completion and its summary, and the player's URL.

Run from the repo root:  python -m unittest tests.test_lesson_player
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ui.activity_content import ACTIVITIES  # noqa: E402
from ui.lesson_player import NUDGE, first_sentence, hint, lesson_progress, resume_position, steps  # noqa: E402
from ui.walkthrough_content import WALKTHROUGHS  # noqa: E402

def url(at) -> dict[str, str]:
    """The address bar's parameters. Streamlit's test runner gives each value as a list up to 1.60, a string after."""
    return {k: v[-1] if isinstance(v, list) else v for k, v in at.query_params.items()}


N_WALK = len(WALKTHROUGHS["EL2"])  # 4 steps; the last is a check
N_PARTS = len(ACTIVITIES["EL2"]["parts"])  # a coin race, then a check


class TestPosition(unittest.TestCase):
    def test_steps_are_walkthrough_then_parts_then_review_then_summary(self):
        self.assertEqual(steps("EL2", {}), [("walk", i) for i in range(N_WALK)] + [("part", 0), ("part", 1), ("end", 0)])
        with_missed = steps("EL2", {"lp_EL2_missed": [["walk", 3]]})
        self.assertEqual(with_missed[-2:], [("review", 0), ("end", 0)])

    def test_resume_position(self):
        self.assertEqual(resume_position("EL2", {}), 0)
        self.assertEqual(resume_position("EL2", {"wt_EL2_step": 2}), 2)
        self.assertEqual(resume_position("EL2", {"wt_EL2_step": 99}), N_WALK - 1)  # clamped
        self.assertEqual(resume_position("EL2", {"wt_EL2_done": True}), N_WALK)
        self.assertEqual(resume_position("EL2", {"wt_EL2_done": True, "act_EL2_0_done": True}), N_WALK + 1)
        done = {"wt_EL2_done": True, "act_EL2_0_done": True, "act_EL2_1_done": True}
        self.assertEqual(resume_position("EL2", done), N_WALK + N_PARTS)  # the summary
        self.assertEqual(resume_position("EL2", done | {"completed_lessons": ["EL2"]}), 0)  # review from the start

    def test_lesson_progress(self):
        total = N_WALK + N_PARTS
        self.assertEqual(lesson_progress("EL2", {}), (0, total))
        self.assertEqual(lesson_progress("EL2", {"wt_EL2_step": 2, "act_EL2_1_done": True}), (3, total))
        self.assertEqual(lesson_progress("EL2", {"wt_EL2_done": True}), (N_WALK, total))
        self.assertEqual(lesson_progress("EL2", {"completed_lessons": ["EL2"]}), (total, total))


class TestHints(unittest.TestCase):
    def test_hint_ladder(self):
        spec = {"options": ["a", "b", "c"], "answer": 1}
        self.assertEqual(hint(spec, 0, 1), NUDGE)
        self.assertEqual(hint(spec | {"hints": ["gentle", "stronger"]}, 0, 1), "gentle")
        self.assertEqual(hint(spec | {"hints": ["gentle", "stronger"]}, 2, 2), "stronger")
        self.assertEqual(hint(spec | {"hints": ["only"]}, 2, 3), "only")
        self.assertEqual(hint(spec | {"feedback": ["about a", "", "about c"], "hints": ["h"]}, 0, 1), "about a")
        self.assertEqual(hint(spec | {"feedback": ["about a", "", "about c"], "hints": ["h"]}, 1, 1), "h")

    def test_first_sentence(self):
        self.assertEqual(first_sentence("One. Two."), "One.")
        self.assertEqual(first_sentence("No full stop"), "No full stop")
        self.assertEqual(first_sentence("Is it 0.5? Yes."), "Is it 0.5?")


class PlayerTestCase(unittest.TestCase):
    def open(self, lesson: str = "EL2", level: str = "elementary", **state):
        from streamlit.testing.v1 import AppTest

        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=180)
        at.query_params.update(page="lesson", level=level, lesson=lesson)
        for key, value in state.items():
            at.session_state[key] = value
        return self.run_ok(at)

    def run_ok(self, at):
        at.run()
        self.assertFalse(at.exception, [e.value for e in at.exception])
        return at

    def press(self, at, key: str = "lp_primary"):
        at.button(key=key).click()
        return self.run_ok(at)

    @staticmethod
    def heading(at) -> str:
        return at.header[0].value


class TestPlayer(PlayerTestCase):
    def test_link_opens_focus_mode(self):
        at = self.open()
        self.assertEqual(at.session_state["lesson_open"], "EL2")
        self.assertEqual(len(at.sidebar), 0)  # no sidebar
        self.assertFalse(any(b.key == "nav_back_to_landing" for b in at.button))  # no page links
        self.assertEqual(self.heading(at), WALKTHROUGHS["EL2"][0]["title"])
        self.assertEqual(url(at), {"page": "lesson", "level": "elementary", "lesson": "EL2"})

    def test_unknown_lesson_link_falls_back_to_the_landing_page(self):
        at = self.open(lesson="ZZ9")
        self.assertNotIn("lesson_open", at.session_state)
        self.assertEqual(at.session_state["page"], "Welcome")

    def test_continue_walks_the_steps_and_saves_the_position(self):
        at = self.open()
        for i in range(1, 3):
            self.press(at)
            self.assertEqual(self.heading(at), WALKTHROUGHS["EL2"][i]["title"])
            self.assertEqual(at.session_state["wt_EL2_step"], i)
        self.press(at, "lp_back")
        self.assertEqual(at.session_state["wt_EL2_step"], 1)

    def test_a_question_needs_an_answer_then_gives_a_second_try_then_the_answer(self):
        at = self.open(wt_EL2_step=3)
        spec = WALKTHROUGHS["EL2"][3]["try"]
        wrong = [i for i in range(len(spec["options"])) if i != spec["answer"]]
        primary = at.button(key="lp_primary")
        self.assertEqual((primary.label, primary.disabled), ("Check", True))
        at.radio[0].set_value(wrong[0])
        self.run_ok(at)
        self.press(at)
        self.assertTrue(any(NUDGE in m.value for m in at.markdown))
        self.assertEqual((at.button(key="lp_primary").label, at.button(key="lp_primary").disabled), ("Check", True))
        at.radio[0].set_value(wrong[1])
        self.run_ok(at)
        self.press(at)
        self.assertEqual(at.button(key="lp_primary").label, "Continue")
        self.assertTrue(any(spec["why"] in m.value for m in at.markdown))
        self.assertEqual(at.session_state["lp_EL2_missed"], [["walk", 3]])
        self.press(at)  # on to the activity; leaving the last step finishes the walkthrough
        self.assertTrue(at.session_state["wt_EL2_done"])

    def test_missed_question_comes_back_and_lesson_completes_with_a_summary(self):
        parts = ACTIVITIES["EL2"]["parts"]
        at = self.open(wt_EL2_done=True, act_EL2_0_done=True, lp_EL2_missed=[["walk", 3]], xp=0)
        self.assertEqual(self.heading(at), parts[1]["title"])  # resumes at the first unfinished part
        at.radio[0].set_value(parts[1]["answer"])
        self.run_ok(at)
        self.press(at)  # Check: correct, so the part (and the activity) are done
        self.assertTrue(at.session_state["act_EL2_done"])
        self.press(at)  # Continue: the review
        self.assertEqual(self.heading(at), "One more look")
        at.radio[0].set_value(WALKTHROUGHS["EL2"][3]["try"]["answer"])
        self.run_ok(at)
        self.press(at)
        self.press(at)  # Continue: the summary
        self.assertEqual(self.heading(at), "Lesson complete!")
        self.assertIn("EL2", at.session_state["completed_lessons"])
        self.assertEqual(at.session_state["xp"], 60)  # activity 20 + lesson 40
        self.assertEqual(at.button(key="lp_primary").label, "Next lesson")
        self.press(at)
        self.assertEqual(at.session_state["lesson_open"], "EL3")
        self.assertEqual(url(at)["lesson"], "EL3")

    def test_unfinished_part_can_be_skipped_and_is_listed_at_the_end(self):
        parts = ACTIVITIES["EL2"]["parts"]
        at = self.open(wt_EL2_done=True)
        primary = at.button(key="lp_primary")
        self.assertEqual((primary.label, primary.disabled), ("Continue", True))  # the coin race isn't done
        self.press(at, "lp_skip")
        self.assertEqual(self.heading(at), parts[1]["title"])
        self.assertFalse(any(b.key == "lp_skip" for b in at.button))  # a question is answered, not skipped
        at.radio[0].set_value(parts[1]["answer"])
        self.run_ok(at)
        self.press(at)
        self.press(at)
        self.assertEqual(self.heading(at), "Almost there")
        self.assertNotIn("EL2", at.session_state["completed_lessons"])
        self.press(at, "lp_goto_part0")
        self.assertEqual(self.heading(at), parts[0]["title"])

    def test_dashboard_goes_home_from_wherever_the_lesson_opened(self):
        from streamlit.testing.v1 import AppTest

        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=180)
        at.session_state["page"] = "Recorded Learning"
        at.session_state["learner_level_select"] = "Proficient"
        self.run_ok(at)
        at.selectbox(key="lesson_select_Proficient").set_value(at.selectbox(key="lesson_select_Proficient").options[1])
        self.run_ok(at)
        self.press(at, "open_MS2")
        self.assertEqual(at.session_state["lesson_open"], "MS2")
        self.assertEqual(url(at)["page"], "lesson")
        self.press(at, "lp_dashboard")
        self.assertNotIn("lesson_open", at.session_state)
        self.assertEqual(at.session_state["page"], "Home")
        self.assertEqual(url(at)["page"], "home")

    def test_linked_lesson_closes_to_home(self):
        at = self.open()
        self.press(at, "lp_dashboard")
        self.assertEqual(at.session_state["page"], "Home")

    def test_every_lesson_opens(self):
        for level, prefix in (("elementary", "EL"), ("proficient", "MS"), ("erudite", "H")):
            for lesson_id in [i for i in WALKTHROUGHS if i.startswith(prefix)]:
                with self.subTest(lesson=lesson_id):
                    at = self.open(lesson_id, level)
                    self.assertEqual(self.heading(at), WALKTHROUGHS[lesson_id][0]["title"])


if __name__ == "__main__":
    unittest.main()
