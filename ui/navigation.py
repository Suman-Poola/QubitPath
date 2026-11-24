"""Routing helpers shared by the landing page and the course pages.

app.py routes with ``st.session_state["page"]`` (the sidebar radio's key) and
keeps the chosen level in ``st.session_state["learner_level_select"]`` (the
sidebar pathway selectbox's key). These helpers only write those two keys, so
they work alongside the existing sidebar navigation instead of replacing it.

Use ``start_pathway`` / ``back_to_landing`` as ``on_click`` callbacks. Streamlit
runs callbacks before the script reruns, which is the only point where a
widget's session-state value (like the sidebar radio's) may be changed.

The address bar mirrors the same state (``?page=lessons&level=erudite&lesson=HA3``):
``open_from_url`` reads it on a session's first run, so a refresh or a shared
link reopens the same place, and ``write_url`` keeps it current afterwards.

A lesson open in the focus-mode player (ui/lesson_player.py) is one more key,
``st.session_state[OPEN_KEY]``, and has its own URL: ``?page=lesson&level=elementary&lesson=EL2``.
The page underneath stays in ``PAGE_KEY``, so closing the lesson returns there.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any
from urllib.parse import parse_qsl

import streamlit as st

PAGE_KEY = "page"
LEVEL_KEY = "learner_level_select"
TRACK_KEY = "erudite_track_select"
LANDING_PAGE = "Welcome"
# Where "Start <Level>" / "Begin <Level>" lands: the lesson library, opened on that level's tab.
PATHWAY_PAGE = "Recorded Learning"

# URL names for the internal page keys. Keep them stable: links people saved depend on them.
PAGE_SLUGS = {
    "Home": "home",
    "Recorded Learning": "lessons",
    "Live Tutoring": "tutoring",
    "Quantum Lab": "lab",
    "Quiz & Games": "quiz",
    "AI Professor": "professor",
    "Analytics": "progress",
    "Responsible AI": "about",
}

# The lesson open in the focus-mode player (a lesson id), and the URL name for it.
OPEN_KEY = "lesson_open"
LESSON_SLUG = "lesson"

_NAV_PILLS_KEY = "course_nav_pills"
_URL_READ_KEY = "_url_read"
_URL_SHOWN_KEY = "_url_shown"


def lesson_label(lesson: dict[str, Any]) -> str:
    """The lesson picker's option text, e.g. "EL1 — What Makes a Computer Think?"."""
    return f"{lesson['id']} — {lesson['title']}"


def lesson_select_key(level: str) -> str:
    return f"lesson_select_{level}"


def select_lesson(level: str, lesson: dict[str, Any]) -> None:
    """Show ``lesson`` in the lessons page's picker for ``level`` (and its Erudite track)."""
    st.session_state[lesson_select_key(level)] = lesson_label(lesson)
    if "track" in lesson:
        st.session_state[TRACK_KEY] = lesson["track"]


def open_from_url(
    pages: Sequence[str],
    levels: Sequence[str],
    curriculum: dict[str, list[dict[str, Any]]],
    query: Mapping[str, str] | None = None,
) -> None:
    """Open the page, level and lesson a URL names. Call before any widget is created.

    With no ``query`` this reads the address bar once, on a session's first run.
    Pass ``query`` to follow a URL now: after Back/Forward, or to let the URL win
    over just-restored saved settings. Unknown or hidden values are ignored, so an
    old or mistyped link still lands somewhere sensible.
    """
    if query is None:
        if st.session_state.get(_URL_READ_KEY):
            return
        st.session_state[_URL_READ_KEY] = True
        params: Mapping[str, str] = st.query_params.to_dict()
    else:
        params = query
    # What the address bar shows now. After Back/Forward, Streamlit's st.query_params still holds the
    # pre-Back value, and writing it would push a duplicate history entry and wipe the Forward stack.
    st.session_state[_URL_SHOWN_KEY] = dict(params)
    if query is not None:
        st.session_state.pop(OPEN_KEY, None)  # Back/Forward out of a lesson closes it
    level = next((lvl for lvl in levels if lvl.lower() == params.get("level")), None)
    lesson = next((x for x in curriculum[level] if x["id"] == params.get("lesson")), None) if level else None
    if params.get("page") == LESSON_SLUG and lesson is not None:
        st.session_state[LEVEL_KEY] = level
        st.session_state[OPEN_KEY] = lesson["id"]
        if st.session_state.get(PAGE_KEY, LANDING_PAGE) not in pages:
            st.session_state[PAGE_KEY] = pages[0]  # closing a linked lesson lands on Home
        return
    page = next((p for p in pages if PAGE_SLUGS.get(p) == params.get("page")), None)
    if page is None:
        if query is not None:
            st.session_state[PAGE_KEY] = LANDING_PAGE
        return
    st.session_state[PAGE_KEY] = page
    if level is None:
        return
    st.session_state[LEVEL_KEY] = level
    if lesson is not None:
        select_lesson(level, lesson)


def parse_query(search: str) -> dict[str, str]:
    """``"?page=lab&level=erudite"`` → ``{"page": "lab", "level": "erudite"}`` (last value wins)."""
    return dict(parse_qsl(search.lstrip("?")))


def write_url(page: str, level: str) -> None:
    """Point the address bar at the current page (and lesson), without reloading.

    While a lesson is open in the player, pass the lesson's own level.
    """
    wanted: dict[str, str] = {}
    if st.session_state.get(OPEN_KEY):
        wanted = {"page": LESSON_SLUG, "level": level.lower(), "lesson": st.session_state[OPEN_KEY]}
    elif page != LANDING_PAGE:
        wanted = {"page": PAGE_SLUGS[page], "level": level.lower()}
        selected = st.session_state.get(lesson_select_key(level))
        if page == PATHWAY_PAGE and selected:
            wanted["lesson"] = selected.split(" — ", 1)[0]
    if st.session_state.get(_URL_SHOWN_KEY, st.query_params.to_dict()) != wanted:
        st.query_params.from_dict(wanted)  # adds a browser history entry
        st.session_state[_URL_SHOWN_KEY] = wanted


def start_pathway(level: str, page: str = PATHWAY_PAGE) -> None:
    """Select ``level`` and open its course pathway."""
    st.session_state[LEVEL_KEY] = level
    st.session_state[PAGE_KEY] = page


def back_to_landing() -> None:
    st.session_state[PAGE_KEY] = LANDING_PAGE


def _follow_nav_pills() -> None:
    choice = st.session_state.get(_NAV_PILLS_KEY)
    if choice:
        st.session_state[PAGE_KEY] = choice


def render_course_nav(
    pages: Sequence[str],
    current_page: str,
    format_page: Callable[[str], str],
    pathway_label: str,
) -> None:
    """Top bar for course pages: back to the landing page, current pathway, and page links.

    The page links mirror the sidebar radio so every page is reachable even
    while the sidebar is collapsed (the default on phones).
    """
    # Mirror the sidebar's choice; safe because the pills widget isn't created yet this run.
    st.session_state[_NAV_PILLS_KEY] = current_page

    back_col, label_col = st.columns([1, 3], vertical_alignment="center")
    with back_col:
        st.button("← Back to landing", key="nav_back_to_landing", on_click=back_to_landing, width="stretch")
    with label_col:
        st.markdown(f'<span class="qp-pill">{pathway_label}</span>', unsafe_allow_html=True)
    st.pills(
        "Go to page",
        pages,
        key=_NAV_PILLS_KEY,
        format_func=format_page,
        required=True,
        on_change=_follow_nav_pills,
        label_visibility="collapsed",
    )
