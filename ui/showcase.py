"""The design-system showcase: every token and component on one page, in the current theme.

Open the app with ``?dev=components``. It stores nothing and isn't linked from the
app. Switch light/dark in the ⋮ menu → Settings, and the pathway accent below.
"""

from __future__ import annotations

from collections.abc import Sequence
from html import escape

import streamlit as st

from ui.components import (
    action_bar,
    answer_option,
    answer_option_md,
    card,
    feedback,
    feedback_md,
    page_header,
    path_map,
    pill_html,
    progress_bar_html,
    progress_ring_html,
)
from ui.theme import apply_theme
from ui.tokens import BRAND, DARK, LIGHT, SCALE


def _swatches(tokens: dict[str, str]) -> str:
    cells = "".join(
        f'<div style="display:flex;align-items:center;gap:8px;margin:4px 0">'
        f'<span style="width:28px;height:28px;border-radius:6px;background:{value};border:1px solid #8885;flex:none"></span>'
        f'<code>{escape(name)}</code><span class="qp-muted">{escape(value)}</span></div>'
        for name, value in tokens.items()
        if value.startswith("#")
    )
    return f'<div style="columns:2 220px">{cells}</div>'


def render_showcase(levels: Sequence[str]) -> None:
    choice = st.segmented_control("Pathway accent", ["Brand", *levels], default="Brand", key="showcase_accent")
    apply_theme(None if choice in (None, "Brand") else choice)
    st.caption("Design-system showcase. Switch light/dark in the ⋮ menu → Settings. Nothing here is saved.")

    page_header("Page header", "The banner at the top of every course page, tinted with the pathway's accent.")

    st.markdown("## Color tokens")
    light, dark = st.columns(2)
    light.markdown("**Light**")
    light.markdown(_swatches(LIGHT), unsafe_allow_html=True)
    dark.markdown("**Dark**")
    dark.markdown(_swatches(DARK), unsafe_allow_html=True)
    st.markdown("**Brand hues** (decoration only)")
    st.markdown(_swatches(BRAND), unsafe_allow_html=True)

    st.markdown("## Type scale")
    for size in ("text-3xl", "text-2xl", "text-xl", "text-lg", "text-md", "text-base", "text-sm", "text-xs"):
        family = "var(--qp-font-display)" if size in ("text-3xl", "text-2xl", "text-xl") else "var(--qp-font-body)"
        st.markdown(
            f'<p style="font-size:var(--qp-{size});font-family:{family};margin:0 0 6px">'
            f'{size} · {SCALE[size]} · A qubit is like a spinning coin</p>',
            unsafe_allow_html=True,
        )
    st.markdown('<p class="qp-mono">IBM Plex Mono · |0⟩ + |1⟩ · qc.h(0)</p>', unsafe_allow_html=True)

    st.markdown("## Cards and pills")
    c1, c2 = st.columns(2)
    with c1:
        card("Bits, Qubits, and the Quantum Mindset", "A bit is either 0 or 1. A qubit is described by a state vector.",
             tags=("HF1", "Foundations"), meta="9 minutes · Difficulty 1/3")
    with c2:
        card("Visual analogy", "The teaching style that has helped most so far.", icon="\U0001F9E0")
    st.markdown(pill_html("EL2") + pill_html("Ages 7–10") + pill_html("Erudite"), unsafe_allow_html=True)

    st.markdown("## Feedback")
    feedback("success", "Both qubits always agree: that's entanglement at work.")
    feedback("error", "Look at which qubit the H gate touches, then try again.")
    feedback("warning", "This browser is blocking site storage, so progress lasts until the page is closed.")
    feedback("info", "Qiskit puts qubit 0 on the right of every result string.", title="Tip:")
    st.markdown("Lesson content uses the Markdown versions, so math and code render:")
    feedback_md("success", "$|4i/5|^2 = 16/25$. Probabilities are never negative.", key="showcase")
    feedback_md("info", "`measure_all()` measures every qubit.", key="showcase", title="Here's the right answer.")
    st.markdown("Streamlit's own alerts take the same colors:")
    st.success("st.success")
    st.error("st.error")
    st.warning("st.warning")
    st.info("st.info")

    st.markdown("## Progress")
    rings = "".join(progress_ring_html(f, label) for f, label in ((0, "Not started"), (0.25, "Elementary"), (0.6, "Proficient"), (1, "Erudite")))
    st.markdown(f'<div style="display:flex;gap:32px;flex-wrap:wrap">{rings}</div>', unsafe_allow_html=True)
    st.markdown(progress_bar_html(0.4, "Lesson progress"), unsafe_allow_html=True)
    st.caption("The lesson player's bar (40%)")
    st.progress(0.4, text="Streamlit progress bar: 40%")

    st.markdown("## Answer options (after checking)")
    answer_option("Only ON or only OFF", "correct")
    answer_option("ON, OFF, or both at once", "incorrect")
    answer_option("A correct choice the learner didn't pick", "missed")
    answer_option("Always purple")
    answer_option_md("$16/25$", "correct", key="showcase")

    st.markdown("## Pathway map")
    path_map([
        ("EL1 · What Makes a Computer Think?", "5 min", "done"),
        ("EL2 · The Magic Spinning Coin", "5 min", "current"),
        ("EL3 · Flip It! Quantum Switches", "5 min", "todo"),
        ("EL4 · Quantum Friends", "5 min", "todo"),
    ])

    st.markdown("## Streamlit widgets in this theme")
    w1, w2 = st.columns(2)
    w1.text_input("Text input", "Quantum Explorer")
    w1.selectbox("Select", ["Elementary", "Proficient", "Erudite"])
    w2.slider("Slider", 1, 5, 3)
    w2.radio("Radio", ["Always 0", "Always 1", "About half"], horizontal=True)
    t1, t2 = st.tabs(["Tab one", "Tab two"])
    t1.metric("Experience points", 140, "+40")
    t2.write("Second tab")
    st.code("from qiskit import QuantumCircuit\nqc = QuantumCircuit(1)\nqc.h(0)", language="python")

    st.markdown("## Sticky action bar")
    st.caption("Sticks to the bottom of the screen until its place in the page scrolls into view.")
    with action_bar("showcase"):
        b1, b2 = st.columns(2)
        b1.button("Back", width="stretch")
        b2.button("Check my answer", type="primary", width="stretch")
