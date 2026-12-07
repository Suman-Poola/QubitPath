"""Open pages of the JavaScript site (web/) in Chrome and report problems.

    python tools/web_check.py dev/walk/grover lesson/HF1 --shot out.png --width 390
    python tools/web_check.py dev/widgets --eval "document.querySelectorAll('[data-widget]').length"
    python tools/web_check.py lab --click "text=Run" --shot lab.png
    python tools/web_check.py home --setup "localStorage.setItem('ancillia.progress', JSON.stringify({version:2,data:{level:'Erudite'}}))"

Routes are written without "#/" (Git Bash would rewrite "#/..." as a file path); "" or "landing" is the landing page.

For each route it prints JavaScript errors, failed requests and console errors, and exits 1 if there were any.
--eval runs an expression after the page settles and prints the result. --click clicks a Playwright selector
first (repeatable). --shot saves a full-page screenshot (one route: that file; several: numbered). The site is
served from web/ on a free local port. Uses the installed Chrome via Playwright (requirements-dev.txt).
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import socket
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

WEB = Path(__file__).resolve().parent.parent / "web"


class _Quiet(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".woff2": "font/woff2"}

    def log_message(self, *args):
        pass


def serve() -> tuple[http.server.ThreadingHTTPServer, int]:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(_Quiet, directory=str(WEB)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, port


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("routes", nargs="+", help='routes without "#/", e.g. landing, home, dev/walk/grover')
    ap.add_argument("--setup", help="JavaScript run before the app loads (e.g. to seed saved progress)")
    ap.add_argument("--level", help="start with this pathway chosen (Elementary, Proficient or Erudite)")
    ap.add_argument("--shot", help="screenshot path (.png)")
    ap.add_argument("--eval", help="JavaScript expression to evaluate and print")
    ap.add_argument("--click", action="append", default=[], help="Playwright selector to click before checking")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--wait", type=int, default=600, help="ms to wait after load (animations, async renders)")
    args = ap.parse_args()

    server, port = serve()
    problems = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        for n, route in enumerate(args.routes):
            page = browser.new_page(viewport={"width": args.width, "height": args.height})
            issues: list[str] = []
            page.on("pageerror", lambda e, issues=issues: issues.append(f"JS error: {e}"))
            page.on("console", lambda m, issues=issues: issues.append(f"console.{m.type}: {m.text}") if m.type in ("error", "warning") else None)
            page.on("requestfailed", lambda r, issues=issues: issues.append(f"request failed: {r.url}"))
            page.on("response", lambda r, issues=issues: issues.append(f"HTTP {r.status}: {r.url}") if r.status >= 400 else None)
            if args.level:
                page.add_init_script(f"try {{ if (!localStorage.getItem('ancillia.progress')) localStorage.setItem('ancillia.progress', JSON.stringify({{version: 2, data: {{level: {json.dumps(args.level)}}}}})) }} catch (e) {{}}")
            if args.setup:
                page.add_init_script(args.setup)
            hash_ = "#/" + ("" if route in ("", "landing", "/") else route.lstrip("#/"))
            page.goto(f"http://127.0.0.1:{port}/{hash_}", wait_until="networkidle")
            page.wait_for_timeout(args.wait)
            for sel in args.click:
                try:
                    page.click(sel, timeout=5000)
                    page.wait_for_timeout(400)
                except Exception as e:  # noqa: BLE001
                    issues.append(f"click {sel!r} failed: {str(e).splitlines()[0]}")
            print(f"== {route}: {len(issues)} issue(s)")
            for i in issues:
                print("  ", i)
            problems += len(issues)
            if args.eval:
                print("   eval:", json.dumps(page.evaluate(args.eval), ensure_ascii=False)[:4000])
            if args.shot:
                path = args.shot if len(args.routes) == 1 else args.shot.replace(".png", f"-{n}.png")
                page.screenshot(path=path, full_page=True)
                print("   screenshot:", path)
            page.close()
        browser.close()
    server.shutdown()
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
