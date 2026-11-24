"""Ancillia's components: small helpers that render the design system's building blocks.

Styles live in ui/theme.py (the "components" section) and use only tokens. Text
arguments are plain text and are escaped here; nothing is treated as HTML unless
a parameter's name ends in ``_html``. See ``?dev=components`` (ui/showcase.py)
for every component in both themes, and docs/design-system.md for when to use
which.

Functions named ``*_html`` return markup to combine with other markup; the rest
render directly.
"""

from __future__ import annotations

from collections.abc import Sequence
from html import escape
from typing import Literal

import streamlit as st

FeedbackKind = Literal["success", "error", "warning", "info"]
AnswerState = Literal["correct", "incorrect", "missed", "neutral"]
NodeState = Literal["done", "current", "todo"]

# Every feedback state has an icon and a spoken label as well as a color, so none relies on color alone.
_FEEDBACK = {
    "success": ("✔", "Correct"),
    "error": ("↺", "Not quite"),  # an "again" arrow: a wrong answer is a retry, not an alarm
    "warning": ("!", "Heads up"),
    "info": ("i", "Note"),
}
_ANSWER = {
    "correct": ("✔", "Correct answer"),
    "incorrect": ("✖", "Your answer, incorrect"),
    "missed": ("✔", "Correct answer, not chosen"),
    "neutral": ("", ""),
}


def _md(html: str) -> None:
    st.markdown(html, unsafe_allow_html=True)


def page_header(title: str, subtitle: str = "") -> None:
    """The banner at the top of every course page, tinted with the pathway's accent."""
    sub = f"<p>{escape(subtitle)}</p>" if subtitle else ""
    _md(f'<div class="qp-pagehead"><h1>{escape(title)}</h1>{sub}</div>')


def pill_html(text: str) -> str:
    """A small rounded tag (lesson id, track, level) in the pathway's accent."""
    return f'<span class="qp-pill">{escape(text)}</span>'


def card(title: str, text: str = "", *, icon: str = "", tags: Sequence[str] = (), meta: str = "") -> None:
    """A content card with an accent top edge: optional tags, an icon, a title, body text and a muted meta line."""
    parts = []
    if tags:
        parts.append(f'<div class="qp-card-tags">{"".join(pill_html(t) for t in tags)}</div>')
    icon_html = f'<span class="qp-card-icon" aria-hidden="true">{escape(icon)}</span> ' if icon else ""
    parts.append(f"<h3>{icon_html}{escape(title)}</h3>")
    if text:
        parts.append(f"<p>{escape(text)}</p>")
    if meta:
        parts.append(f'<p class="qp-muted">{escape(meta)}</p>')
    _md(f'<div class="qp-card">{"".join(parts)}</div>')


def feedback_html(kind: FeedbackKind, message: str, title: str = "") -> str:
    icon, label = _FEEDBACK[kind]
    lead = f"<b>{escape(title)}</b> " if title else f'<span class="qp-sr-only">{label}: </span>'
    return (
        f'<div class="qp-feedback qp-feedback-{kind}" role="status">'
        f'<span class="qp-feedback-icon" aria-hidden="true">{icon}</span>'
        f"<div>{lead}{escape(message)}</div></div>"
    )


def feedback(kind: FeedbackKind, message: str, title: str = "") -> None:
    """A banner that answers something the learner just did. Screen readers announce it (``role=status``).

    ``error`` is a soft rose with a retry arrow: mistakes are part of learning, not alarms.
    """
    _md(feedback_html(kind, message, title))


def feedback_md(kind: FeedbackKind, message_md: str, *, key: str, title: str = "") -> None:
    """``feedback`` for lesson content: ``message_md`` is trusted Markdown, so math and code render.

    It's drawn in a keyed container (``key`` must be unique on the page), with the icon added by CSS. Unlike
    ``feedback`` it isn't a live region; the lesson player announces its outcome separately.
    """
    _, label = _FEEDBACK[kind]
    lead = f"**{escape(title)}** " if title else f'<span class="qp-sr-only">{label}: </span>'
    if not title and message_md.startswith(label):
        lead = ""  # "Not quite: Not quite. ..." would be said twice
    with st.container(key=f"qp_fb_{kind}_{key}"):
        _md(lead + message_md)


def progress_bar_html(fraction: float, label: str) -> str:
    """A thin bar in the pathway accent, for progress through a lesson."""
    pct = round(100 * min(max(fraction, 0.0), 1.0))
    return (
        f'<div class="qp-progress" role="progressbar" aria-label="{escape(label)}" aria-valuemin="0" '
        f'aria-valuemax="100" aria-valuenow="{pct}"><span style="width:{pct}%"></span></div>'
    )


def progress_ring_html(fraction: float, label: str, *, size: int = 72) -> str:
    """A ring that fills with the pathway accent; the percentage sits in the middle."""
    fraction = min(max(fraction, 0.0), 1.0)
    pct = round(100 * fraction)
    radius, stroke = 15.5, 3.5
    circumference = 2 * 3.14159265 * radius
    return (
        f'<div class="qp-ring" role="img" aria-label="{escape(label)}: {pct}%">'
        f'<svg viewBox="0 0 40 40" width="{size}" height="{size}" aria-hidden="true">'
        f'<circle class="qp-ring-track" cx="20" cy="20" r="{radius}" stroke-width="{stroke}"/>'
        + (  # at 0% a round line cap would still draw a dot
            f'<circle class="qp-ring-fill" cx="20" cy="20" r="{radius}" stroke-width="{stroke}" '
            f'stroke-dasharray="{circumference * fraction:.2f} {circumference:.2f}" transform="rotate(-90 20 20)"/>'
            if pct else ""
        )
        + f'<text x="20" y="20" class="qp-ring-text">{pct}%</text></svg>'
        f'<span class="qp-ring-label">{escape(label)}</span></div>'
    )


def progress_ring(fraction: float, label: str, *, size: int = 72) -> None:
    _md(progress_ring_html(fraction, label, size=size))


def answer_option_html(text: str, state: AnswerState = "neutral") -> str:
    """One answer choice after checking: correct, the learner's wrong pick, a correct one they missed, or neither."""
    icon, label = _ANSWER[state]
    icon_html = f'<span class="qp-answer-icon" aria-hidden="true">{icon}</span>' if icon else '<span class="qp-answer-icon"></span>'
    spoken = f'<span class="qp-sr-only">{label}: </span>' if label else ""
    return f'<div class="qp-answer qp-answer-{state}">{icon_html}<span>{spoken}{escape(text)}</span></div>'


def answer_option(text: str, state: AnswerState = "neutral") -> None:
    _md(answer_option_html(text, state))


def answer_option_md(text_md: str, state: AnswerState, *, key: str) -> None:
    """``answer_option`` for lesson content: ``text_md`` is trusted Markdown (math, code). ``key`` must be unique."""
    _, label = _ANSWER[state]
    spoken = f'<span class="qp-sr-only">{label}: </span>' if label else ""
    with st.container(key=f"qp_ans_{state}_{key}"):
        _md(spoken + text_md)


def path_html(nodes: Sequence[tuple[str, str, NodeState]]) -> str:
    """A pathway map: ``(label, detail, state)`` per lesson, top to bottom. The current one is ``aria-current``."""
    items = []
    for n, (label, detail, state) in enumerate(nodes, start=1):
        marker = "✔" if state == "done" else str(n)
        spoken = {"done": "Finished", "current": "You are here", "todo": "Not started"}[state]
        current = ' aria-current="step"' if state == "current" else ""
        items.append(
            f'<li class="qp-node qp-node-{state}"{current}><span class="qp-node-mark" aria-hidden="true">{marker}</span>'
            f'<span class="qp-node-body"><span class="qp-sr-only">{spoken}: </span><b>{escape(label)}</b>'
            f'<span class="qp-muted">{escape(detail)}</span></span></li>'
        )
    return f'<ol class="qp-path">{"".join(items)}</ol>'


def path_map(nodes: Sequence[tuple[str, str, NodeState]]) -> None:
    _md(path_html(nodes))


def action_bar(name: str):
    """A container that sticks to the bottom of the screen while its section scrolls (primary actions on phones).

    Use as ``with action_bar("lesson"): st.button(...)``. ``name`` must be unique on the page.
    """
    return st.container(key=f"qp_action_bar_{name}")
