"""Ancillia's look: one stylesheet, built from ui/tokens.py.

There is one light look on every device (docs/decisions.md D26), in flat, solid colors from the five-blue palette.
Streamlit themes its own widgets from ``.streamlit/config.toml``; the custom HTML (cards, page headers, the landing
page) is styled here with ``--qp-*`` CSS variables. Graphics drawn in Python (Graphviz diagrams, Plotly marker
colors) can't use CSS variables, so they call ``token()``.
"""

from __future__ import annotations

import streamlit as st

from ui.tokens import BRAND, COLORS, DEFAULT_ACCENT, LEVEL_ACCENTS, SCALE

_DARK_TEXT = "#161C3D"
_LIGHT_TEXT = "#FFFFFF"


def _relative_luminance(hex_color: str) -> float:
    channels = []
    for i in (1, 3, 5):
        c = int(hex_color[i:i + 2], 16) / 255
        channels.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    r, g, b = channels
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(color_a: str, color_b: str) -> float:
    """WCAG contrast ratio between two ``#RRGGBB`` colors (1.0 to 21.0)."""
    hi, lo = sorted((_relative_luminance(color_a), _relative_luminance(color_b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def readable_text_on(background: str) -> str:
    """Dark ink or white, whichever reads better on ``background``."""
    if contrast_ratio(_DARK_TEXT, background) >= contrast_ratio(_LIGHT_TEXT, background):
        return _DARK_TEXT
    return _LIGHT_TEXT


def token(name: str) -> str:
    """A color token, for graphics drawn in Python."""
    return COLORS[name]


def _declarations(tokens: dict[str, str]) -> str:
    return " ".join(f"--qp-{name}: {value};" for name, value in tokens.items())


def _accent(level: str | None) -> dict[str, str]:
    accent = LEVEL_ACCENTS.get(level or "", DEFAULT_ACCENT)
    return {"accent": accent["fill"], "on-accent": accent["on-fill"], "radius": accent["radius"],
            "accent-text": accent["text"], "accent-soft": accent["soft"]}


def _variables(level: str | None) -> str:
    return f":root {{ {_declarations(SCALE | BRAND | COLORS | _accent(level))} }}"


# Runs on every page; registered once per session.
_PAGE_JS = """
export default function () {
  // Landing-page chapter links (the dots and the hero's ring button). Scroll without touching the URL: a new
  // #hash would fire popstate, which ui/storage.py treats as Back/Forward.
  if (!window.__qpChapters) {
    window.__qpChapters = true;
    const reduced = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    document.addEventListener("click", (e) => {
      const link = e.target.closest && e.target.closest('a[href^="#qp-"]');
      const target = link && document.querySelector(`[data-qp-section="${link.getAttribute("href").slice(1)}"]`);
      if (!target) return;
      e.preventDefault();
      target.scrollIntoView({ behavior: reduced() ? "auto" : "smooth", block: "start" });
      target.tabIndex = -1;
      target.focus({ preventScroll: true });
    });
    let queued = false;
    const markDot = () => {
      queued = false;
      const sections = [...document.querySelectorAll("[data-qp-section]")];
      if (!sections.length) return;
      const line = window.innerHeight * 0.4;
      const current = sections.filter((s) => s.getBoundingClientRect().top <= line).pop() || sections[0];
      document.querySelectorAll("[data-qp-dot]").forEach((dot) => {
        if (dot.dataset.qpDot === current.dataset.qpSection) dot.setAttribute("aria-current", "true");
        else dot.removeAttribute("aria-current");
      });
    };
    // The page scrolls inside Streamlit's main area, not the window; capture catches scrolls from any element.
    document.addEventListener("scroll", () => {
      if (!queued) { queued = true; requestAnimationFrame(markDot); }
    }, { capture: true, passive: true });
  }
}
"""

# Keep HTML out of this CSS, comments included: st.html's sanitizer drops the whole style block if it
# sees "<" followed by a letter or "/".
_CSS = """
/* ---- page ---- */
.stApp { background: var(--qp-bg); }
/* Start below Streamlit's header (60px), and let its empty area pass clicks through: it's transparent, and
   content scrolling under it would otherwise be unclickable. */
.block-container { padding-top: 4rem; padding-bottom: 2rem; max-width: 100%; }
[data-testid="stHeader"] { background: transparent; pointer-events: none; }
[data-testid="stHeader"] :is(button, a, [role="button"]) { pointer-events: auto; }
h1, h2, h3, h4, .qp-display { font-family: var(--qp-font-display); letter-spacing: -0.01em; }
.qp-mono, .qp-ket { font-family: var(--qp-font-mono); }
.qp-muted, [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] :is(p, span, li) {
  color: var(--qp-text-muted);
}
/* Streamlit also fades captions to 60% opacity, which would drop muted text below 4.5:1. */
[data-testid="stCaptionContainer"] { opacity: 1; }
.qp-muted { font-size: var(--qp-text-sm); }

/* ---- sidebar ---- */
section[data-testid="stSidebar"] { border-right: 1px solid var(--qp-border); }
section[data-testid="stSidebar"] .qp-sidebar-title {
  font-family: var(--qp-font-display); font-size: 1.3rem; font-weight: 700; margin-bottom: 0;
}

/* ---- cards and surfaces ---- */
.qp-card {
  background: var(--qp-surface); border: 1px solid var(--qp-border); border-top: 3px solid var(--qp-accent);
  padding: 1.05rem 1.2rem; border-radius: var(--qp-radius); box-shadow: var(--qp-shadow-2); min-height: 130px;
}
div[data-testid="stMetric"] {
  background: var(--qp-surface); border: 1px solid var(--qp-border); padding: .7rem; border-radius: var(--qp-radius);
}
.qp-pill {
  display: inline-block; padding: .22rem .68rem; border-radius: var(--qp-radius-pill);
  background: var(--qp-accent-soft); border: 1px solid var(--qp-accent);
  color: var(--qp-accent-text); font-weight: 600; font-size: var(--qp-text-xs); margin-right: .3rem;
}
.qp-card h3 { margin-top: 0; }
/* Streamlit adds a link icon to every Markdown heading; card titles aren't sections anyone links to. */
:is(.qp-card, .qp-pagehead) [data-testid="stHeaderActionElements"] { display: none; }
.qp-card p { color: var(--qp-text-soft); }
.qp-card-tags { margin-bottom: var(--qp-space-2); }
.qp-sr-only {
  position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden;
  clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0;
}

/* ---- components (ui/components.py) ---- */
.qp-feedback {
  display: flex; gap: var(--qp-space-3); align-items: flex-start; margin: var(--qp-space-2) 0;
  padding: var(--qp-space-3) var(--qp-space-4); border-radius: var(--qp-radius-md); border: 1px solid; color: var(--qp-text);
}
.qp-feedback-icon {
  flex: 0 0 auto; width: 1.5rem; height: 1.5rem; border-radius: 50%; display: inline-flex; align-items: center;
  justify-content: center; font-weight: 700; font-size: var(--qp-text-sm); color: var(--qp-surface);
}
.qp-feedback-success { background: var(--qp-success-bg); border-color: var(--qp-success); }
.qp-feedback-error { background: var(--qp-error-bg); border-color: var(--qp-error); }
.qp-feedback-warning { background: var(--qp-warning-bg); border-color: var(--qp-warning); }
.qp-feedback-info { background: var(--qp-info-bg); border-color: var(--qp-info); }
.qp-feedback-success .qp-feedback-icon { background: var(--qp-success); }
.qp-feedback-error .qp-feedback-icon { background: var(--qp-error); }
.qp-feedback-warning .qp-feedback-icon { background: var(--qp-warning); }
.qp-feedback-info .qp-feedback-icon { background: var(--qp-info); font-family: var(--qp-font-display); }

.qp-ring { display: inline-flex; flex-direction: column; align-items: center; gap: var(--qp-space-1); }
.qp-ring-track { fill: none; stroke: var(--qp-border); }
.qp-ring-fill {
  fill: none; stroke: var(--qp-accent); stroke-linecap: round;
  transition: stroke-dasharray var(--qp-duration-slow) var(--qp-ease-out);
}
.qp-ring-text {
  fill: var(--qp-text); font-family: var(--qp-font-display); font-size: 9px; font-weight: 700;
  text-anchor: middle; dominant-baseline: central;
}
.qp-ring-label { color: var(--qp-text-muted); font-size: var(--qp-text-sm); }

.qp-answer {
  display: flex; gap: var(--qp-space-3); align-items: center; margin: var(--qp-space-2) 0;
  padding: var(--qp-space-3) var(--qp-space-4); border: 1px solid var(--qp-border); border-radius: var(--qp-radius-md);
  background: var(--qp-surface); color: var(--qp-text);
}
.qp-answer-icon { flex: 0 0 1.25rem; text-align: center; font-weight: 700; }
.qp-answer-correct { border-color: var(--qp-success); background: var(--qp-success-bg); }
.qp-answer-incorrect { border-color: var(--qp-error); background: var(--qp-error-bg); }
.qp-answer-missed { border: 1px dashed var(--qp-success); }
.qp-answer-correct .qp-answer-icon, .qp-answer-missed .qp-answer-icon { color: var(--qp-success); }
.qp-answer-incorrect .qp-answer-icon { color: var(--qp-error); }

.qp-path { list-style: none; margin: 0; padding: 0; }
.qp-path .qp-node { display: flex; gap: var(--qp-space-3); position: relative; margin: 0; padding: 0 0 var(--qp-space-4); }
.qp-node:not(:last-child)::before {
  content: ""; position: absolute; left: 15px; top: 34px; bottom: 2px; width: 2px; background: var(--qp-border-strong);
}
.qp-node-done:not(:last-child)::before { background: var(--qp-accent); }
.qp-node-mark {
  flex: 0 0 32px; height: 32px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center;
  border: 2px solid var(--qp-border-strong); background: var(--qp-surface); color: var(--qp-text-muted);
  font-family: var(--qp-font-display); font-weight: 700;
}
.qp-node-done .qp-node-mark { background: var(--qp-accent); border-color: var(--qp-accent); color: var(--qp-on-accent); }
.qp-node-current .qp-node-mark {
  border-color: var(--qp-accent); color: var(--qp-accent-text); box-shadow: 0 0 0 4px var(--qp-accent-soft);
}
.qp-node-body { display: flex; flex-direction: column; padding-top: var(--qp-space-1); }
.qp-node-current b { color: var(--qp-accent-text); }

[class*="st-key-qp_action_bar_"] {
  position: sticky; bottom: 0; z-index: 10; background: var(--qp-surface); border: 1px solid var(--qp-border);
  border-radius: var(--qp-radius) var(--qp-radius) 0 0; box-shadow: var(--qp-shadow-3);
  padding: var(--qp-space-3) var(--qp-space-4);
}
@media (prefers-reduced-motion: reduce) { .qp-ring-fill { transition: none; } }

/* A small version of the landing hero: a solid indigo band over a cornflower stripe. */
.qp-pagehead {
  padding: 1.6rem 1.75rem; border-radius: var(--qp-radius); margin-bottom: 1rem;
  background: var(--qp-ink); border-bottom: 6px solid var(--qp-brand-bright);
}
.qp-pagehead h1 {
  color: var(--qp-on-ink); margin: 0; padding: 0; font-size: 2.4rem; line-height: 1; font-weight: 700;
  text-transform: uppercase; letter-spacing: .02em;
}
.qp-pagehead p { color: var(--qp-on-ink-soft); margin: .6rem 0 0; font-size: 1.02rem; max-width: 46rem; }
@media (max-width: 640px) {
  .qp-pagehead { padding: var(--qp-space-4); }
  .qp-pagehead h1 { font-size: var(--qp-text-xl); }
}

.qp-professor {
  display: flex; gap: 1rem; align-items: center; background: var(--qp-surface); padding: 1rem;
  border-radius: var(--qp-radius); border: 1px solid var(--qp-border);
}
.qp-avatar {
  width: 64px; height: 64px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
  font-size: 1.9rem; background: var(--qp-accent); flex-shrink: 0;
}

/* ---- buttons: the pathway accent, with a label color that reads on it ---- */
.stButton > button { border-radius: var(--qp-radius-pill); font-weight: 600; }
button[kind="primary"] { background: var(--qp-accent); border-color: var(--qp-accent); }
button[kind="primary"], button[kind="primary"] :is(p, span) { color: var(--qp-on-accent); }
/* Streamlit's own hover color (the primary violet) would otherwise replace the accent under the cursor. */
button[kind="primary"]:is(:hover, :focus-visible, :active) {
  background: color-mix(in srgb, var(--qp-accent) 85%, #000000);
  border-color: color-mix(in srgb, var(--qp-accent) 85%, #000000);
  color: var(--qp-on-accent);
}
/* A main action that can't be pressed yet stays visible as a button, without the accent. */
button[kind="primary"]:disabled { background: var(--qp-surface-2); border-color: var(--qp-border-strong); }
button[kind="primary"]:disabled :is(p, span, kbd) { color: var(--qp-text-muted); }
/* Keyboard-shortcut hints mean nothing on touch screens. Streamlit dims them to 60%, which fails 4.5:1 on accent buttons. */
[data-testid^="stBaseButton"] kbd { opacity: 1; }
@media (hover: none), (max-width: 640px) { [data-testid^="stBaseButton"] kbd { display: none; } }

/* components with nothing to show (ui/storage.py, ui/theme.py, ui/lesson_player.py) */
.st-key-browser_load, .st-key-browser_save, .st-key-theme_sync, .st-key-lesson_keys { display: none; }

/* ---- Markdown feedback and answers (components.feedback_md / answer_option_md) ---- */
[class*="st-key-qp_fb_"], [class*="st-key-qp_ans_"] {
  position: relative; gap: 0; margin: var(--qp-space-2) 0; color: var(--qp-text);
  padding: var(--qp-space-3) var(--qp-space-4) var(--qp-space-3) 3rem; border-radius: var(--qp-radius-md); border: 1px solid;
}
:is([class*="st-key-qp_fb_"], [class*="st-key-qp_ans_"]) :is([data-testid="stMarkdownContainer"], p) { margin: 0; }
:is([class*="st-key-qp_fb_"], [class*="st-key-qp_ans_"])::before {
  position: absolute; left: var(--qp-space-4); top: var(--qp-space-3); width: 1.5rem; height: 1.5rem; border-radius: 50%;
  display: inline-flex; align-items: center; justify-content: center; font-weight: 700; font-size: var(--qp-text-sm);
  color: var(--qp-surface);
}
[class*="st-key-qp_fb_success_"] { background: var(--qp-success-bg); border-color: var(--qp-success); }
[class*="st-key-qp_fb_error_"] { background: var(--qp-error-bg); border-color: var(--qp-error); }
[class*="st-key-qp_fb_warning_"] { background: var(--qp-warning-bg); border-color: var(--qp-warning); }
[class*="st-key-qp_fb_info_"] { background: var(--qp-info-bg); border-color: var(--qp-info); }
[class*="st-key-qp_fb_success_"]::before { content: "\\2714" / ""; background: var(--qp-success); }
[class*="st-key-qp_fb_error_"]::before { content: "\\21BA" / ""; background: var(--qp-error); }
[class*="st-key-qp_fb_warning_"]::before { content: "!" / ""; background: var(--qp-warning); }
[class*="st-key-qp_fb_info_"]::before { content: "i" / ""; background: var(--qp-info); font-family: var(--qp-font-display); }
[class*="st-key-qp_ans_"] { background: var(--qp-surface); border-color: var(--qp-border); }
[class*="st-key-qp_ans_correct_"] { border-color: var(--qp-success); background: var(--qp-success-bg); }
[class*="st-key-qp_ans_incorrect_"] { border-color: var(--qp-error); background: var(--qp-error-bg); }
[class*="st-key-qp_ans_missed_"] { border: 1px dashed var(--qp-success); }
:is([class*="st-key-qp_ans_correct_"], [class*="st-key-qp_ans_missed_"])::before { content: "\\2714" / ""; color: var(--qp-success); }
[class*="st-key-qp_ans_incorrect_"]::before { content: "\\2716" / ""; color: var(--qp-error); }

/* ---- Home (ui/home.py): the Continue hero and the path of lessons ---- */
.st-key-home_continue {
  background: var(--qp-surface);
  border: 1px solid var(--qp-border); border-left: 6px solid var(--qp-accent); border-radius: var(--qp-radius);
  padding: var(--qp-space-5) var(--qp-space-6); box-shadow: var(--qp-shadow-2); gap: var(--qp-space-3);
}
@media (max-width: 640px) { .st-key-home_continue { padding: var(--qp-space-4); } }
.st-key-home_continue h2.qp-home-title { font-size: var(--qp-text-xl); line-height: 1.25; margin: 0; padding: 0; }
.st-key-home_continue [data-testid="stMarkdownContainer"] { max-width: 70ch; }
@media (min-width: 641px) { .st-key-home_continue_btn { max-width: 20rem; } }
.qp-path-track {
  color: var(--qp-text-muted); font-size: var(--qp-text-xs); font-weight: 700; letter-spacing: .06em;
  text-transform: uppercase; margin: var(--qp-space-3) 0 0;
}
.st-key-home_path { gap: var(--qp-space-2); }
.st-key-home_path [class*="st-key-path_"] button {
  justify-content: flex-start; text-align: left; min-height: 3.6rem; padding: var(--qp-space-2) var(--qp-space-4);
  border-radius: var(--qp-radius-md); border: 1px solid var(--qp-border-strong); background: var(--qp-surface);
}
.st-key-home_path [class*="st-key-path_"] button > div { justify-content: flex-start; }
.st-key-home_path [class*="st-key-path_"] button p { text-align: left; margin: 0; line-height: 1.35; }
[class*="st-key-path_done_"] button [data-testid="stIconMaterial"] { color: var(--qp-success); }
:is([class*="st-key-path_started_"], [class*="st-key-path_next_"]) button [data-testid="stIconMaterial"] { color: var(--qp-accent-text); }
.st-key-home_path [class*="st-key-path_next_"] button,
.st-key-home_path [class*="st-key-path_started_"] button {
  border: 2px solid var(--qp-accent); box-shadow: 0 0 0 3px var(--qp-accent-soft);
}

/* ---- lesson player (ui/lesson_player.py): one column, nothing else on screen ---- */
/* Most of the screen; lesson text keeps a readable line length below, while figures and activities use the width. */
.st-key-lp_shell { max-width: 76rem; margin: 0 auto; scroll-margin-top: 4rem; }
.st-key-lp_top { gap: var(--qp-space-3); }
/* The way out of a lesson, and off the lessons page: top-right corner, left of Streamlit's menu button. */
:is(.st-key-lp_dashboard, .st-key-lessons_dashboard) { position: fixed; z-index: 999991; top: .65rem; right: 3.6rem; width: auto; }
:is(.st-key-lp_dashboard, .st-key-lessons_dashboard) button {
  border-radius: var(--qp-radius-pill); border: 1.5px solid var(--qp-border-strong); background: var(--qp-surface);
  font-family: var(--qp-font-display); font-weight: 700; letter-spacing: .08em; text-transform: uppercase;
  box-shadow: var(--qp-shadow-1);
}
:is(.st-key-lp_dashboard, .st-key-lessons_dashboard) button:hover { border-color: var(--qp-accent); color: var(--qp-accent-text); }
/* The landing page's Sign in / Sign out: same corner, lavender on the indigo hero (ui/account.py). */
:is(.st-key-landing_signin, .st-key-landing_signout) { position: fixed; z-index: 999991; top: .65rem; right: 3.6rem; width: auto; }
:is(.st-key-landing_signin, .st-key-landing_signout) button {
  border-radius: var(--qp-radius-pill); border: none; background: var(--qp-on-ink-soft); color: var(--qp-ink);
  font-family: var(--qp-font-display); font-weight: 700; letter-spacing: .08em; text-transform: uppercase;
}
:is(.st-key-landing_signin, .st-key-landing_signout) button:hover { background: var(--qp-on-ink); color: var(--qp-ink); }
.st-key-lp_top [data-testid="stElementContainer"]:has(.qp-progress) { flex: 1 1 auto; }
.qp-progress {
  height: 10px; border-radius: var(--qp-radius-pill); background: var(--qp-surface-2); border: 1px solid var(--qp-border);
  overflow: hidden;
}
.qp-progress > span {
  display: block; height: 100%; background: var(--qp-accent); border-radius: inherit;
  transition: width var(--qp-duration-slow) var(--qp-ease-out);
}
.st-key-lp_shell h1.qp-lp-lesson {
  font-family: var(--qp-font-body); font-size: var(--qp-text-sm); font-weight: 600; line-height: 1.4;
  color: var(--qp-text-muted); letter-spacing: 0; margin: 0; padding: 0;
}
.qp-lp-eyebrow {
  color: var(--qp-accent-text); font-size: var(--qp-text-sm); font-weight: 600; letter-spacing: .02em; margin: 0;
}
.st-key-lp_step [data-testid="stElementContainer"]:has(.qp-step-marker) { margin-bottom: calc(-1 * var(--qp-space-3)); }
.st-key-lp_step h2 { font-size: var(--qp-text-2xl); line-height: 1.2; padding: var(--qp-space-1) 0 var(--qp-space-2); }
.st-key-lp_step h2:focus { outline: none; }
.st-key-lp_step :is(p, li) { font-size: var(--qp-text-md); line-height: 1.6; }
/* On wider screens the lesson fills the room with larger type. */
@media (min-width: 900px) {
  .st-key-lp_step h2 { font-size: var(--qp-text-3xl); }
  .st-key-lp_step :is(p, li) { font-size: var(--qp-text-lg); }
}
.st-key-lp_step [data-testid="stMarkdownContainer"] { max-width: 80ch; }
.st-key-lp_answer [role="radiogroup"] { counter-reset: qp-option; gap: var(--qp-space-2); width: 100%; }
.st-key-lp_answer [role="radiogroup"] > label {
  counter-increment: qp-option; width: 100%; margin: 0; padding: var(--qp-space-3) var(--qp-space-4);
  border: 1px solid var(--qp-border-strong); border-radius: var(--qp-radius-md); background: var(--qp-surface);
}
.st-key-lp_answer [role="radiogroup"] > label:hover { border-color: var(--qp-accent); }
.st-key-lp_answer [role="radiogroup"] > label:has(input:checked) {
  border-color: var(--qp-accent); box-shadow: 0 0 0 2px var(--qp-accent-soft); background: var(--qp-accent-soft);
}
.st-key-lp_answer [role="radiogroup"] > label:has(input:focus-visible) { outline: 2px solid var(--qp-primary); outline-offset: 2px; }
.qp-kbd-hint { color: var(--qp-text-muted); font-size: var(--qp-text-xs); margin: 0; }
@media (hover: none), (max-width: 640px) { .qp-kbd-hint { display: none; } }
.st-key-lp_actions { gap: var(--qp-space-3); }
.qp-lp-badge {
  position: relative; width: 72px; height: 72px; margin: var(--qp-space-4) auto 0; border-radius: 50%;
  display: flex; align-items: center; justify-content: center; font-size: 2.2rem;
  background: var(--qp-reward); color: var(--qp-surface); box-shadow: var(--qp-shadow-2);
}
.qp-celebrate { animation: qp-pop var(--qp-duration-celebrate) var(--qp-ease-out) both; }
.qp-celebrate::after {
  content: ""; position: absolute; inset: -6px; border-radius: 50%; border: 3px solid var(--qp-reward);
  animation: qp-ripple 900ms var(--qp-ease-out) 200ms both;
}
@keyframes qp-pop { 0% { transform: scale(.4); opacity: 0; } 60% { transform: scale(1.12); opacity: 1; } 100% { transform: scale(1); } }
@keyframes qp-ripple { 0% { transform: scale(.8); opacity: .9; } 100% { transform: scale(1.8); opacity: 0; } }
@media (prefers-reduced-motion: reduce) {
  .qp-progress > span { transition: none; }
  .qp-celebrate, .qp-celebrate::after { animation: none; }
  .qp-celebrate::after { display: none; }
}

/* dot-grid texture used only for the Proficient lab/card accents */
.qp-dotgrid {
  background-image: radial-gradient(var(--qp-brand-mist) 1px, transparent 1px);
  background-size: 14px 14px;
}

/* ---- landing hero: a full-screen block of solid indigo (ui/landing_sections.py) ---- */
/* The hero runs edge to edge, so the page mustn't scroll sideways by the width of a scrollbar. */
[data-testid="stMain"]:has(.qp-cine) { overflow-x: hidden; }
.qp-cine {
  position: relative; overflow: hidden; isolation: isolate;
  /* Up over the page's top padding (4rem) and the gap after the theme's own elements (1rem). */
  margin: -5rem calc(50% - 50vw) 0; min-height: 100vh; padding: 7rem clamp(1rem, 7vw, 7rem) 4rem;
  display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, .85fr); align-items: center; gap: 2rem;
  background: var(--qp-ink); color: var(--qp-on-ink);
}
.qp-cine .qp-wordmark {
  position: absolute; top: 1.4rem; left: clamp(1rem, 7vw, 7rem); margin: 0;
  font-family: var(--qp-font-display); font-weight: 700; font-size: 1.25rem; letter-spacing: .12em;
  text-transform: uppercase; color: var(--qp-on-ink);
}
.qp-cine-copy { position: relative; z-index: 1; max-width: 40rem; }
.qp-cine h1 {
  color: var(--qp-on-ink); font-family: var(--qp-font-display); font-weight: 700; text-transform: uppercase;
  font-size: clamp(2.6rem, 6.4vw, 5.6rem); line-height: .95; letter-spacing: .01em; margin: 0; padding: 0;
}
.qp-cine .qp-hero-sub {
  color: var(--qp-on-ink-soft); max-width: 30rem; margin: 1.6rem 0 0; font-size: 1.05rem; line-height: 1.6;
}
.qp-cine [data-testid="stHeaderActionElements"] { display: none; }
.qp-cine-art {
  position: absolute; z-index: 0; top: -6%; bottom: -6%; left: 44%; width: min(34rem, 46vw);
  display: flex; justify-content: center; pointer-events: none;
}
.qp-fridge { height: 100%; width: auto; overflow: visible; }
.qp-fridge-float { animation: qp-float 7s ease-in-out infinite alternate; }
/* Solid palette colors only: lavender plates with mist rims, cornflower cables, white signal pulses. */
.qp-fridge-plate, .qp-fridge-chip { fill: var(--qp-on-ink-soft); }
.qp-fridge-rim, .qp-fridge-part { fill: var(--qp-brand-mist); }
.qp-fridge-pipe { fill: var(--qp-brand-soft); }
.qp-fridge-rod { stroke: var(--qp-brand-soft); stroke-width: 3; }
.qp-fridge-coil { fill: none; stroke: var(--qp-brand-mist); stroke-width: 2; }
.qp-fridge-cable { fill: none; stroke: var(--qp-brand-bright); stroke-width: 2; }
.qp-fridge-pulse {
  fill: none; stroke: var(--qp-on-ink); stroke-width: 3.5; stroke-linecap: round;
  stroke-dasharray: 3 97; animation: qp-signal 3.2s linear infinite;
}
.qp-fridge-coupler { stroke: var(--qp-brand-soft); stroke-width: 2; }
.qp-qubit { fill: var(--qp-brand-deep); animation: qp-blink 3s steps(1, end) infinite; }
.qp-dust { fill: var(--qp-brand-bright); animation: qp-drift 6s ease-in-out infinite alternate; }
@keyframes qp-float { from { transform: translateY(0); } to { transform: translateY(-10px); } }
/* pathLength="100": one dash per cable, running from the top of the fridge down to the chip. */
@keyframes qp-signal { from { stroke-dashoffset: 100; } to { stroke-dashoffset: 0; } }
@keyframes qp-blink { 0% { fill: var(--qp-brand-deep); } 70% { fill: var(--qp-brand-bright); } }
@keyframes qp-drift { from { transform: translateY(0); } to { transform: translateY(-14px); } }
/* The ring button: a solid lavender circle with a partly drawn ring turning around it. */
.qp-ring-cta {
  position: absolute; z-index: 2; right: clamp(1.5rem, 9vw, 9rem); top: 50%; translate: 0 -50%;
  width: 9.5rem; height: 9.5rem; border-radius: 50%; display: grid; place-items: center; text-align: center;
  border: none; background: var(--qp-on-ink-soft);
  color: var(--qp-ink) !important; text-decoration: none !important;
  font-family: var(--qp-font-display); font-weight: 700; font-size: .95rem; letter-spacing: .12em;
  text-transform: uppercase; line-height: 1.25;
  transition: transform var(--qp-duration-base) var(--qp-ease-out), background var(--qp-duration-base);
}
.qp-ring-cta span { max-width: 6.5rem; }
.qp-ring-cta::before {
  content: ""; position: absolute; inset: -14px; border-radius: 50%;
  border: 2px solid transparent; border-top-color: var(--qp-brand-bright); border-left-color: var(--qp-brand-bright);
  animation: qp-spin 7s linear infinite;
}
.qp-ring-cta:hover { transform: scale(1.06); background: var(--qp-on-ink); }
.qp-ring-cta:focus-visible { outline: 3px solid var(--qp-on-ink-accent); outline-offset: 20px; }
@keyframes qp-spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
/* Streamlit's menu button sits on top of the hero: give it the hero's light text. */
.stApp:has(.qp-cine) [data-testid="stToolbar"] :is(button, a) { color: var(--qp-on-ink); }
@media (max-width: 760px) {
  .qp-cine { grid-template-columns: 1fr; min-height: 92vh; padding-top: 5.5rem; align-content: center; }
  /* No room beside the headline: the quantum computer moves below it, between the text and the ring button. */
  .qp-cine-art { position: relative; inset: auto; width: 100%; height: 16rem; order: 2; }
  .qp-ring-cta { order: 3; }
  .qp-ring-cta { position: relative; right: auto; top: auto; translate: none; margin: 1.5rem 0 0 14px; }
}
@media (prefers-reduced-motion: reduce) {
  .qp-fridge-float, .qp-fridge-pulse, .qp-qubit, .qp-dust, .qp-ring-cta::before { animation: none; }
  .qp-fridge-pulse { display: none; }
}

/* ---- landing chapters: a big number, then an uppercase title ---- */
.qp-chapter { display: flex; align-items: baseline; gap: 1rem; margin: 3.5rem 0 1.2rem; scroll-margin-top: 4.5rem; }
.qp-chapter-num {
  font-family: var(--qp-font-display); font-weight: 700; font-size: 1.25rem; letter-spacing: .14em;
  color: var(--qp-brand-alt); border-top: 2px solid var(--qp-accent); padding-top: .3rem;
}
.qp-chapter h2 {
  font-family: var(--qp-font-display); font-weight: 700; text-transform: uppercase; letter-spacing: .02em;
  font-size: clamp(1.9rem, 4vw, 3rem); line-height: 1; margin: 0; padding: 0; color: var(--qp-text);
}
.qp-chapter [data-testid="stHeaderActionElements"] { display: none; }
/* Chapters take focus after a dot or the ring button is used, so screen readers continue from there. They
   aren't controls, so they show no focus ring. */
[data-qp-section]:focus { outline: none; }

/* ---- dot navigation down the right edge of the landing page ---- */
.qp-dots {
  position: fixed; z-index: 999991; right: 1.1rem; top: 50%; translate: 0 -50%;
  display: flex; flex-direction: column; gap: .35rem; padding: .45rem .3rem; border-radius: var(--qp-radius-pill);
  background: var(--qp-ink);
}
.qp-dots a { display: grid; place-items: center; width: 1.6rem; height: 1.6rem; border-radius: 50%; }
.qp-dots a::before {
  content: ""; width: 6px; height: 6px; border-radius: 50%; background: var(--qp-on-ink-accent);
  transition: all var(--qp-duration-base) var(--qp-ease-out);
}
.qp-dots a[aria-current="true"]::before {
  width: 14px; height: 14px; background: transparent; border: 2px solid var(--qp-on-ink);
  box-shadow: inset 0 0 0 2.5px var(--qp-ink), inset 0 0 0 6px var(--qp-on-ink);
}
.qp-dots a:hover::before { background: var(--qp-on-ink); }
.qp-dots a:focus-visible { outline: 2px solid var(--qp-on-ink-accent); outline-offset: 1px; }
@media (max-width: 760px) { .qp-dots { display: none; } }

.qp-pathcard {
  background: var(--qp-surface); border: 1px solid var(--qp-border); border-radius: var(--qp-radius-xl);
  padding: 1.3rem 1.1rem 1rem; text-align: left; min-height: 210px; box-shadow: var(--qp-shadow-1);
}
.qp-pathcard .qp-path-icon { font-size: 1.7rem; }
/* Each pathway's card carries a solid band of its blue (the same blues as LEVEL_ACCENTS in ui/tokens.py). */
.qp-band-elementary { border-top: 12px solid var(--qp-brand-bright); }
.qp-band-proficient { border-top: 12px solid var(--qp-brand-soft); }
.qp-band-erudite { border-top: 12px solid var(--qp-brand-deep); }
.qp-pathcard h3 { color: var(--qp-text); margin: .4rem 0 0; }
.qp-pathcard .qp-path-age { color: var(--qp-brand-alt); font-family: var(--qp-font-mono); font-size: var(--qp-text-xs); }
.qp-pathcard p { color: var(--qp-text-soft); font-size: .92rem; line-height: 1.45; margin: .5rem 0 0; }

.qp-howcard { text-align: center; padding: .4rem; }
.qp-howcard .qp-how-icon { font-size: 1.6rem; }

/* ---- landing sections (ui/landing_sections.py) ---- */
.qp-section-lead { color: var(--qp-text-soft); font-size: 1.05rem; line-height: 1.6; }
.qp-stats { display: flex; flex-wrap: wrap; gap: .6rem; margin-top: .4rem; }
.qp-stat {
  background: var(--qp-surface); border: 1px solid var(--qp-border); border-radius: 14px; padding: .5rem .9rem;
}
.qp-stat b { font-family: var(--qp-font-display); font-size: 1.35rem; color: var(--qp-brand-alt); margin-right: .4rem; }
.qp-stat span { color: var(--qp-text-soft); }

.qp-bloch { display: flex; flex-direction: column; align-items: center; }
.qp-bloch svg { width: 100%; max-width: 250px; height: auto; }
.qp-bloch-shell {
  fill: var(--qp-surface);
  stroke: var(--qp-brand-deep); stroke-width: 1.4;
}
.qp-bloch-back {
  fill: none; stroke: var(--qp-brand-mist); stroke-width: 1.2; stroke-dasharray: 4 5;
}
.qp-bloch-front {
  fill: none; stroke: var(--qp-brand-mist); stroke-width: 1.6; stroke-dasharray: 6 6;
  animation: qp-bloch-flow 5s linear infinite;
}
.qp-bloch-axis { stroke: var(--qp-brand-mist); stroke-width: 1.2; stroke-dasharray: 3 4; }
.qp-bloch-drop { stroke: var(--qp-brand-bright); stroke-width: 1.2; stroke-dasharray: 3 3; }
.qp-bloch-state { stroke: var(--qp-brand-bright); stroke-width: 3; stroke-linecap: round; }
.qp-bloch-tip { fill: var(--qp-brand-bright); }
.qp-bloch-halo {
  fill: var(--qp-brand-bright); transform-box: fill-box; transform-origin: center;
  animation: qp-bloch-pulse 2.8s ease-in-out infinite;
}
.qp-bloch-pole { fill: var(--qp-text-soft); }
.qp-bloch-label { fill: var(--qp-text-soft); font-family: var(--qp-font-mono); font-size: 15px; text-anchor: middle; }
.qp-bloch .qp-bloch-caption {
  color: var(--qp-text-muted); font-size: .85rem; text-align: center; max-width: 300px; margin: .4rem auto 0;
}
@keyframes qp-bloch-flow { to { stroke-dashoffset: -120; } }
@keyframes qp-bloch-pulse { 0%, 100% { opacity: .12; transform: scale(.75); } 50% { opacity: .4; transform: scale(1.25); } }
@media (prefers-reduced-motion: reduce) { .qp-bloch-front, .qp-bloch-halo { animation: none; } }

.qp-step {
  background: var(--qp-surface); border: 1px solid var(--qp-border); border-radius: 18px;
  padding: 1.1rem 1.1rem 1rem; min-height: 170px;
}
.qp-step .qp-step-num {
  display: inline-flex; width: 30px; height: 30px; border-radius: 50%; align-items: center; justify-content: center;
  background: var(--qp-primary); color: var(--qp-on-primary); font-family: var(--qp-font-display); font-weight: 700;
  margin-right: .5rem;
}
.qp-step .qp-step-icon { font-size: 1.3rem; vertical-align: middle; }
.qp-step h4 { margin: .6rem 0 .3rem; color: var(--qp-text); }
.qp-step p { color: var(--qp-text-soft); font-size: .93rem; line-height: 1.5; margin: 0; }

.qp-inside { min-height: 330px; }
.qp-inside .qp-inside-meta { color: var(--qp-brand-alt); font-family: var(--qp-font-mono); font-size: var(--qp-text-xs); }
.qp-inside ul { margin: .5rem 0 0; padding-left: 1.1rem; }
.qp-inside li { color: var(--qp-text-soft); font-size: .88rem; line-height: 1.45; }
.qp-inside .qp-inside-more { list-style: none; margin-left: -1.1rem; color: var(--qp-text-muted); }

.qp-footer { margin-top: 3rem; padding: 1.4rem 0 .6rem; border-top: 1px solid var(--qp-border); text-align: center; }
.qp-footer p { color: var(--qp-text-soft); margin: .25rem 0; font-size: .92rem; }
.qp-footer b { color: var(--qp-text); }
.qp-footer .qp-footer-brand { font-family: var(--qp-font-display); color: var(--qp-brand-alt); font-weight: 600; font-size: 1.05rem; }
.qp-footer .qp-footer-note { color: var(--qp-text-muted); font-size: .85rem; }
.qp-footer a { color: var(--qp-link); }
"""


def apply_theme(level: str | None = None) -> None:
    """Inject the stylesheet for ``level``'s accent (None: the landing page's indigo). Call once per run."""
    # st.html with only a <style> tag applies the CSS without adding an empty row to the page.
    st.html(f"<style>{_variables(level)}{_CSS}</style>")
    st.components.v2.component("ancillia_page_script", js=_PAGE_JS)(key="page_script", height=0)
