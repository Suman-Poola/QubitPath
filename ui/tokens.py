"""Ancillia's design tokens: the one place colors, spacing, type, radii, depth and motion are defined.

ui/theme.py turns these into CSS custom properties (``--qp-<name>``). Ancillia has one, light, look on every
device (D26). ``.streamlit/config.toml`` themes Streamlit's own widgets and must agree with ``STREAMLIT_THEME``
below; tests/test_tokens.py checks that, and checks every text/background pair against WCAG AA.

Colors are flat and solid: no gradients, glows or see-through tints. Color roles (see docs/design-system.md):

* neutrals: ``bg`` (page), ``surface`` (cards), ``surface-2`` (inputs, wells),
  ``border``, ``text``/``text-soft``/``text-muted``
* brand: ``primary`` (indigo) and ``brand-alt``
* semantic, for feedback only: ``success``, ``error`` (a soft rose, so mistakes
  don't feel like alarms), ``warning``, ``info``, each with a ``-bg`` tint
* quantum states: ``state0`` and ``state1``, the colors of |0⟩ and |1⟩ in every
  chart and diagram (an indigo/orange pair that stays distinct with color-blindness)
* ``reward``: gold, for XP and celebrations only
* ``ink``: solid indigo blocks (the landing hero, page banners), with ``on-ink*`` for their text
* ``BRAND``: the palette's hues for illustration only (never text, never meaning)
"""

from __future__ import annotations

from typing import Any

# The palette Suman chose: five blues, from the deepest to the palest. Every colored surface, button, border and
# illustration is one of them. Only text, input edges and meaningful colors (feedback, |0⟩/|1⟩, rewards) use
# other values, where none of the five is readable enough.
PALETTE: dict[str, str] = {
    "indigo": "#3D52A0", "cornflower": "#7091E6", "periwinkle": "#8697C4", "mist": "#ADBBDA", "lavender": "#EDE8F5",
}

COLORS: dict[str, str] = {
    "bg": PALETTE["lavender"],
    "surface": "#FFFFFF",
    "surface-2": PALETTE["lavender"],
    "border": PALETTE["mist"],
    "border-strong": "#6E7BA6",  # input edges: 3:1 on every surface (WCAG 1.4.11); periwinkle is too pale
    "text": "#161C3D",
    "text-soft": PALETTE["indigo"],
    "text-muted": "#4A5480",
    "primary": PALETTE["indigo"],
    "primary-hover": "#2F4185",
    "primary-soft": PALETTE["lavender"],
    "on-primary": "#FFFFFF",
    "link": PALETTE["indigo"],
    "brand-alt": PALETTE["indigo"],
    "success": "#17784F",
    "success-bg": "#E5F4EC",
    "error": "#B83246",
    "error-bg": "#FBEAEC",
    "warning": "#8A5300",
    "warning-bg": "#FDF3DC",
    "info": PALETTE["indigo"],
    "info-bg": "#FFFFFF",  # Streamlit's st.info has no border, so a lavender box would vanish into the page
    "state0": PALETTE["indigo"],
    "state1": "#B35A00",
    "reward": "#A86F00",
    "ink": PALETTE["indigo"],
    "on-ink": "#FFFFFF",
    "on-ink-soft": PALETTE["lavender"],
    "on-ink-accent": PALETTE["mist"],  # outlines and marks on indigo only (3:1), never text
    # Flat: depth comes from borders, not shadows.
    "shadow-1": "none",
    "shadow-2": "none",
    "shadow-3": "none",
}

# The palette's hues for illustration (the quantum computer, the Bloch sphere, the pathway cards' bands). Never text.
BRAND: dict[str, str] = {
    "brand-deep": PALETTE["indigo"], "brand-bright": PALETTE["cornflower"], "brand-soft": PALETTE["periwinkle"],
    "brand-mist": PALETTE["mist"],
}

# Each pathway's personality: one of the palette's blues for buttons, borders and highlights, and a card radius
# (rounder for younger learners). "on-fill" labels the fill; "text" is the accent as readable text, and "soft" a
# background behind it.
LEVEL_ACCENTS: dict[str, dict[str, str]] = {
    "Elementary": {"fill": PALETTE["cornflower"], "on-fill": "#161C3D", "radius": "24px",
                   "text": PALETTE["indigo"], "soft": PALETTE["lavender"]},
    "Proficient": {"fill": PALETTE["periwinkle"], "on-fill": "#161C3D", "radius": "16px",
                   "text": PALETTE["indigo"], "soft": PALETTE["lavender"]},
    "Erudite": {"fill": PALETTE["indigo"], "on-fill": "#FFFFFF", "radius": "12px",
                "text": PALETTE["indigo"], "soft": PALETTE["lavender"]},
}
# The landing page and anything outside a pathway use the palette's indigo.
DEFAULT_ACCENT: dict[str, str] = LEVEL_ACCENTS["Erudite"] | {"radius": "16px"}

# Theme-independent scales. Spacing is a 4px grid; type is a 1.25 ratio from a 16px base
# (lesson prose uses "md", 17px); weights are 400 / 600 / 700.
SCALE: dict[str, str] = {
    "space-1": "4px", "space-2": "8px", "space-3": "12px", "space-4": "16px",
    "space-5": "24px", "space-6": "32px", "space-7": "48px", "space-8": "64px",
    "text-xs": "0.8rem", "text-sm": "0.875rem", "text-base": "1rem", "text-md": "1.0625rem",
    "text-lg": "1.25rem", "text-xl": "1.5625rem", "text-2xl": "1.953rem", "text-3xl": "2.441rem",
    "leading-body": "1.6", "leading-tight": "1.2",
    "radius-sm": "8px", "radius-md": "12px", "radius-lg": "16px", "radius-xl": "24px", "radius-pill": "999px",
    "font-body": "'IBM Plex Sans', sans-serif",
    "font-display": "'Rajdhani', sans-serif",
    "font-mono": "'IBM Plex Mono', monospace",
    "duration-fast": "150ms", "duration-base": "220ms", "duration-slow": "300ms", "duration-celebrate": "600ms",
    "ease-out": "cubic-bezier(0.2, 0.8, 0.2, 1)", "ease-in": "cubic-bezier(0.4, 0, 1, 1)",
}

# Streamlit's alert hues (st.error, st.success, st.warning, st.info) take the semantic colors.
_ALERT_HUES = {"red": "error", "green": "success", "orange": "warning", "yellow": "warning", "blue": "info"}

# What .streamlit/config.toml's [theme] must say, so Streamlit's widgets match the custom HTML.
STREAMLIT_THEME: dict[str, Any] = {
    "base": "light",
    "primaryColor": COLORS["primary"],
    "backgroundColor": COLORS["bg"],
    "secondaryBackgroundColor": COLORS["surface-2"],
    "textColor": COLORS["text"],
    "linkColor": COLORS["link"],
    "borderColor": COLORS["border-strong"],
    **{f"{hue}{part}": COLORS[role + suffix] for hue, role in _ALERT_HUES.items()
       for part, suffix in (("Color", ""), ("TextColor", ""), ("BackgroundColor", "-bg"))},
    "sidebar": {"backgroundColor": COLORS["surface"]},
}
