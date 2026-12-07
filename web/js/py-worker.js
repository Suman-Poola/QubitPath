// The Erudite code editor's Python, in a Web Worker so a long or endless program never freezes the page (the
// editor's Stop button ends the worker). Pyodide (CPython compiled to WebAssembly) and NumPy load from
// vendor/pyodide-<version>; web/py/qiskit, Ancillia's in-browser Qiskit, is copied into Python's file system.
//
// Messages in:  {type: "run", id, code}
// Messages out: {type: "status", text}, {type: "ready"}, {type: "stdout" | "stderr", id, text},
//               {type: "display", id, kind, payload}, {type: "done", id, result: {error} | {latex} | {repr} | {}}

import { loadPyodide } from "../vendor/pyodide-0.27.7/pyodide.mjs"; // tools/vendor_ide.py

const ROOT = new URL("../", import.meta.url);

// Every file of web/py/qiskit (tests/test_ide.py checks this list against the folder).
export const QISKIT_FILES = [
  "qiskit/__init__.py",
  "qiskit/_core.py",
  "qiskit/exceptions.py",
  "qiskit/circuit/__init__.py",
  "qiskit/circuit/library/__init__.py",
  "qiskit/primitives/__init__.py",
  "qiskit/quantum_info/__init__.py",
  "qiskit/visualization/__init__.py",
];

const RUNNER = `
import linecache, sys, traceback
from pyodide.code import eval_code

FILE = "<your code>"

def ancillia_run(code):
    linecache.cache[FILE] = (len(code), None, code.splitlines(True), FILE)
    ns = {"__name__": "__main__"}
    try:
        value = eval_code(code, ns, filename=FILE)
    except BaseException as e:
        frames = [f for f in traceback.extract_tb(e.__traceback__) if f.filename == FILE]
        text = "".join(traceback.format_exception_only(type(e), e))
        if frames:
            text = "Traceback (most recent call last):\\n" + "".join(traceback.format_list(frames)) + text
        return {"error": text}
    finally:
        sys.stdout.flush()
    if value is None:
        return {}
    if hasattr(value, "_repr_latex_"):
        return {"latex": value._repr_latex_()}
    return {"repr": repr(value)}
`;

let current = null; // the id of the run in progress
const post = (msg) => self.postMessage(msg);

async function start() {
  post({ type: "status", text: "Starting Python (the first time downloads about 17 MB)…" });
  const py = await loadPyodide({ indexURL: new URL("vendor/pyodide-0.27.7/", ROOT).href });
  post({ type: "status", text: "Loading NumPy…" });
  await py.loadPackage("numpy", { messageCallback: () => {}, errorCallback: (m) => console.error(m) });
  post({ type: "status", text: "Loading Qiskit…" });
  const home = "/home/pyodide/";
  const texts = await Promise.all(QISKIT_FILES.map(async (f) => {
    const r = await fetch(new URL(`py/${f}`, ROOT));
    if (!r.ok) throw new Error(`Couldn't load ${f} (${r.status})`);
    return r.text();
  }));
  QISKIT_FILES.forEach((f, k) => {
    const parts = f.split("/").slice(0, -1);
    for (let i = 1; i <= parts.length; i++) {
      const dir = home + parts.slice(0, i).join("/");
      if (!py.FS.analyzePath(dir).exists) py.FS.mkdir(dir);
    }
    py.FS.writeFile(home + f, texts[k]);
  });
  py.registerJsModule("ancillia_display", {
    show: (kind, payload) => post({ type: "display", id: current, kind, payload: payload.toJs({ dict_converter: Object.fromEntries }) }),
  });
  py.setStdout({ batched: (text) => post({ type: "stdout", id: current, text: `${text}\n` }) });
  py.setStderr({ batched: (text) => post({ type: "stderr", id: current, text: `${text}\n` }) });
  py.runPython(`import sys; sys.path.insert(0, "${home}")`);
  py.runPython(RUNNER);
  py.runPython("import qiskit, numpy"); // warm up, so the first Run is quick
  post({ type: "ready" });
  return py;
}

const ready = start().catch((err) => {
  post({ type: "status", text: "" });
  post({ type: "fatal", text: `Python couldn't start: ${err.message ?? err}` });
  throw err;
});

self.onmessage = async ({ data }) => {
  if (data.type !== "run") return;
  let py;
  try { py = await ready; } catch { return; }
  current = data.id;
  let result;
  try {
    const out = py.globals.get("ancillia_run")(data.code);
    result = out.toJs({ dict_converter: Object.fromEntries });
    out.destroy();
  } catch (err) {
    result = { error: String(err.message ?? err) };
  }
  post({ type: "done", id: data.id, result });
  current = null;
};
