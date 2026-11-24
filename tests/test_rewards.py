"""XP rules and lesson completion (ui/rewards.py).

Run from the repo root:  python -m unittest tests.test_rewards
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ui.activity_content import ACTIVITIES  # noqa: E402
from ui.rewards import (  # noqa: E402
    AWARDED_KEY,
    LESSON_XP,
    award_once,
    complete_if_mastered,
    complete_mastered,
    lesson_mastered,
)
from ui.walkthrough_content import WALKTHROUGHS  # noqa: E402


class TestAwardOnce(unittest.TestCase):
    def test_each_token_pays_once(self):
        state = {"xp": 5}
        self.assertEqual(award_once("quiz:Elementary:1", 10, state), 10)
        self.assertEqual(award_once("quiz:Elementary:1", 10, state), 0)
        self.assertEqual(award_once("quiz:Elementary:2", 10, state), 10)
        self.assertEqual(state["xp"], 25)
        self.assertEqual(state[AWARDED_KEY], ["quiz:Elementary:1", "quiz:Elementary:2"])

    def test_starts_a_record_when_there_is_none(self):
        for state in ({}, {AWARDED_KEY: None}):
            with self.subTest(state=state):
                self.assertEqual(award_once("coin_spin", 10, state), 10)
                self.assertEqual(state["xp"], 10)


class TestCompletion(unittest.TestCase):
    def test_every_lesson_needs_its_walkthrough_and_activity(self):
        self.assertEqual(set(WALKTHROUGHS), set(ACTIVITIES))
        for flags in ({}, {"wt_EL1_done": True}, {"act_EL1_done": True}):
            with self.subTest(flags=flags):
                self.assertFalse(lesson_mastered("EL1", dict(flags)))
        self.assertTrue(lesson_mastered("EL1", {"wt_EL1_done": True, "act_EL1_done": True}))

    def test_completes_once_with_xp(self):
        state = {"xp": 20, "completed_lessons": [], "wt_EL1_done": True}
        self.assertFalse(complete_if_mastered("EL1", state))
        state["act_EL1_done"] = True
        self.assertTrue(complete_if_mastered("EL1", state))
        self.assertFalse(complete_if_mastered("EL1", state))
        self.assertEqual(state["completed_lessons"], ["EL1"])
        self.assertEqual(state["xp"], 20 + LESSON_XP)

    def test_lessons_completed_before_mastery_rules_stay_complete(self):
        # Phase 1 let learners press "Mark lesson complete" without finishing; those lessons keep their status.
        state = {"xp": 40, "completed_lessons": ["EL2"]}
        self.assertEqual(complete_mastered(["EL1", "EL2"], state), [])
        self.assertEqual(state, {"xp": 40, "completed_lessons": ["EL2"]})

    def test_complete_mastered_sweeps_every_finished_lesson(self):
        state = {"xp": 0, "wt_EL1_done": True, "act_EL1_done": True, "wt_EL2_done": True}
        self.assertEqual(complete_mastered(["EL1", "EL2", "EL3"], state), ["EL1"])
        self.assertEqual(state["completed_lessons"], ["EL1"])


if __name__ == "__main__":
    unittest.main()
