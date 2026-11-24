"""XP and lesson completion: XP rewards learning, once for each thing learned.

| Earned for                                         | XP | How often              |
|----------------------------------------------------|----|------------------------|
| Completing a lesson (walkthrough and activity done) | 40 | once per lesson        |
| Finishing a lesson's hands-on activity             | 20 | once per activity      |
| Answering a quiz question correctly                | 10 | once per question      |
| A lab prediction that matches the ideal pattern    | 25 | once per experiment    |
| Spinning the Magic Coin Machine                    | 10 | once                   |

Repeating something earns nothing, and nothing outside learning earns XP. A
lesson completes by itself once its walkthrough and activity are both done;
there is no "mark complete" button to press instead.

Which one-off rewards were given is saved with the learner's progress
(``xp_awarded``, ui/storage.py), so a reload doesn't make them available again.
Functions take the state mapping (``st.session_state`` in the app) so tests can
pass a plain dict.
"""

from __future__ import annotations

from collections.abc import Iterable, MutableMapping
from typing import Any

from ui.activity_content import ACTIVITIES
from ui.walkthrough_content import WALKTHROUGHS

AWARDED_KEY = "xp_awarded"
LESSON_XP = 40
ACTIVITY_XP = 20
QUIZ_XP = 10
LAB_XP = 25
COIN_XP = 10


def award_once(token: str, amount: int, state: MutableMapping[str, Any]) -> int:
    """Add ``amount`` XP the first time ``token`` is rewarded; returns the XP actually added (0 if already given)."""
    awarded = state.get(AWARDED_KEY)
    if not isinstance(awarded, list):
        awarded = state[AWARDED_KEY] = []
    if token in awarded:
        return 0
    awarded.append(token)
    state["xp"] = state.get("xp", 0) + amount
    return amount


def lesson_mastered(lesson_id: str, state: MutableMapping[str, Any]) -> bool:
    """Whether the lesson's walkthrough and hands-on activity are both finished."""
    walkthrough = lesson_id not in WALKTHROUGHS or bool(state.get(f"wt_{lesson_id}_done"))
    activity = lesson_id not in ACTIVITIES or bool(state.get(f"act_{lesson_id}_done"))
    return walkthrough and activity


def complete_if_mastered(lesson_id: str, state: MutableMapping[str, Any]) -> bool:
    """Complete the lesson (and give LESSON_XP) once it's mastered. True only on the call that completes it."""
    completed = state.setdefault("completed_lessons", [])
    if lesson_id in completed or not lesson_mastered(lesson_id, state):
        return False
    completed.append(lesson_id)
    state["xp"] = state.get("xp", 0) + LESSON_XP
    return True


def complete_mastered(lesson_ids: Iterable[str], state: MutableMapping[str, Any]) -> list[str]:
    """Complete every mastered lesson that isn't complete yet (e.g. after restoring saved progress)."""
    return [lesson_id for lesson_id in lesson_ids if complete_if_mastered(lesson_id, state)]
