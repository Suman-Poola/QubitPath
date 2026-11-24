"""Saved-progress snapshots (ui/storage.py): what gets saved, how it's restored, and that bad data is skipped.

Run from the repo root:  python -m unittest tests.test_storage
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ui.storage import SCHEMA_VERSION, _apply, migrate, restored_values, snapshot  # noqa: E402

LEVELS = ["Elementary", "Proficient", "Erudite"]
SETTINGS = {
    "learner_name": lambda v: isinstance(v, str) and 0 < len(v) <= 60,
    "learner_level_select": lambda v: v in LEVELS,
    "weekly_hours": lambda v: isinstance(v, (int, float)) and 1.0 <= v <= 12.0,
}

# A realistic session after a few lessons, including widget keys that must not be saved.
SESSION = {
    "completed_lessons": ["EL1", "EL2"],
    "xp": 140,
    "streak": 0,
    "quiz_history": [{"date": "2026-11-23 21:40", "level": "Elementary", "score_pct": 75.0}],
    "wt_EL1_step": 3,
    "wt_EL1_done": True,
    "wt_EL2_step": 1,
    "act_EL1_0_done": True,
    "act_EL1_done": True,
    "learner_name": "Ada",
    "learner_level_select": "Elementary",
    "weekly_hours": 5.5,
    # widget and per-visit keys that share prefixes or live alongside progress
    "wt_EL1_0_check": 1,
    "wt_EL2_1_result": ("Recipe", 100, {"0": 52, "1": 48}),
    "act_EL1_0_choice": 0,
    "chat_history": [{"role": "user", "content": "hi"}],
    "bandit_counts": {"Visual analogy": 3},
    "page": "Recorded Learning",
}


class TestSnapshot(unittest.TestCase):
    def test_round_trip_keeps_progress_flags_and_settings_only(self):
        blob = json.dumps(snapshot(SESSION, SETTINGS))
        restored = restored_values(migrate(json.loads(blob)), SETTINGS)
        expected = {k: SESSION[k] for k in (
            "completed_lessons", "xp", "streak", "quiz_history", "wt_EL1_step", "wt_EL1_done", "wt_EL2_step",
            "act_EL1_0_done", "act_EL1_done", "learner_name", "learner_level_select", "weekly_hours",
        )}
        self.assertEqual(restored, expected)

    def test_snapshot_is_versioned(self):
        self.assertEqual(snapshot(SESSION, SETTINGS)["v"], SCHEMA_VERSION)


class TestRestore(unittest.TestCase):
    def test_malformed_values_are_skipped(self):
        data = {
            "v": 1,
            "progress": {"xp": -5, "streak": "4", "completed_lessons": ["EL1", 2], "quiz_history": [{"level": "x"}]},
            "settings": {"learner_level_select": "Expert", "weekly_hours": 99, "learner_name": "Ada", "unknown": 1},
            "flags": {"wt_EL1_step": 2, "wt_EL1_0_check": 1, "act_EL1_done": "yes"},
        }
        self.assertEqual(restored_values(data, SETTINGS), {"learner_name": "Ada", "wt_EL1_step": 2})

    def test_unusable_snapshots_are_rejected(self):
        for data in (None, [], {}, {"v": "1"}, {"v": SCHEMA_VERSION + 1, "progress": {"xp": 10}}):
            with self.subTest(data=data):
                self.assertIsNone(migrate(data))

    def test_apply_restores_a_saved_blob(self):
        state: dict = {}
        _apply({"ok": True, "blob": json.dumps(snapshot(SESSION, SETTINGS))}, state, SETTINGS)
        self.assertEqual(state["xp"], 140)
        self.assertEqual(state["completed_lessons"], ["EL1", "EL2"])
        self.assertTrue(state["_progress_restored"])
        self.assertTrue(state["_progress_storage_ok"])

    def test_apply_with_nothing_saved_or_storage_blocked(self):
        for saved, ok in (({"ok": True, "blob": None}, True), ({"ok": False, "blob": None}, False), ({"ok": True, "blob": "{oops"}, True)):
            with self.subTest(saved=saved):
                state: dict = {}
                _apply(saved, state, SETTINGS)
                self.assertEqual(state, {"_progress_restored": True, "_progress_storage_ok": ok})

    def test_a_newer_version_is_never_loaded_or_overwritten(self):
        state: dict = {}
        _apply({"ok": True, "blob": json.dumps({"v": SCHEMA_VERSION + 1, "progress": {"xp": 999}})}, state, SETTINGS)
        self.assertNotIn("xp", state)
        self.assertTrue(state["_progress_read_only"])


if __name__ == "__main__":
    unittest.main()
