"""Ancillia's look: one stylesheet, built from ui/tokens.py, in a light and a dark theme.

Light is the default. Streamlit picks the theme (it follows the device, and the
⋮ menu → Settings lets a learner choose), and themes its own widgets from
``.streamlit/config.toml``. The custom HTML (cards, page headers, the landing
page) is styled here with ``--qp-*`` CSS variables, which need to know which
theme Streamlit chose:

* before any script runs, the device's ``prefers-color-scheme`` decides;
* then a tiny component (``_THEME_JS``) watches Streamlit's text color and sets
  ``<html data-qp-theme="light|dark">``, so a choice made in Streamlit's
  settings applies instantly.

Graphics drawn in Python (Graphviz diagrams, Plotly marker colors) can't use CSS
variables; they call ``token()``, which follows the theme Streamlit reports with
each rerun.
"""

from __future__ import annotations

import streamlit as st

from ui.tokens import BRAND, DARK, DEFAULT_ACCENT, LEVEL_ACCENTS, LIGHT, SCALE

_DARK_TEXT = "#0E1330"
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
    """A color token for the theme Streamlit last reported (light until it reports one)."""
    return (DARK if st.context.theme.type == "dark" else LIGHT)[name]


def _declarations(tokens: dict[str, str]) -> str:
    return " ".join(f"--qp-{name}: {value};" for name, value in tokens.items())


def _accent(level: str | None, theme: str) -> dict[str, str]:
    accent = LEVEL_ACCENTS.get(level or "", DEFAULT_ACCENT)
    shared = {"accent": accent["fill"], "on-accent": accent["on-fill"], "radius": accent["radius"]} if theme == "light" else {}
    return shared | {"accent-text": accent[f"text-{theme}"], "accent-soft": accent[f"soft-{theme}"]}


def _variables(level: str | None) -> str:
    light = _declarations(SCALE | BRAND | LIGHT | _accent(level, "light"))
    dark = _declarations(DARK | _accent(level, "dark"))
    return (
        f":root {{ {light} }}"
        f' @media (prefers-color-scheme: dark) {{ :root:not([data-qp-theme="light"]) {{ {dark} }} }}'
        f' :root[data-qp-theme="dark"] {{ {dark} }}'
    )


# Streamlit sets the theme's text color on <body> and never on anything this file styles, so it's a
# reliable signal; the emotion class on .stApp changes whenever the theme does.
_THEME_JS = """
export default function () {
  if (window.__qpThemeSync) { window.__qpThemeSync(); return; }
  const sync = () => {
    const [r, g, b] = (getComputedStyle(document.body).color.match(/\\d+/g) || [0, 0, 0]).map(Number);
    document.documentElement.dataset.qpTheme = 0.299 * r + 0.587 * g + 0.114 * b > 128 ? "dark" : "light";
  };
  window.__qpThemeSync = sync;
  const app = document.querySelector(".stApp");
  if (app) new MutationObserver(sync).observe(app, { attributes: true, attributeFilter: ["class"] });
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => setTimeout(sync, 50));
  sync();
}
"""

# Keep HTML out of this CSS, comments included: st.html's sanitizer drops the whole style block if it
# sees "<" followed by a letter or "/".
_CSS = """
/* ---- page ---- */
.stApp { background: radial-gradient(circle at 12% 0%, var(--qp-page-glow) 0%, var(--qp-bg) 55%); }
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
  background: var(--qp-accent-soft); border: 1px solid color-mix(in srgb, var(--qp-accent) 45%, transparent);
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
.qp-feedback-success { background: var(--qp-success-bg); border-color: color-mix(in srgb, var(--qp-success) 35%, transparent); }
.qp-feedback-error { background: var(--qp-error-bg); border-color: color-mix(in srgb, var(--qp-error) 35%, transparent); }
.qp-feedback-warning { background: var(--qp-warning-bg); border-color: color-mix(in srgb, var(--qp-warning) 35%, transparent); }
.qp-feedback-info { background: var(--qp-info-bg); border-color: color-mix(in srgb, var(--qp-info) 35%, transparent); }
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

.qp-pagehead {
  padding: 1.3rem 1.5rem; border-radius: var(--qp-radius); margin-bottom: 1rem;
  background: linear-gradient(120deg, var(--qp-accent-soft) 0%, var(--qp-surface) 100%);
  border: 1px solid var(--qp-border); border-bottom: 3px solid var(--qp-accent); box-shadow: var(--qp-shadow-2);
}
.qp-pagehead h1 { color: var(--qp-text); margin: 0; font-size: 2.05rem; }
.qp-pagehead p { color: var(--qp-text-soft); margin: .4rem 0 0; font-size: 1.02rem; }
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
  font-size: 1.9rem; background: linear-gradient(135deg, var(--qp-accent), var(--qp-primary)); flex-shrink: 0;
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
[class*="st-key-qp_fb_success_"] { background: var(--qp-success-bg); border-color: color-mix(in srgb, var(--qp-success) 35%, transparent); }
[class*="st-key-qp_fb_error_"] { background: var(--qp-error-bg); border-color: color-mix(in srgb, var(--qp-error) 35%, transparent); }
[class*="st-key-qp_fb_warning_"] { background: var(--qp-warning-bg); border-color: color-mix(in srgb, var(--qp-warning) 35%, transparent); }
[class*="st-key-qp_fb_info_"] { background: var(--qp-info-bg); border-color: color-mix(in srgb, var(--qp-info) 35%, transparent); }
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
  background: linear-gradient(120deg, var(--qp-accent-soft) 0%, var(--qp-surface) 70%);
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
.st-key-lp_shell { max-width: 46rem; margin: 0 auto; scroll-margin-top: 4rem; }
.st-key-lp_top { gap: var(--qp-space-3); }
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
.st-key-lp_step [data-testid="stMarkdownContainer"] { max-width: 70ch; }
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
  background-image: radial-gradient(color-mix(in srgb, var(--qp-brand-teal) 30%, transparent) 1px, transparent 1px);
  background-size: 14px 14px;
}

/* ---- landing hero: an ink band in both themes ---- */
.qp-hero {
  background: radial-gradient(circle at 20% 0%, var(--qp-ink-glow) 0%, var(--qp-ink) 62%); border-radius: 28px;
  padding: 3rem 1.5rem 2rem; text-align: center; color: var(--qp-on-ink);
}
.qp-wordmark {
  font-family: var(--qp-font-display); font-weight: 600; letter-spacing: .02em; color: var(--qp-on-ink-accent);
  margin: 0; font-size: 1.05rem;
}
.qp-hero h1 { color: var(--qp-on-ink); font-size: 2.7rem; line-height: 1.12; margin: .6rem auto 0; max-width: 640px; }
.qp-hero .qp-hero-sub {
  color: var(--qp-on-ink-soft); max-width: 560px; margin: 1rem auto 0; font-size: 1.05rem; line-height: 1.55;
}

.qp-orbit-wrap { display: flex; justify-content: center; margin: 1.6rem 0 .2rem; }
.qp-orbit-svg { width: 168px; height: 168px; }
.qp-orbit-ring { fill: none; stroke-width: 1.3; }
.qp-ring-a {
  stroke: color-mix(in srgb, var(--qp-brand-violet) 55%, transparent);
  transform-origin: 110px 110px; transform: rotate(-22deg) scaleY(.52);
}
.qp-ring-b {
  stroke: color-mix(in srgb, var(--qp-brand-teal) 50%, transparent);
  transform-origin: 110px 110px; transform: rotate(58deg) scaleY(.52);
}
.qp-orbit-core, .qp-orbit-tip { fill: var(--qp-brand-coral); }
.qp-orbit-spin { transform-origin: 110px 110px; animation: qp-spin 9s linear infinite; }
.qp-orbit-axis { stroke: var(--qp-brand-coral); stroke-width: 2.6; stroke-linecap: round; }
@keyframes qp-spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) { .qp-orbit-spin { animation: none; } }

.qp-choose-label { color: var(--qp-text); font-family: var(--qp-font-display); font-size: 1.1rem; margin: 2rem 0 .9rem; }

.qp-pathcard {
  background: var(--qp-surface); border: 1px solid var(--qp-border); border-radius: var(--qp-radius-xl);
  padding: 1.3rem 1.1rem 1rem; text-align: left; min-height: 210px; box-shadow: var(--qp-shadow-1);
}
.qp-pathcard .qp-path-icon { font-size: 1.7rem; }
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
  fill: color-mix(in srgb, var(--qp-brand-violet) 8%, transparent);
  stroke: color-mix(in srgb, var(--qp-text-soft) 55%, transparent); stroke-width: 1.4;
}
.qp-bloch-back {
  fill: none; stroke: color-mix(in srgb, var(--qp-text-soft) 30%, transparent); stroke-width: 1.2; stroke-dasharray: 4 5;
}
.qp-bloch-front {
  fill: none; stroke: var(--qp-brand-teal); stroke-width: 1.6; stroke-dasharray: 6 6;
  animation: qp-bloch-flow 5s linear infinite;
}
.qp-bloch-axis { stroke: color-mix(in srgb, var(--qp-text-soft) 45%, transparent); stroke-width: 1.2; stroke-dasharray: 3 4; }
.qp-bloch-drop { stroke: color-mix(in srgb, var(--qp-brand-coral) 55%, transparent); stroke-width: 1.2; stroke-dasharray: 3 3; }
.qp-bloch-state { stroke: var(--qp-brand-coral); stroke-width: 3; stroke-linecap: round; }
.qp-bloch-tip { fill: var(--qp-brand-coral); }
.qp-bloch-halo {
  fill: var(--qp-brand-coral); transform-box: fill-box; transform-origin: center;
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
    """Inject the stylesheet for ``level``'s accent (None: the landing page's brand violet). Call once per run."""
    # st.html with only a <style> tag applies the CSS without adding an empty row to the page.
    st.html(f"<style>{_variables(level)}{_CSS}</style>")
    st.components.v2.component("ancillia_theme_sync", js=_THEME_JS)(key="theme_sync", height=0)
