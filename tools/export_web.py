"""Export Ancillia's content and design tokens for the JavaScript site in web/.

The Python app stays the single source of the lesson content: this script writes web/data/content.js (curriculum,
quizzes, walkthroughs, activities, sources, landing copy and drawings), web/css/tokens.css (the design tokens as CSS
custom properties) and copies the self-hosted fonts. Run it again after changing any content:

    python tools/export_web.py
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
sys.path.insert(0, str(ROOT))
os.environ.setdefault("STREAMLIT_BROWSER_GATHER_USAGE_STATS", "false")

import ast  # noqa: E402
from types import SimpleNamespace  # noqa: E402

import numpy as np  # noqa: E402

from ui import landing_sections as landing  # noqa: E402
from ui import rewards  # noqa: E402
from ui.activity_content import ACTIVITIES  # noqa: E402
from ui.tokens import BRAND, COLORS, DEFAULT_ACCENT, LEVEL_ACCENTS, SCALE  # noqa: E402
from ui.walkthrough_content import SOURCES, WALKTHROUGHS  # noqa: E402


def app_constants() -> SimpleNamespace:
    """app.py's top-level UPPER_CASE constants, without running the app (importing app.py would start Streamlit)."""
    tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
    keep = []
    for node in tree.body:
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        if any(isinstance(t, ast.Name) and t.id.isupper() for t in targets) and node.value is not None:
            keep.append(node)
    namespace: dict[str, Any] = {"Any": Any}
    for node in keep:
        try:
            exec(compile(ast.Module(body=[node], type_ignores=[]), "app.py", "exec"), namespace)
        except NameError:
            pass  # a constant built from something the export doesn't need
    return SimpleNamespace(**namespace)


app = app_constants()


def plain(value: Any) -> Any:
    """Turn tuples, numpy values and complex numbers into JSON. A complex number becomes {"re": .., "im": ..}."""
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [plain(v) for v in value]
    if isinstance(value, np.ndarray):
        return plain(value.tolist())
    if isinstance(value, (complex, np.complexfloating)):
        return {"re": float(value.real), "im": float(value.imag)}
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return float(value)
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise TypeError(f"can't export {type(value).__name__}: {value!r}")


# Lesson notes that say Qiskit computes a result are true in the Python app. In the browser the same results come
# from web/js/quantum.js (tested against Qiskit in tests/test_web.py), so the site says that instead.
WEB_WORDING = [
    # Erudite walkthroughs put the simulation in an "Interactive" tab beside a code editor, not below the text.
    ("Enter any amplitudes below: the page normalizes them and applies the rule.",
     "Enter any amplitudes in the Interactive tab, or change them in the code: either way they're normalized and "
     "the rule applied."),
    ("The code below is what this page runs when you press Run.",
     "The code in the Code tab does exactly this: press Run, then change it."),
    ("The noise lab below reports it.", "The noise lab later in this lesson reports it."),
    ("The demo above lists the most likely bitstrings with their cut values.",
     "The demo in the previous step lists the most likely bitstrings with their cut values, and the code in the "
     "Code tab prints them too."),
    ("(try the Z option above)", "(try the Z option in the previous step)"),
    ("Results come from Qiskit's simulator each time you press Run",
     "Results come from the simulator in your browser (tested against Qiskit) each time you press Run"),
    ("Every recipe is run on Qiskit's simulator", "Every recipe is run on the simulator in your browser"),
    ("sampled live on Qiskit's simulator", "sampled live on the simulator in your browser"),
    ("computed exactly with Qiskit's DensityMatrix class", "computed exactly in your browser"),
    ("computed with Qiskit's DensityMatrix", "computed in your browser"),
    ("Fidelity is computed with Qiskit's quantum_info module", "Fidelity is computed in your browser"),
    ("Simulated with Qiskit; the tests check", "Simulated in your browser; the Python app's tests check"),
    ("Pressing Run below runs exactly this program.", "Pressing Run below simulates this program in your browser."),
]


def web_wording(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: web_wording(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [web_wording(v) for v in value]
    if isinstance(value, str):
        for old, new in WEB_WORDING:
            value = value.replace(old, new)
    return value


def content() -> dict[str, Any]:
    return {
        "APP_TITLE": app.APP_TITLE,
        "LEVELS": app.LEVELS,
        "LEVEL_META": app.LEVEL_META,
        "NAV_LABELS": app.NAV_LABELS,
        "NAV_ICONS": app.NAV_ICONS,
        "CURRICULUM": app.CURRICULUM,
        "ERUDITE_TRACKS": app.ERUDITE_TRACKS,
        "QUIZZES": app.QUIZZES,
        "WALKTHROUGHS": web_wording(WALKTHROUGHS),
        "ACTIVITIES": web_wording(ACTIVITIES),
        "SOURCES": {k: {"title": t, "url": u} for k, (t, u) in SOURCES.items()},
        "XP": {"lesson": rewards.LESSON_XP, "activity": rewards.ACTIVITY_XP, "quiz": rewards.QUIZ_XP,
               "lab": rewards.LAB_XP, "coin": rewards.COIN_XP},
        "LANDING": {
            # No author, mentor or GitHub link: the public site names no people (D36).
            "productName": landing.PRODUCT_NAME,
            "about": landing.ABOUT_TEXT, "blochCaption": landing.BLOCH_CAPTION,
            "steps": [{"icon": i, "title": t, "text": x} for i, t, x in landing.STEPS],
            "pathwayCovers": landing.PATHWAY_COVERS, "footerNote": landing.FOOTER_NOTE,
            "heroTitle": landing.HERO_TITLE, "heroText": landing.HERO_TEXT, "heroCta": landing.HERO_CTA,
            "sections": [{"anchor": a, "label": l} for a, l in landing.SECTIONS],
        },
        "ART": {"fridge": landing.fridge_svg(), "bloch": landing.bloch_sphere(),
                # Where each plate and the chip sit in the drawing, for the landing page's camera.
                "fridgeGeometry": {"width": 400, "height": 640, "plates": landing.FRIDGE_PLATES,
                                   "chip": landing.FRIDGE_CHIP}},
    }


def tokens_css() -> str:
    def decl(tokens: dict[str, str]) -> str:
        return "\n".join(f"  --qp-{k}: {v};" for k, v in tokens.items())

    def accent(a: dict[str, str]) -> dict[str, str]:
        return {"accent": a["fill"], "on-accent": a["on-fill"], "radius": a["radius"],
                "accent-text": a["text"], "accent-soft": a["soft"]}

    out = ["/* Generated by tools/export_web.py from ui/tokens.py. Don't edit by hand. */",
           f":root {{\n{decl(SCALE | BRAND | COLORS | accent(DEFAULT_ACCENT))}\n}}"]
    for level, a in LEVEL_ACCENTS.items():
        out.append(f'[data-level="{level}"] {{\n{decl(accent(DEFAULT_ACCENT | a))}\n}}')
    return "\n\n".join(out) + "\n"


def main() -> None:
    (WEB / "data").mkdir(parents=True, exist_ok=True)
    (WEB / "css").mkdir(parents=True, exist_ok=True)
    lines = ["// Generated by tools/export_web.py from the Python app's content. Don't edit by hand.", ""]
    for name, value in content().items():
        lines.append(f"export const {name} = {json.dumps(plain(value), ensure_ascii=False, indent=1)};\n")
    (WEB / "data" / "content.js").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    (WEB / "css" / "tokens.css").write_text(tokens_css(), encoding="utf-8", newline="\n")
    shutil.copytree(ROOT / "static" / "fonts", WEB / "fonts", dirs_exist_ok=True)
    print("wrote web/data/content.js, web/css/tokens.css, web/fonts/")


if __name__ == "__main__":
    main()
