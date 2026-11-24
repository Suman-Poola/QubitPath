"""Ancillia's design tokens: the one place colors, spacing, type, radii, depth and motion are defined.

ui/theme.py turns these into CSS custom properties (``--qp-<name>``) for the
light and dark themes. ``.streamlit/config.toml`` themes Streamlit's own widgets
and must agree with ``STREAMLIT_THEME`` below; tests/test_tokens.py checks that,
and checks every text/background pair against WCAG AA in both themes.

Color roles (see docs/design-system.md):

* neutrals: ``bg`` (page), ``surface`` (cards), ``surface-2`` (inputs, wells),
  ``border``, ``text``/``text-soft``/``text-muted``
* brand: ``primary`` (violet) and ``brand-alt`` (the wordmark's teal)
* semantic, for feedback only: ``success``, ``error`` (a soft rose, so mistakes
  don't feel like alarms), ``warning``, ``info``, each with a ``-bg`` tint
* quantum states: ``state0`` and ``state1``, the colors of |0⟩ and |1⟩ in every
  chart and diagram (a blue/orange pair that stays distinct with color-blindness)
* ``reward``: gold, for XP and celebrations only
* ``ink``: the landing hero band, which stays dark in both themes (``on-ink*`` for its text)
* ``BRAND``: the logo hues, for decoration only (never text, never meaning)
"""

from __future__ import annotations

LIGHT: dict[str, str] = {
    "bg": "#F6F6FA",
    "surface": "#FFFFFF",
    "surface-2": "#EEEEF5",
    "border": "#DEDEEA",
    "border-strong": "#848599",  # input edges: 3:1 on every surface (WCAG 1.4.11)
    "text": "#1F2133",
    "text-soft": "#3B3E5C",
    "text-muted": "#5D6080",
    "primary": "#5B4BE0",
    "primary-hover": "#4A3BC9",
    "primary-soft": "#ECE9FD",
    "on-primary": "#FFFFFF",
    "link": "#4A3BC9",
    "brand-alt": "#0A7067",
    "success": "#17784F",
    "success-bg": "#E5F4EC",
    "error": "#B83246",
    "error-bg": "#FBEAEC",
    "warning": "#8A5300",
    "warning-bg": "#FDF3DC",
    "info": "#2B5CC7",
    "info-bg": "#E9EFFC",
    "state0": "#2F6FDB",
    "state1": "#B35A00",
    "reward": "#A86F00",
    "page-glow": "#EFEDFB",
    "ink": "#0E1330",
    "ink-glow": "#262C66",
    "on-ink": "#F4F3FF",
    "on-ink-soft": "#C9C8F0",
    "on-ink-accent": "#3DD6C9",
    "shadow-1": "0 1px 2px rgba(20, 22, 50, 0.06), 0 1px 3px rgba(20, 22, 50, 0.08)",
    "shadow-2": "0 4px 14px rgba(20, 22, 50, 0.08)",
    "shadow-3": "0 14px 36px rgba(20, 22, 50, 0.12)",
}

DARK: dict[str, str] = {
    "bg": "#0E1330",
    "surface": "#151A3F",
    "surface-2": "#1A2050",
    "border": "#2A3060",
    "border-strong": "#676CA1",
    "text": "#F4F3FF",
    "text-soft": "#C9C8F0",
    "text-muted": "#A6A9D6",
    "primary": "#8B7FF5",
    "primary-hover": "#A196F8",
    "primary-soft": "#221F50",
    "on-primary": "#0E1330",
    "link": "#3DD6C9",
    "brand-alt": "#3DD6C9",
    "success": "#4CC98F",
    "success-bg": "#13322F",
    "error": "#F27D8E",
    "error-bg": "#3A1B2E",
    "warning": "#F0B44C",
    "warning-bg": "#33291A",
    "info": "#7FA6F5",
    "info-bg": "#18264D",
    "state0": "#6EA0F5",
    "state1": "#F5A04A",
    "reward": "#F2C14E",
    "page-glow": "#1A2050",
    "ink": "#0E1330",
    "ink-glow": "#262C66",
    "on-ink": "#F4F3FF",
    "on-ink-soft": "#C9C8F0",
    "on-ink-accent": "#3DD6C9",
    # On dark, depth comes from lighter surfaces, so shadows stay faint.
    "shadow-1": "0 1px 2px rgba(0, 0, 0, 0.25)",
    "shadow-2": "0 4px 14px rgba(0, 0, 0, 0.3)",
    "shadow-3": "0 14px 36px rgba(0, 0, 0, 0.4)",
}

# The logo's hues, identical in both themes. Decoration only: they don't reach text contrast on light.
BRAND: dict[str, str] = {"brand-violet": "#7C6FF2", "brand-teal": "#1FBFB2", "brand-coral": "#FF8A65"}

# Each pathway's personality: an accent for buttons, borders and highlights, and a card radius
# (rounder for younger learners). "fill" is the same in both themes; text and tints differ.
LEVEL_ACCENTS: dict[str, dict[str, str]] = {
    "Elementary": {
        "fill": "#FF8A65", "on-fill": "#0E1330", "radius": "24px",
        "text-light": "#A8401C", "soft-light": "#FFEDE6",
        "text-dark": "#FFA285", "soft-dark": "#3A2233",
    },
    "Proficient": {
        "fill": "#1FBFB2", "on-fill": "#0E1330", "radius": "16px",
        "text-light": "#0A7067", "soft-light": "#E1F6F4",
        "text-dark": "#3DD6C9", "soft-dark": "#12343F",
    },
    "Erudite": {
        "fill": "#6F4BF2", "on-fill": "#FFFFFF", "radius": "12px",
        "text-light": "#5634D6", "soft-light": "#EEEAFE",
        "text-dark": "#A99CFF", "soft-dark": "#262457",
    },
}
# The landing page and anything outside a pathway use the brand violet.
DEFAULT_ACCENT: dict[str, str] = {
    "fill": "#5B4BE0", "on-fill": "#FFFFFF", "radius": "16px",
    "text-light": "#4A3BC9", "soft-light": "#ECE9FD",
    "text-dark": "#A196F8", "soft-dark": "#262457",
}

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
    "font-display": "'Space Grotesk', sans-serif",
    "font-mono": "'IBM Plex Mono', monospace",
    "duration-fast": "150ms", "duration-base": "220ms", "duration-slow": "300ms", "duration-celebrate": "600ms",
    "ease-out": "cubic-bezier(0.2, 0.8, 0.2, 1)", "ease-in": "cubic-bezier(0.4, 0, 1, 1)",
}

# Streamlit's alert hues (st.error, st.success, st.warning, st.info) take the semantic colors.
_ALERT_HUES = {"red": "error", "green": "success", "orange": "warning", "yellow": "warning", "blue": "info"}

# What .streamlit/config.toml must say, so Streamlit's widgets match the custom HTML.
STREAMLIT_THEME: dict[str, dict[str, str]] = {
    theme_name: {
        "primaryColor": tokens["primary"],
        "backgroundColor": tokens["bg"],
        "secondaryBackgroundColor": tokens["surface-2"],
        "textColor": tokens["text"],
        "linkColor": tokens["link"],
        "borderColor": tokens["border-strong"],
        **{f"{hue}{part}": tokens[role + suffix] for hue, role in _ALERT_HUES.items()
           for part, suffix in (("Color", ""), ("TextColor", ""), ("BackgroundColor", "-bg"))},
        "sidebar": {"backgroundColor": tokens["surface"]},
    }
    for theme_name, tokens in (("light", LIGHT), ("dark", DARK))
}
