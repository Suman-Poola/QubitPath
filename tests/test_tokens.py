"""Design tokens (ui/tokens.py): Streamlit's config agrees with them, and every color pair meets WCAG AA.

Run from the repo root:  python -m unittest tests.test_tokens
"""

from __future__ import annotations

import re
import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ui import theme  # noqa: E402
from ui.theme import contrast_ratio, readable_text_on  # noqa: E402
from ui.tokens import BRAND, DARK, DEFAULT_ACCENT, LEVEL_ACCENTS, LIGHT, SCALE, STREAMLIT_THEME  # noqa: E402

THEMES = {"light": LIGHT, "dark": DARK}
TEXT = 4.5  # body text (WCAG 1.4.3)
GRAPHIC = 3.0  # chart marks, input edges, focus rings (WCAG 1.4.11)


class TestConfig(unittest.TestCase):
    def test_config_toml_matches_the_tokens(self):
        config = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
        for name, expected in STREAMLIT_THEME.items():
            with self.subTest(theme=name):
                self.assertEqual(config["theme"][name], expected)

    def test_both_themes_define_the_same_tokens(self):
        self.assertEqual(LIGHT.keys(), DARK.keys())


class TestContrast(unittest.TestCase):
    def assertContrast(self, fg: str, bgs: list[str], minimum: float, label: str):
        for bg in bgs:
            with self.subTest(pair=f"{label}: {fg} on {bg}"):
                self.assertGreaterEqual(contrast_ratio(fg, bg), minimum)

    def test_text_on_every_surface(self):
        for name, t in THEMES.items():
            surfaces = [t["bg"], t["surface"], t["surface-2"]]
            for role in ("text", "text-soft", "text-muted", "link", "primary", "brand-alt"):
                self.assertContrast(t[role], surfaces, TEXT, f"{name} {role}")
            self.assertContrast(t["on-primary"], [t["primary"], t["primary-hover"]], TEXT, f"{name} on-primary")
            self.assertContrast(t["primary"], [t["primary-soft"]], TEXT, f"{name} primary on primary-soft")

    def test_feedback_colors_read_on_their_tints(self):
        for name, t in THEMES.items():
            for role in ("success", "error", "warning", "info"):
                self.assertContrast(t[role], [t[f"{role}-bg"], t["surface"], t["bg"]], TEXT, f"{name} {role}")
                self.assertContrast(t["text"], [t[f"{role}-bg"]], TEXT, f"{name} text on {role}-bg")

    def test_graphics_and_input_edges(self):
        for name, t in THEMES.items():
            for role in ("state0", "state1", "reward"):
                self.assertContrast(t[role], [t["bg"], t["surface"]], GRAPHIC, f"{name} {role}")
            self.assertContrast(t["border-strong"], [t["bg"], t["surface"], t["surface-2"]], GRAPHIC, f"{name} border-strong")

    def test_state_colors_carry_readable_labels(self):
        # Max-cut nodes put a digit on each state color.
        for name, t in THEMES.items():
            for role in ("state0", "state1"):
                self.assertContrast(readable_text_on(t[role]), [t[role]], TEXT, f"{name} label on {role}")

    def test_the_hero_band(self):
        for name, t in THEMES.items():
            self.assertContrast(t["on-ink"], [t["ink"], t["ink-glow"]], TEXT, f"{name} on-ink")
            self.assertContrast(t["on-ink-soft"], [t["ink"], t["ink-glow"]], TEXT, f"{name} on-ink-soft")
            self.assertContrast(t["on-ink-accent"], [t["ink"], t["ink-glow"]], TEXT, f"{name} on-ink-accent")

    def test_pathway_accents(self):
        for level, a in [*LEVEL_ACCENTS.items(), ("default", DEFAULT_ACCENT)]:
            self.assertContrast(a["on-fill"], [a["fill"]], TEXT, f"{level} label on its buttons")
            for name, t in THEMES.items():
                self.assertContrast(a[f"text-{name}"], [t["bg"], t["surface"], a[f"soft-{name}"]], TEXT, f"{name} {level} text")
                self.assertContrast(t["text"], [a[f"soft-{name}"]], TEXT, f"{name} text on {level} tint")


class TestStylesheet(unittest.TestCase):
    def test_every_variable_the_css_uses_is_defined(self):
        defined = {*SCALE, *BRAND, *LIGHT, "accent", "on-accent", "radius", "accent-text", "accent-soft"}
        used = set(re.findall(r"var\(--qp-([a-z0-9-]+)\)", theme._CSS))
        self.assertEqual(used - defined, set())

    def test_the_css_takes_its_colors_from_tokens(self):
        # #000000 is only mixed in to darken a button on hover.
        self.assertEqual(set(re.findall(r"#[0-9A-Fa-f]{3,8}\b", theme._CSS)) - {"#000000"}, set())
        self.assertNotRegex(theme._CSS, r"rgba?\(")


if __name__ == "__main__":
    unittest.main()
