"""Design tokens (ui/tokens.py): Streamlit's config agrees with them, every color pair meets WCAG AA, and the look
stays flat and solid in Suman's five-blue palette.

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
from ui.tokens import BRAND, COLORS, DEFAULT_ACCENT, LEVEL_ACCENTS, PALETTE, SCALE, STREAMLIT_THEME  # noqa: E402

TEXT = 4.5  # body text (WCAG 1.4.3)
GRAPHIC = 3.0  # chart marks, input edges, focus rings (WCAG 1.4.11)


class TestConfig(unittest.TestCase):
    def test_config_toml_matches_the_tokens(self):
        config = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
        shown = {k: v for k, v in config["theme"].items() if k in STREAMLIT_THEME}
        self.assertEqual(shown, STREAMLIT_THEME)

    def test_there_is_one_light_theme(self):
        config = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
        self.assertEqual(config["theme"]["base"], "light")
        self.assertNotIn("dark", config["theme"])
        self.assertNotIn("light", config["theme"])


class TestPalette(unittest.TestCase):
    def test_the_palette_is_suman_s_five_blues(self):
        self.assertEqual(set(PALETTE.values()), {"#3D52A0", "#7091E6", "#8697C4", "#ADBBDA", "#EDE8F5"})

    def test_surfaces_brand_and_accents_come_from_the_palette(self):
        allowed = set(PALETTE.values()) | {"#FFFFFF"}  # white cards and inputs
        for role in ("bg", "surface", "surface-2", "border", "primary", "primary-soft", "link", "brand-alt", "ink"):
            with self.subTest(role=role):
                self.assertIn(COLORS[role], allowed)
        self.assertLessEqual(set(BRAND.values()), set(PALETTE.values()))
        for level, accent in [*LEVEL_ACCENTS.items(), ("default", DEFAULT_ACCENT)]:
            with self.subTest(level=level):
                self.assertIn(accent["fill"], PALETTE.values())
                self.assertIn(accent["soft"], PALETTE.values())


class TestContrast(unittest.TestCase):
    def assertContrast(self, fg: str, bgs: list[str], minimum: float, label: str):
        for bg in bgs:
            with self.subTest(pair=f"{label}: {fg} on {bg}"):
                self.assertGreaterEqual(contrast_ratio(fg, bg), minimum)

    def test_text_on_every_surface(self):
        t = COLORS
        surfaces = [t["bg"], t["surface"], t["surface-2"]]
        for role in ("text", "text-soft", "text-muted", "link", "primary", "brand-alt"):
            self.assertContrast(t[role], surfaces, TEXT, role)
        self.assertContrast(t["on-primary"], [t["primary"], t["primary-hover"]], TEXT, "on-primary")
        self.assertContrast(t["primary"], [t["primary-soft"]], TEXT, "primary on primary-soft")

    def test_feedback_colors_read_on_their_tints(self):
        t = COLORS
        for role in ("success", "error", "warning", "info"):
            self.assertContrast(t[role], [t[f"{role}-bg"], t["surface"], t["bg"]], TEXT, role)
            self.assertContrast(t["text"], [t[f"{role}-bg"]], TEXT, f"text on {role}-bg")

    def test_graphics_and_input_edges(self):
        t = COLORS
        for role in ("state0", "state1", "reward"):
            self.assertContrast(t[role], [t["bg"], t["surface"]], GRAPHIC, role)
        self.assertContrast(t["border-strong"], [t["bg"], t["surface"], t["surface-2"]], GRAPHIC, "border-strong")

    def test_state_colors_carry_readable_labels(self):
        # Max-cut nodes put a digit on each state color.
        for role in ("state0", "state1"):
            self.assertContrast(readable_text_on(COLORS[role]), [COLORS[role]], TEXT, f"label on {role}")

    def test_the_indigo_blocks(self):
        t = COLORS
        self.assertContrast(t["on-ink"], [t["ink"]], TEXT, "on-ink")
        self.assertContrast(t["on-ink-soft"], [t["ink"]], TEXT, "on-ink-soft")
        self.assertContrast(t["on-ink-accent"], [t["ink"]], GRAPHIC, "on-ink-accent (outlines and marks)")
        self.assertContrast(t["ink"], [t["on-ink-soft"]], TEXT, "the ring button's label")

    def test_pathway_accents(self):
        for level, a in [*LEVEL_ACCENTS.items(), ("default", DEFAULT_ACCENT)]:
            self.assertContrast(a["on-fill"], [a["fill"]], TEXT, f"{level} label on its buttons")
            self.assertContrast(a["text"], [COLORS["bg"], COLORS["surface"], a["soft"]], TEXT, f"{level} text")
            self.assertContrast(COLORS["text"], [a["soft"]], TEXT, f"text on {level} tint")


class TestStylesheet(unittest.TestCase):
    def test_every_variable_the_css_uses_is_defined(self):
        defined = {*SCALE, *BRAND, *COLORS, "accent", "on-accent", "radius", "accent-text", "accent-soft"}
        used = set(re.findall(r"var\(--qp-([a-z0-9-]+)\)", theme._CSS))
        self.assertEqual(used - defined, set())

    def test_the_css_takes_its_colors_from_tokens(self):
        # #000000 is only mixed in to darken a button on hover.
        self.assertEqual(set(re.findall(r"#[0-9A-Fa-f]{3,8}\b", theme._CSS)) - {"#000000"}, set())
        self.assertNotRegex(theme._CSS, r"rgba?\(")

    def test_colors_are_solid(self):
        # No gradient backgrounds, blur, or see-through blends. The one radial-gradient draws the lab's dot grid:
        # solid mist dots on a clear background.
        self.assertNotRegex(theme._CSS, r"linear-gradient|backdrop-filter|color-mix\([^;]*transparent")
        self.assertEqual(theme._CSS.count("radial-gradient"), 1)


if __name__ == "__main__":
    unittest.main()
