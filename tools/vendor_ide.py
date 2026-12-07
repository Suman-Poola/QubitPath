"""Download the Erudite code editor's libraries into web/vendor, so the site loads nothing from other hosts.

- CodeMirror 6 (the editor) from jsDelivr's ES-module builds. Each build imports its dependencies by URL with a
  pinned version, and different packages pin different versions; CodeMirror breaks if two copies of
  @codemirror/state load, so every package is saved once (at the version below) and every import is pointed at it.
- Pyodide (CPython compiled to WebAssembly) and its NumPy wheel, which run the learner's code in a Web Worker.

Each library goes in a folder named with its version (the site lets browsers cache /vendor/ for 30 days), so an update gets a
new address: change the version here, run this, update CODEMIRROR_DIR / PYODIDE_DIR in web/js/ide.js and
web/js/py-worker.js, and delete the old folder.

Run: python tools/vendor_ide.py
"""

from __future__ import annotations

import json
import re
import shutil
import urllib.request
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"
CDN = "https://cdn.jsdelivr.net"

# Every CodeMirror / Lezer package the editor uses, at one version each (all current CodeMirror 6 releases).
CODEMIRROR = {
    "@codemirror/state": "6.7.6",
    "@codemirror/view": "6.44.2",
    "@codemirror/language": "6.13.1",
    "@codemirror/commands": "6.11.2",
    "@codemirror/search": "6.7.3",
    "@codemirror/autocomplete": "6.20.4",
    "@codemirror/lint": "6.9.8",
    "@codemirror/lang-python": "6.2.1",
    "@codemirror/streamparser": "6.0.0",
    "@lezer/common": "1.5.7",
    "@lezer/highlight": "1.2.5",
    "@lezer/lr": "1.4.13",
    "@lezer/python": "1.1.21",
    "@marijn/find-cluster-break": "1.0.4",
    "style-mod": "4.1.5",
    "w3c-keyname": "2.2.8",
    "crelt": "1.0.7",
}
CODEMIRROR_LICENSE_FROM = "@codemirror/view"

PYODIDE_VERSION = "0.27.7"
PYODIDE_FILES = ["pyodide.mjs", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]
PYODIDE_PACKAGES = ["numpy"]


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "ancillia-vendor"}), timeout=120) as r:
        return r.read()


def local_name(package: str) -> str:
    return package.replace("@", "").replace("/", "__") + ".js"


def vendor_codemirror() -> None:
    out = WEB / "vendor" / f"codemirror-{CODEMIRROR[CODEMIRROR_LICENSE_FROM]}"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    import_re = re.compile(r'"/npm/((?:@[^/@"]+/)?[^/@"]+)@[^/"]+/\+esm"')
    for package, version in CODEMIRROR.items():
        code = fetch(f"{CDN}/npm/{package}@{version}/+esm").decode("utf-8")
        for dep in set(import_re.findall(code)):
            if dep not in CODEMIRROR:
                raise SystemExit(f"{package} imports {dep}, which isn't in CODEMIRROR: add it")
        code = import_re.sub(lambda m: f'"./{local_name(m.group(1))}"', code)
        code = re.sub(r"\n//# sourceMappingURL=.*", "", code)
        (out / local_name(package)).write_text(code, encoding="utf-8", newline="\n")
        print("codemirror:", package, version)
    (out / "LICENSE").write_bytes(fetch(f"{CDN}/npm/{CODEMIRROR_LICENSE_FROM}@{CODEMIRROR[CODEMIRROR_LICENSE_FROM]}/LICENSE"))


def vendor_pyodide() -> None:
    out = WEB / "vendor" / f"pyodide-{PYODIDE_VERSION}"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    base = f"{CDN}/pyodide/v{PYODIDE_VERSION}/full/"
    for name in PYODIDE_FILES:
        (out / name).write_bytes(fetch(base + name))
        print("pyodide:", name)
    lock = json.loads((out / "pyodide-lock.json").read_text(encoding="utf-8"))
    wanted, queue = set(), list(PYODIDE_PACKAGES)
    while queue:
        name = queue.pop()
        if name in wanted:
            continue
        wanted.add(name)
        queue += lock["packages"][name].get("depends", [])
    for name in sorted(wanted):
        file_name = lock["packages"][name]["file_name"]
        (out / file_name).write_bytes(fetch(base + file_name))
        print("pyodide package:", file_name)
    (out / "LICENSE").write_bytes(fetch(f"https://raw.githubusercontent.com/pyodide/pyodide/{PYODIDE_VERSION}/LICENSE"))


if __name__ == "__main__":
    vendor_codemirror()
    vendor_pyodide()
