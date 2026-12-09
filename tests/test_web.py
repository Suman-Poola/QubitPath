"""The JavaScript site (web/): its quantum simulator agrees with Qiskit, and its content matches the Python app's.

The browser checks need the dev-only Playwright and Google Chrome (requirements-dev.txt); without them they skip.
"""

from __future__ import annotations

import json
import math
import random
import sys
import unittest
from pathlib import Path

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from ui.walkthrough_content import WALKTHROUGHS  # noqa: E402
from ui.walkthroughs import ideal_probabilities  # noqa: E402

try:
    from playwright.sync_api import sync_playwright

    import web_check
except ImportError:  # dev tools not installed
    sync_playwright = None


def content_circuits() -> list[tuple[int, list]]:
    return [(s["try"]["qubits"], ops) for steps in WALKTHROUGHS.values() for s in steps
            if s.get("try", {}).get("kind") == "circuit" for ops in s["try"]["recipes"].values()]


def random_circuits(count: int = 40, seed: int = 7) -> list[tuple[int, list]]:
    rng = random.Random(seed)
    one, rot, two = ["h", "x", "y", "z", "s", "sdg", "t", "tdg"], ["rx", "ry", "rz", "p"], ["cx", "cz", "swap"]
    out = []
    for _ in range(count):
        n = rng.randint(1, 4)
        ops = []
        for _ in range(rng.randint(1, 10)):
            kind = rng.random()
            if kind < 0.4:
                ops.append([rng.choice(one), rng.randrange(n)])
            elif kind < 0.7 or n == 1:
                ops.append([rng.choice(rot), round(rng.uniform(-math.pi, math.pi), 4), rng.randrange(n)])
            else:
                a, b = rng.sample(range(n), 2)
                ops.append([rng.choice(two), a, b])
        out.append((n, ops))
    return out


def qiskit_amplitudes(n: int, ops: list) -> list[list[float]]:
    qc = QuantumCircuit(n)
    for name, *args in ops:
        getattr(qc, name)(*args)
    return [[float(a.real), float(a.imag)] for a in Statevector.from_instruction(qc).data]


@unittest.skipIf(sync_playwright is None, "Playwright isn't installed (requirements-dev.txt)")
class TestWebSimulator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server, port = web_check.serve()
        cls.pw = sync_playwright().start()
        try:
            cls.browser = cls.pw.chromium.launch(channel="chrome")
        except Exception as e:  # noqa: BLE001
            cls.pw.stop()
            cls.server.shutdown()
            raise unittest.SkipTest(f"Chrome isn't available: {e}")
        cls.page = cls.browser.new_page()
        cls.page.goto(f"http://127.0.0.1:{port}/js/quantum.js")  # any same-origin page will do

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()

    def js(self, expression: str, arg=None):
        return self.page.evaluate(f"async (arg) => {{ const Q = await import('/js/quantum.js'); return {expression}; }}", arg)

    def test_content_circuits_match_qiskit(self):
        circuits = content_circuits()
        self.assertGreater(len(circuits), 10)
        got = self.js("arg.map(([n, ops]) => Q.idealProbabilities(n, ops))", circuits)
        for (n, ops), probs in zip(circuits, got):
            with self.subTest(ops=ops):
                for outcome, p in ideal_probabilities(n, [tuple(o) for o in ops]).items():
                    self.assertAlmostEqual(probs[outcome], p, places=9)

    def test_random_circuits_match_qiskit_amplitudes(self):
        circuits = random_circuits()
        got = self.js("arg.map(([n, ops]) => Q.runCircuit(n, ops).amplitudes().map(a => [a.re, a.im]))", circuits)
        for (n, ops), amps in zip(circuits, got):
            with self.subTest(n=n, ops=ops):
                np.testing.assert_allclose(np.array(amps), np.array(qiskit_amplitudes(n, ops)), atol=1e-9)

    def test_pauli_expectations_match_qiskit(self):
        from qiskit.quantum_info import SparsePauliOp
        for n, ops in random_circuits(15, seed=11):
            labels = ["".join(random.Random(len(ops) + k).choice("IXYZ") for _ in range(n)) for k in range(3)]
            got = self.js("arg.labels.map(l => Q.runCircuit(arg.n, arg.ops).expectation(l))", {"n": n, "ops": ops, "labels": labels})
            qc = QuantumCircuit(n)
            for name, *args in ops:
                getattr(qc, name)(*args)
            sv = Statevector.from_instruction(qc)
            for label, value in zip(labels, got):
                with self.subTest(ops=ops, label=label):
                    self.assertAlmostEqual(value, float(sv.expectation_value(SparsePauliOp(label)).real), places=9)

    def test_sampling_follows_probabilities(self):
        counts = self.js("Q.sampleCounts(2, [['h', 0], ['cx', 0, 1]], 20000, Q.seededRandom(1))")
        self.assertEqual(sum(counts.values()), 20000)
        self.assertEqual(counts["01"] + counts["10"], 0)
        self.assertAlmostEqual(counts["00"] / 20000, 0.5, delta=0.02)

    def test_minimize_finds_a_minimum(self):
        result = self.js("Q.minimize(([x, y]) => (x - 1) ** 2 + (y + 2) ** 2 + 3, [0, 0])")
        self.assertAlmostEqual(result["fun"], 3, places=5)


class TestWebContent(unittest.TestCase):
    def test_exported_content_is_current(self):
        """web/data/content.js matches the Python content; run tools/export_web.py after changing lessons."""
        import export_web
        text = (ROOT / "web" / "data" / "content.js").read_text(encoding="utf-8")
        for name in ("WALKTHROUGHS", "ACTIVITIES", "CURRICULUM", "QUIZZES"):
            with self.subTest(name=name):
                expected = json.dumps(export_web.plain(export_web.content()[name]), ensure_ascii=False, indent=1)
                self.assertIn(f"export const {name} = {expected};", text)

    def test_web_wording_still_applies(self):
        """Each phrase export_web.py rewords for the browser is still in the Python content (else it went stale)."""
        import export_web
        from ui.activity_content import ACTIVITIES
        raw = json.dumps(export_web.plain({"w": WALKTHROUGHS, "a": ACTIVITIES}), ensure_ascii=False)
        for old, _ in export_web.WEB_WORDING:
            with self.subTest(phrase=old):
                self.assertIn(old, raw)


class TestWebPolicies(unittest.TestCase):
    """The legal pages and security.txt match what the site does (web/js/pages/legal.js, docs/decisions.md D34)."""

    WEB = ROOT / "web"

    def test_security_txt_is_valid_and_current(self):
        """RFC 9116: Contact and one Expires, less than a year away. Renew Expires before this fails."""
        import datetime
        text = (self.WEB / ".well-known" / "security.txt").read_text(encoding="utf-8")
        fields = [line.split(":", 1) for line in text.splitlines() if line and not line.startswith("#")]
        names = [name.strip().lower() for name, _ in fields]
        self.assertIn("contact", names)
        self.assertEqual(names.count("expires"), 1)
        expires = datetime.datetime.fromisoformat(dict((n.strip().lower(), v.strip()) for n, v in fields)["expires"].replace("Z", "+00:00"))
        now = datetime.datetime.now(datetime.timezone.utc)
        self.assertGreater(expires, now + datetime.timedelta(days=30), "security.txt expires within a month: renew it")
        self.assertLess(expires, now + datetime.timedelta(days=366))

    def test_every_page_links_the_legal_pages(self):
        html = (self.WEB / "index.html").read_text(encoding="utf-8")
        for route in ("#/privacy", "#/terms", "#/accessibility", "mailto:privacy@ancillia.org"):
            self.assertIn(f'href="{route}"', html)

    def test_privacy_policy_matches_the_site(self):
        """The policy says nothing personal is collected and Cloudflare's analytics is the only outside company the
        browser contacts: keep it that way, or update the policy."""
        import re
        csp = next(line for line in (self.WEB / "_headers").read_text(encoding="utf-8").splitlines() if "Content-Security-Policy" in line)
        outside = set(re.findall(r"https?://([^/;\s]+)", csp))
        self.assertLessEqual(outside, {"static.cloudflareinsights.com", "cloudflareinsights.com"},
                             "the CSP allows another site: say so in the privacy policy")
        code = "\n".join(p.read_text(encoding="utf-8") for p in (self.WEB / "js").rglob("*.js")
                         if p.name != "legal.js")  # the policy's own text names Cloudflare's script
        for tracker in ("document.cookie", "sendBeacon", "googletagmanager", "google-analytics", "cloudflareinsights"):
            self.assertNotIn(tracker, code, f"{tracker} collects data: update the privacy policy first")
        legal = (self.WEB / "js" / "pages" / "legal.js").read_text(encoding="utf-8")
        if outside:
            self.assertIn("Cloudflare Web Analytics", legal, "the CSP allows Cloudflare's analytics: the policy must describe it")
        self.assertRegex(legal, r'const UPDATED = "[A-Z][a-z]+ \d{1,2}, \d{4}";')
        for linked in ("vendor/katex/LICENSE", "vendor/marked/LICENSE.md", "fonts/OFL-rajdhani.txt"):
            self.assertTrue((self.WEB / linked).exists(), linked)
        for folder in ("codemirror", "pyodide"):
            versioned = next(self.WEB.joinpath("vendor").glob(f"{folder}-*"))
            self.assertIn(f"/vendor/{versioned.name}/LICENSE", legal, "update the licence links in legal.js")

    def test_site_names_no_people_and_no_repository(self):
        """D36: the public site doesn't show the author's or mentor's names or link to the GitHub repository."""
        import export_web
        from ui import landing_sections as landing
        names = [landing.AUTHOR_CREDIT, landing.MENTOR_CREDIT, landing.GITHUB_URL, "github.com/Suman-Poola"]
        for path in [*self.WEB.rglob("*.js"), *self.WEB.rglob("*.html"), *self.WEB.rglob("*.css"), self.WEB / "_headers"]:
            if "vendor" in path.parts:
                continue
            text = path.read_text(encoding="utf-8")
            for name in names:
                self.assertNotIn(name, text, f"{path.relative_to(self.WEB)} mentions {name}")
        self.assertNotIn("author", export_web.content()["LANDING"])

    def test_site_claims_no_copyright(self):
        """D38: no copyright notice on the site (the open-source licences keep their own)."""
        import re
        for path in [*self.WEB.rglob("*.js"), *self.WEB.rglob("*.html"), *self.WEB.rglob("*.css")]:
            if "vendor" in path.parts:
                continue
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"©|&copy;|copyright|all rights reserved", text, re.I),
                              f"{path.relative_to(self.WEB)} has a copyright notice")


if __name__ == "__main__":
    unittest.main()
