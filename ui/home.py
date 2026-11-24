"""Home's learning part: one "Continue" for the lesson to do next, and the pathway as a path of lessons.

Every lesson on the path opens in the lesson player (ui/lesson_player.py). Each
one shows its state in words and an icon as well as color: done, in progress,
up next, or not started.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from html import escape
from typing import Any, Literal

import streamlit as st

from ui.components import pill_html, progress_bar_html
from ui.lesson_player import lesson_progress, open_lesson

LessonState = Literal["done", "started", "next", "todo"]

_STATE = {
    "done": (":material/check_circle:", "Done"),
    "started": (":material/timelapse:", "In progress"),
    "next": (":material/play_circle:", "Up next"),
    "todo": (":material/radio_button_unchecked:", "Not started"),
}


def continue_target(lessons: Sequence[dict[str, Any]], state: Mapping[str, Any]) -> dict[str, Any] | None:
    """The lesson "Continue" opens: the first one in progress, else the first not done; None when all are done."""
    completed = set(state.get("completed_lessons", []))
    open_lessons = [x for x in lessons if x["id"] not in completed]
    started = [x for x in open_lessons if lesson_progress(x["id"], state)[0] > 0]
    return (started or open_lessons or [None])[0]


def lesson_state(lesson_id: str, target_id: str | None, state: Mapping[str, Any]) -> LessonState:
    if lesson_id in state.get("completed_lessons", []):
        return "done"
    if lesson_progress(lesson_id, state)[0] > 0:
        return "started"
    return "next" if lesson_id == target_id else "todo"


def minutes_left(lesson: dict[str, Any], state: Mapping[str, Any]) -> int:
    done, total = lesson_progress(lesson["id"], state)
    return max(1, math.ceil(lesson["duration"] * (1 - done / total))) if total else lesson["duration"]


def render_continue(lesson: dict[str, Any] | None, level: str, goal: str) -> None:
    """The hero: the lesson to do next and one button that opens it where the learner left off."""
    state = st.session_state
    with st.container(key="home_continue"):
        if lesson is None:
            st.markdown(f'<p class="qp-lp-eyebrow">{escape(level)} pathway</p>', unsafe_allow_html=True)
            st.subheader(f"You've finished every {level} lesson! \U0001F389", anchor=False)
            st.markdown("Pick any lesson below to review it, or try the quiz to check what you remember.")
            return
        done, total = lesson_progress(lesson["id"], state)
        eyebrow = "Continue where you left off" if done else "Up next"
        st.markdown(f'<p class="qp-lp-eyebrow">{eyebrow}</p>', unsafe_allow_html=True)
        st.markdown(f'<h2 class="qp-home-title">{pill_html(lesson["id"])} {escape(lesson["title"])}</h2>',
                    unsafe_allow_html=True)
        st.markdown(lesson["summary"])
        if done:
            st.markdown(progress_bar_html(done / total, f"{lesson['title']} progress"), unsafe_allow_html=True)
            meta = f"{done} of {total} steps done · about {minutes_left(lesson, state)} min left"
        else:
            meta = f"About {lesson['duration']} minutes"
        st.caption(f"{meta} · Goal: {goal}")
        st.button("Continue lesson" if done else "Start lesson", key="home_continue_btn", type="primary",
                  icon=":material/play_arrow:", on_click=open_lesson, args=(lesson["id"],), width="stretch")


def render_path(lessons: Sequence[dict[str, Any]], level: str, target_id: str | None) -> None:
    """Every lesson of the pathway in order, each a button that opens it. Erudite lessons are grouped by track."""
    state = st.session_state
    track = None
    with st.container(key="home_path"):
        for n, lesson in enumerate(lessons, start=1):
            if lesson.get("track") and lesson["track"] != track:
                track = lesson["track"]
                st.markdown(f'<p class="qp-path-track">{escape(track)}</p>', unsafe_allow_html=True)
            shown = lesson_state(lesson["id"], target_id, state)
            icon, word = _STATE[shown]
            detail = word
            if shown == "started":
                done, total = lesson_progress(lesson["id"], state)
                detail = f"{word}: {done} of {total} steps"
            st.button(
                f"{lesson['id']} · {lesson['title']}  \n{detail} · {lesson['duration']} min",
                key=f"path_{shown}_{lesson['id']}",
                icon=icon,
                on_click=open_lesson,
                args=(lesson["id"],),
                width="stretch",
                help=f"Lesson {n} of {len(lessons)} in the {level} pathway",
            )
