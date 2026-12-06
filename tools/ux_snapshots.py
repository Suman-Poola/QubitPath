"""Screenshots + axe accessibility scan of the main screens (dev-only tool).

Starts its own Streamlit server, walks the Elementary and Erudite journeys in
Chrome at phone, tablet and desktop widths, saves first-screen screenshots, and
runs axe-core on every page.

Setup (once, not needed by the deployed app):  pip install -r requirements-dev.txt
Run from the repo root:                         python tools/ux_snapshots.py before
Output:                                         docs/screenshots/<label>/
"""

from __future__ import annotations

import json
import socket
import subprocess
import sys
import time
import urllib.request
from collections import Counter
from pathlib import Path

from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
VIEWPORTS = {"375": (375, 812), "768": (768, 1024), "1280": (1280, 900)}
# The device's color preference. Ancillia looks the same under both (D26); "dark" checks that it does.
SCHEMES = ["light", "dark"]
# (file name, level to start, nav pill to click after starting; None = stay on the lessons page)
SCREENS = [
    ("landing", None, None),
    ("elementary-lessons", "Elementary", None),
    ("elementary-home", "Elementary", "Home"),
    ("elementary-lab", "Elementary", "Magic Coin Machine"),
    ("elementary-quiz", "Elementary", "Quiz & Games"),
    ("elementary-progress", "Elementary", "My Progress"),
    ("erudite-lessons", "Erudite", None),
]
# Screens opened straight from a link: (file name, query string).
LINKED_SCREENS = [
    ("elementary-player", "?page=lesson&level=elementary&lesson=EL2"),
    ("erudite-player", "?page=lesson&level=erudite&lesson=HF2"),
]


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_server(port: int) -> subprocess.Popen:
    proc = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "app.py", "--server.port", str(port), "--server.headless", "true"],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    for _ in range(120):
        try:
            if urllib.request.urlopen(f"http://localhost:{port}/_stcore/health", timeout=1).read() == b"ok":
                return proc
        except OSError:
            time.sleep(0.5)
    proc.kill()
    raise RuntimeError("Streamlit server did not start")


def settle(page: Page, timeout: float = 60) -> None:
    """Wait until Streamlit has finished running the script and nothing new has rendered for a moment."""
    page.wait_for_selector('[data-testid="stApp"]', timeout=timeout * 1000)
    deadline, quiet_since = time.time() + timeout, None
    while time.time() < deadline:
        running = page.locator('[data-testid="stStatusWidget"]').count() > 0
        if running:
            quiet_since = None
        elif quiet_since is None:
            quiet_since = time.time()
        elif time.time() - quiet_since > 1.2:
            break
        time.sleep(0.2)
    # Streamlit's local-dev promo toast is not part of the app.
    promo = page.get_by_role("button", name="Don't show again")
    if promo.count():
        promo.first.click()
        time.sleep(0.3)


def open_screen(page: Page, base: str, level: str | None, pill: str | None) -> None:
    page.goto(base)
    settle(page)
    if level:
        page.get_by_role("button", name=f"Start {level}", exact=True).first.click()
        settle(page)
    if pill:
        page.locator('[data-testid="stMain"] [data-testid="stButtonGroup"] button', has_text=pill).first.click()
        settle(page)
    page.evaluate("document.querySelector('[data-testid=\"stMain\"]')?.scrollTo(0, 0)")
    time.sleep(0.3)


def open_link(page: Page, base: str, query: str) -> None:
    page.goto(base + query)
    settle(page)
    time.sleep(0.3)


def main(label: str) -> None:
    out = ROOT / "docs" / "screenshots" / label
    out.mkdir(parents=True, exist_ok=True)
    port = free_port()
    server = start_server(port)
    base = f"http://localhost:{port}/"
    axe = Axe()
    report: dict[str, list[dict]] = {}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome")
            for scheme in SCHEMES:
                for vp_name, (w, h) in VIEWPORTS.items():
                    context = browser.new_context(viewport={"width": w, "height": h}, color_scheme=scheme)
                    page = context.new_page()
                    screens = [(name, lambda lv=level, pl=pill: open_screen(page, base, lv, pl)) for name, level, pill in SCREENS]
                    screens += [(name, lambda q=query: open_link(page, base, q)) for name, query in LINKED_SCREENS]
                    for name, open_it in screens:
                        open_it()
                        page.screenshot(path=str(out / f"{name}-{vp_name}-{scheme}.png"))
                        if vp_name == "1280":  # axe results don't depend on width; scan once per scheme
                            violations = axe.run(page).response["violations"]
                            report[f"{name} ({scheme})"] = [
                                {"id": v["id"], "impact": v["impact"], "nodes": len(v["nodes"]), "help": v["help"]}
                                for v in violations
                            ]
                    context.close()
            browser.close()
    finally:
        server.kill()

    (out / "axe.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    totals: Counter[str] = Counter()
    for screen, violations in report.items():
        print(f"{screen}: {sum(v['nodes'] for v in violations)} nodes in {len(violations)} rules")
        for v in violations:
            totals[f"{v['id']} [{v['impact']}] {v['help']}"] += v["nodes"]
    print("\nAll screens:")
    for rule, nodes in totals.most_common():
        print(f"  {nodes:4d}  {rule}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "latest")
