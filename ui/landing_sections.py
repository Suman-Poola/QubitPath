"""Landing-page sections: the full-screen hero, intro + Bloch sphere, three steps, pathway overview, footer.

The page reads as a run of numbered chapters, each with an anchor that the dot
navigation on the right edge links to (``SECTIONS``). ui/theme.py scrolls to a
chapter when one of those links is clicked, and marks the dot of the chapter in view.

Everything shown to visitors is in the constants at the top of this file; edit
any line marked ``# EDIT ME``. Lesson counts, times and titles are read from
app.py's CURRICULUM, so they stay correct when lessons change.

Styling for these sections lives in ui/theme.py (look for "landing sections").
"""

from __future__ import annotations

import html
import math
import random
from collections.abc import Sequence
from typing import Any

import streamlit as st

from ui.navigation import start_pathway

# ---------------------------------------------------------------------------
# Copy shown on the landing page
# ---------------------------------------------------------------------------

PRODUCT_NAME = "Ancillia"  # EDIT ME (and the hero wordmark and APP_TITLE in app.py)
GITHUB_URL = "https://github.com/Suman-Poola/QubitPath"  # EDIT ME if the repo moves
AUTHOR_CREDIT = "Suman"  # EDIT ME (e.g. full name)
MENTOR_CREDIT = "Qingyang"  # EDIT ME (e.g. full name / title)

ABOUT_TEXT = (  # EDIT ME
    f"{PRODUCT_NAME} takes students from “what is a bit?” all the way to quantum error "
    "correction. Pick the pathway that fits your age and experience, work through short lessons "
    "with hands-on activities, run real circuits on a Qiskit simulator, and ask Professor Qubit, "
    "the built-in AI tutor, whenever something doesn’t click."
)

BLOCH_CAPTION = (  # EDIT ME
    "This is a Bloch sphere: how physicists picture one qubit. The top is |0⟩, the bottom "
    "is |1⟩, and anywhere in between is a superposition."
)

# (icon, title, text). "{levels}" is replaced with the level names, e.g. "Elementary, Proficient, or Erudite".
STEPS = [  # EDIT ME
    ("\U0001F9ED", "Choose your level", "Pick {levels}. You can switch pathways any time from the sidebar."),
    ("\U0001F3AC", "Learn", "Follow a lesson's step-by-step walkthrough and do its hands-on activity to complete it and earn XP."),
    ("\U0001F916", "Practice & ask the AI", "Run experiments in the lab, take quick quizzes, and ask Professor Qubit when you get stuck."),
]

# One or two sentences per level. A level missing here falls back to its LEVEL_META blurb.
PATHWAY_COVERS = {  # EDIT ME
    "Elementary": "Bits, magic spinning coins, flip-and-maybe switches, and partner coins: big quantum ideas told through stories and games, no math needed.",
    "Proficient": "Bits vs. qubits, superposition as percent chances, your first circuit diagram, and entanglement, with the real vocabulary.",
    "Erudite": "Three tracks, from your first Qiskit program through entanglement and algorithms to VQE, QAOA, and error correction.",
}

FOOTER_NOTE = "Alpha preview · An educational prototype. Feedback is very welcome!"  # EDIT ME

HERO_TITLE = "Quantum computing, explained at your speed."  # EDIT ME (shown in capitals)
HERO_TEXT = (  # EDIT ME
    "Lessons, a real Qiskit lab, quizzes, and an AI guide that adapts to how you learn, "
    "for explorers from third grade through senior year."
)
HERO_CTA = "Choose your path"  # EDIT ME: the ring button, which scrolls to the pathway cards

# The landing page's chapters, in order: (anchor, dot-navigation label). Anchors start with "qp-".
SECTIONS = [
    ("qp-top", "Welcome"),
    ("qp-paths", "Choose your path"),
    ("qp-about", f"What is {PRODUCT_NAME}?"),
    ("qp-how", f"How {PRODUCT_NAME} works"),
    ("qp-start", "Get started"),
]


# ---------------------------------------------------------------------------
# Sections
# ---------------------------------------------------------------------------

def _spacer(rem: float) -> None:
    st.markdown(f"<div style='height:{rem}rem'></div>", unsafe_allow_html=True)


def bloch_sphere() -> str:
    """A Bloch sphere drawn in SVG: shell, equator, |0>/|1> poles and one state vector."""
    return (
        f'<div class="qp-bloch"><svg viewBox="0 0 240 240" role="img" aria-label="{html.escape(BLOCH_CAPTION)}">'
        '<circle cx="120" cy="120" r="84" class="qp-bloch-shell"/>'
        '<path d="M36,120 A84,24 0 0,1 204,120" class="qp-bloch-back"/>'
        '<line x1="120" y1="36" x2="120" y2="204" class="qp-bloch-axis"/>'
        '<path d="M36,120 A84,24 0 0,0 204,120" class="qp-bloch-front"/>'
        '<line x1="120" y1="120" x2="168" y2="134" class="qp-bloch-drop"/>'
        '<line x1="168" y1="62" x2="168" y2="134" class="qp-bloch-drop"/>'
        '<circle cx="120" cy="36" r="3.5" class="qp-bloch-pole"/>'
        '<circle cx="120" cy="204" r="3.5" class="qp-bloch-pole"/>'
        '<line x1="120" y1="120" x2="168" y2="62" class="qp-bloch-state"/>'
        '<circle cx="168" cy="62" r="13" class="qp-bloch-halo"/>'
        '<circle cx="168" cy="62" r="7" class="qp-bloch-tip"/>'
        '<text x="120" y="24" class="qp-bloch-label">|0⟩</text>'
        '<text x="120" y="228" class="qp-bloch-label">|1⟩</text>'
        '<text x="192" y="56" class="qp-bloch-label">|ψ⟩</text>'
        f'</svg><p class="qp-bloch-caption">{BLOCH_CAPTION}</p></div>'
    )


# The cooling "chandelier" of a superconducting quantum computer, top to bottom: (y, width) of each stage's plate.
# Each stage is colder than the one above it; the qubit chip at the bottom runs near absolute zero.
FRIDGE_PLATES = [(70, 330), (160, 292), (245, 252), (325, 212), (400, 176), (470, 146)]
FRIDGE_CABLES = (-0.82, -0.62, -0.42, -0.24, 0.24, 0.42, 0.62, 0.82)  # across each plate, -1 left edge .. 1 right
FRIDGE_CHIP = (200, 560, 64)  # centre x, centre y, side


def fridge_svg(seed: int = 7) -> str:
    """The hero's artwork: a quantum computer's dilution refrigerator, the gold "chandelier" in lab photos.

    Plates narrow toward the bottom, joined by support rods and a central pipe with a heat-exchanger coil; signal
    cables bend down through every plate to the qubit chip. All solid palette colors. CSS sends pulses down the
    cables, blinks the qubits and lets the whole thing float (ui/theme.py).
    """
    width, height, cx = 400, 640, 200
    chip_x, chip_y, chip = FRIDGE_CHIP
    chip_top = chip_y - chip / 2

    def cable_path(u: float) -> str:
        points = [(cx + u * FRIDGE_PLATES[0][1] / 2, -20)]
        points += [(cx + u * w / 2, y) for y, w in FRIDGE_PLATES]
        points.append((chip_x + u * chip * 0.42, chip_top))
        d = f"M{points[0][0]:.1f} {points[0][1]:.1f}"
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            dy = (y1 - y0) / 2
            d += f" C{x0:.1f} {y0 + dy:.1f} {x1:.1f} {y1 - dy:.1f} {x1:.1f} {y1:.1f}"
        return d

    paths = [cable_path(u) for u in FRIDGE_CABLES]
    cables = "".join(f'<path class="qp-fridge-cable" d="{d}"/>' for d in paths)
    # Pulses on every other cable, staggered so they never all arrive together.
    pulses = "".join(
        f'<path class="qp-fridge-pulse" pathLength="100" d="{d}" style="animation-delay:{-0.8 * i:.1f}s"/>'
        for i, d in enumerate(paths[::2])
    )
    rods = "".join(
        f'<line class="qp-fridge-rod" x1="{cx + side * 0.95 * w0 / 2:.1f}" y1="{y0}" '
        f'x2="{cx + side * 0.95 * w1 / 2:.1f}" y2="{y1}"/>'
        for (y0, w0), (y1, w1) in zip(FRIDGE_PLATES, FRIDGE_PLATES[1:])
        for side in (-1, 1)
    )
    top = FRIDGE_PLATES[0][0]
    pipe = f'<rect class="qp-fridge-pipe" x="{cx - 7}" y="{top}" width="14" height="{chip_top - top}"/>'
    coil_top, coil_bottom = FRIDGE_PLATES[3][0] + 16, FRIDGE_PLATES[4][0] - 6
    coil = "".join(
        f'<ellipse class="qp-fridge-coil" cx="{cx}" cy="{y:.1f}" rx="20" ry="5"/>'
        for y in [coil_top + i * (coil_bottom - coil_top) / 6 for i in range(7)]
    )
    plates = "".join(
        f'<rect class="qp-fridge-rim" x="{cx - w / 2}" y="{y}" width="{w}" height="9"/>'
        f'<ellipse class="qp-fridge-rim" cx="{cx}" cy="{y + 9}" rx="{w / 2}" ry="{w * 0.07:.1f}"/>'
        f'<ellipse class="qp-fridge-plate" cx="{cx}" cy="{y}" rx="{w / 2}" ry="{w * 0.07:.1f}"/>'
        for y, w in FRIDGE_PLATES
    )
    # Attenuators: small blocks on each cable under the 4 K and mixing-chamber plates.
    parts = "".join(
        f'<rect class="qp-fridge-part" x="{cx + u * w / 2 - 3:.1f}" y="{y + 16}" width="6" height="11" rx="1.5"/>'
        for y, w in (FRIDGE_PLATES[2], FRIDGE_PLATES[5])
        for u in FRIDGE_CABLES
    )
    step = chip / 4
    grid = [(chip_x + (i - 1) * step, chip_y + (j - 1) * step) for j in range(3) for i in range(3)]
    couplers = "".join(
        f'<line class="qp-fridge-coupler" x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}"/>'
        for k, (x0, y0) in enumerate(grid)
        for x1, y1 in grid[k + 1:]
        if abs(x1 - x0) + abs(y1 - y0) == step
    )
    rng = random.Random(seed)  # the same blink pattern and frost on every run
    qubits = "".join(
        f'<circle class="qp-qubit" cx="{x:.1f}" cy="{y:.1f}" r="5" style="animation-delay:{-rng.uniform(0, 3):.2f}s"/>'
        for x, y in grid
    )
    chip_svg = (
        f'<rect class="qp-fridge-chip" x="{chip_x - chip / 2}" y="{chip_top}" width="{chip}" height="{chip}" rx="4"/>'
        f"{couplers}{qubits}"
    )
    dust = [
        f'<circle class="qp-dust" cx="{rng.uniform(0, width):.1f}" cy="{rng.uniform(0, height):.1f}" '
        f'r="{rng.uniform(1, 2.2):.2f}" style="animation-delay:{-rng.uniform(0, 6):.2f}s"/>'
        for _ in range(40)
    ]
    return (
        f'<svg class="qp-fridge" viewBox="0 0 {width} {height}" aria-hidden="true" focusable="false">'
        f'<g class="qp-dust-field">{"".join(dust)}</g>'
        f'<g class="qp-fridge-float">{pipe}{coil}{rods}{cables}{pulses}{plates}{parts}{chip_svg}</g></svg>'
    )


def render_hero() -> None:
    """The full-screen opening: wordmark, a big headline, the quantum computer, and a ring button to the pathways."""
    st.markdown(
        f'<section class="qp-cine" id="qp-top" data-qp-section="qp-top">'
        f'<p class="qp-wordmark">⚛ {PRODUCT_NAME}</p>'
        f'<div class="qp-cine-art">{fridge_svg()}</div>'
        f'<div class="qp-cine-copy"><h1>{html.escape(HERO_TITLE)}</h1>'
        f'<p class="qp-hero-sub">{html.escape(HERO_TEXT)}</p></div>'
        f'<a class="qp-ring-cta" href="#qp-paths"><span>{html.escape(HERO_CTA)}</span></a>'
        "</section>",
        unsafe_allow_html=True,
    )


def section_heading(anchor: str, title: str) -> None:
    """A chapter's numbered heading ("01", "02", ...), which the dot navigation links to."""
    number = [a for a, _ in SECTIONS].index(anchor)
    st.markdown(
        f'<div class="qp-chapter" id="{anchor}" data-qp-section="{anchor}">'
        f'<span class="qp-chapter-num" aria-hidden="true">{number:02d}</span><h2>{html.escape(title)}</h2></div>',
        unsafe_allow_html=True,
    )


def render_section_dots() -> None:
    """Dots fixed to the right edge, one per chapter; the chapter in view is marked (ui/theme.py)."""
    current = ' aria-current="true"'  # the first chapter, until the page scrolls
    links = "".join(
        f'<a href="#{anchor}" data-qp-dot="{anchor}"{current if i == 0 else ""}>'
        f'<span class="qp-sr-only">{html.escape(label)}</span></a>'
        for i, (anchor, label) in enumerate(SECTIONS)
    )
    st.markdown(f'<nav class="qp-dots" aria-label="Page sections">{links}</nav>', unsafe_allow_html=True)


def render_about_section(levels: Sequence[str], curriculum: dict[str, list[dict[str, Any]]]) -> None:
    """'What is Ancillia?' intro, a few stats, and the Bloch-sphere figure."""
    lesson_count = sum(len(curriculum[level]) for level in levels)
    stats = [(str(len(levels)), "learning pathways"), (str(lesson_count), "lessons"), ("1", "AI tutor")]

    _spacer(2.4)
    section_heading("qp-about", f"What is {PRODUCT_NAME}?")
    text_col, figure_col = st.columns([1.5, 1], gap="large", vertical_alignment="center")
    with text_col:
        st.markdown(f'<p class="qp-section-lead">{ABOUT_TEXT}</p>', unsafe_allow_html=True)
        st.markdown(
            '<div class="qp-stats">'
            + "".join(f'<div class="qp-stat"><b>{n}</b><span>{label}</span></div>' for n, label in stats)
            + "</div>",
            unsafe_allow_html=True,
        )
    with figure_col:
        st.markdown(bloch_sphere(), unsafe_allow_html=True)


def _duration(minutes: int) -> str:
    return f"{minutes} min" if minutes < 120 else f"about {round(minutes / 60)} hrs"


def render_get_started_section(
    levels: Sequence[str],
    level_meta: dict[str, dict[str, Any]],
    curriculum: dict[str, list[dict[str, Any]]],
) -> None:
    """Three-step 'how it works' row, then one card per pathway with a Begin button."""
    level_list = ", ".join(levels[:-1]) + f", or {levels[-1]}" if len(levels) > 1 else levels[0]

    _spacer(2.4)
    section_heading("qp-start", "Get started in three steps")
    for col, (number, (icon, title, text)) in zip(st.columns(len(STEPS)), enumerate(STEPS, start=1)):
        with col:
            st.markdown(
                f'<div class="qp-step"><span class="qp-step-num">{number}</span><span class="qp-step-icon">{icon}</span>'
                f"<h4>{title}</h4><p>{text.format(levels=level_list)}</p></div>",
                unsafe_allow_html=True,
            )

    _spacer(2.4)
    st.markdown("### Inside each pathway")
    for col, level in zip(st.columns(len(levels)), levels):
        meta, lessons = level_meta[level], curriculum[level]
        titles = "".join(f"<li>{html.escape(lesson['title'])}</li>" for lesson in lessons[:3])
        if len(lessons) > 3:
            titles += f'<li class="qp-inside-more">+ {len(lessons) - 3} more</li>'
        with col:
            st.markdown(
                f'<div class="qp-pathcard qp-inside qp-band-{level.lower()}"><span class="qp-path-icon">{meta["icon"]}</span>'
                f'<h3>{level}</h3><p class="qp-path-age">{meta["age_range"]}</p>'
                f'<p>{PATHWAY_COVERS.get(level, meta["blurb"])}</p>'
                f'<p class="qp-inside-meta">{len(lessons)} lessons · {_duration(sum(l["duration"] for l in lessons))}</p>'
                f"<ul>{titles}</ul></div>",
                unsafe_allow_html=True,
            )
            st.button(
                f"Begin {level}",
                key=f"landing_begin_{level.lower()}",
                on_click=start_pathway,
                args=(level,),
                type="primary",
                width="stretch",
            )


def render_footer() -> None:
    st.markdown(
        '<div class="qp-footer">'
        f'<p class="qp-footer-brand">⚛ {PRODUCT_NAME}</p>'
        f"<p>Created by <b>{AUTHOR_CREDIT}</b> (author) · Mentored by <b>{MENTOR_CREDIT}</b> (mentor)</p>"
        f'<p><a href="{GITHUB_URL}" target="_blank" rel="noopener noreferrer">View the project on GitHub</a></p>'
        f'<p class="qp-footer-note">{FOOTER_NOTE}</p>'
        "</div>",
        unsafe_allow_html=True,
    )
