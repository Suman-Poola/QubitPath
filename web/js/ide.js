// The Erudite code editor: CodeMirror 6 (vendor/codemirror) with the step's starter code (web/py/lessons/<id>.py),
// run by Python in a Web Worker (py-worker.js) with Ancillia's in-browser Qiskit. Edits are kept per lesson cell in
// this browser; Reset brings back the starter code.

import { h, mount, button, countsChart } from "./ui.js";

const CM = "../vendor/codemirror-6.44.2/"; // tools/vendor_ide.py
const CODE_KEY = "ancillia.code";
const CELL = /^# %% Step (\d+)\s*$/m;

// ---------------------------------------------------------------------------
// Starter code: web/py/lessons/<id>.py, split into "# %% Step N" cells
// ---------------------------------------------------------------------------

const lessonFiles = new Map();

async function lessonCells(lessonId) {
  if (!lessonFiles.has(lessonId)) {
    lessonFiles.set(lessonId, fetch(new URL(`../py/lessons/${lessonId}.py`, import.meta.url)).then((r) => {
      if (!r.ok) throw new Error(`No starter code for ${lessonId}`);
      return r.text();
    }).then((text) => {
      const parts = text.split(CELL);
      const cells = new Map();
      for (let i = 1; i < parts.length; i += 2) cells.set(Number(parts[i]), parts[i + 1].trim() + "\n");
      return cells;
    }));
  }
  return lessonFiles.get(lessonId);
}

// The cell for walkthrough step `step` (1-based): its own, else the nearest earlier one, else the first.
export async function starterCode(lessonId, step) {
  const cells = await lessonCells(lessonId);
  const numbers = [...cells.keys()].sort((a, b) => a - b);
  const n = numbers.filter((k) => k <= step).pop() ?? numbers[0];
  return { cell: n, code: cells.get(n) };
}

function savedCode() {
  try { return JSON.parse(localStorage.getItem(CODE_KEY)) ?? {}; } catch { return {}; }
}

function saveCode(key, code) {
  try {
    const all = savedCode();
    if (code === null) delete all[key]; else all[key] = code;
    localStorage.setItem(CODE_KEY, JSON.stringify(all));
  } catch { /* storage full or blocked: edits last for this visit only */ }
}

// ---------------------------------------------------------------------------
// Python, shared by every editor on the page
// ---------------------------------------------------------------------------

let worker = null;
let runs = new Map(); // id -> handlers
let nextId = 1;
let status = { text: "", ready: false };
const statusListeners = new Set();

function setStatus(next) {
  status = { ...status, ...next };
  statusListeners.forEach((f) => f(status));
}

function startWorker() {
  worker = new Worker(new URL("./py-worker.js", import.meta.url), { type: "module" });
  setStatus({ ready: false, text: "Starting Python…" });
  worker.onmessage = ({ data }) => {
    if (data.type === "status") return setStatus({ text: data.text });
    if (data.type === "ready") return setStatus({ ready: true, text: "" });
    if (data.type === "fatal") {
      runs.forEach((r) => r.done({ error: data.text }));
      runs.clear();
      return setStatus({ text: data.text });
    }
    const run = runs.get(data.id);
    if (!run) return;
    if (data.type === "done") { runs.delete(data.id); run.done(data.result); } else run.event(data);
  };
  worker.onerror = (e) => {
    console.error("Python worker failed", e.message ?? e);
    setStatus({ text: "Python couldn't start in this browser." });
    runs.forEach((r) => r.done({ error: "Python couldn't start in this browser." }));
    runs.clear();
    worker = null;
  };
}

function runPython(code, { event, done }) {
  if (!worker) startWorker();
  const id = nextId++;
  runs.set(id, { event, done });
  worker.postMessage({ type: "run", id, code });
  return id;
}

// Stopping a run ends the worker (Python can't be interrupted otherwise); the next run starts a fresh one.
function stopPython() {
  worker?.terminate();
  worker = null;
  runs.forEach((r) => r.done({ stopped: true }));
  runs.clear();
  setStatus({ ready: false, text: "" });
}

// ---------------------------------------------------------------------------
// The editor
// ---------------------------------------------------------------------------

let cmModules = null;
function loadCodeMirror() {
  cmModules ??= Promise.all(["codemirror__state", "codemirror__view", "codemirror__language", "codemirror__commands",
    "codemirror__autocomplete", "codemirror__search", "codemirror__lang-python", "lezer__highlight"]
    .map((m) => import(`${CM}${m}.js`)))
    .then(([state, view, language, commands, autocomplete, search, python, highlight]) =>
      ({ state, view, language, commands, autocomplete, search, python, highlight }));
  return cmModules;
}

function makeEditor(m, parent, doc, { onChange, onRun, label }) {
  const { EditorState } = m.state;
  const { EditorView, keymap, lineNumbers, highlightActiveLine, highlightActiveLineGutter, drawSelection } = m.view;
  const { defaultKeymap, history, historyKeymap, indentWithTab } = m.commands;
  const { bracketMatching, indentOnInput, syntaxHighlighting, indentUnit } = m.language;
  const { closeBrackets, closeBracketsKeymap, autocompletion, completionKeymap } = m.autocomplete;
  const { searchKeymap, highlightSelectionMatches } = m.search;
  const run = () => { onRun(); return true; };
  return new EditorView({
    parent,
    state: EditorState.create({
      doc,
      extensions: [
        lineNumbers(), highlightActiveLineGutter(), highlightActiveLine(), drawSelection(), history(),
        indentOnInput(), bracketMatching(), closeBrackets(), autocompletion(), highlightSelectionMatches(),
        indentUnit.of("    "), m.python.python(), syntaxHighlighting(m.highlight.classHighlighter),
        keymap.of([{ key: "Mod-Enter", run }, { key: "Shift-Enter", run }, ...closeBracketsKeymap, ...defaultKeymap,
          ...searchKeymap, ...historyKeymap, ...completionKeymap, indentWithTab]),
        EditorView.lineWrapping, // no sideways scrolling inside the editor
        EditorView.contentAttributes.of({ "aria-label": label }),
        EditorView.updateListener.of((u) => { if (u.docChanged) onChange(u.state.doc.toString()); }),
      ],
    }),
  });
}

function renderDisplay(kind, payload) {
  if (kind === "histogram") {
    const series = payload.series ?? [];
    return h("div", { class: "qp-ide-charts" }, series.map((counts, k) =>
      countsChart(counts, { title: payload.title || (payload.legend?.[k] ?? (series.length > 1 ? `Counts ${k + 1}` : "Counts")) })));
  }
  return h("pre", {}, JSON.stringify(payload));
}

function renderLatex(tex) {
  const el = h("div", { class: "qp-ide-latex", tabindex: "0" });
  try { window.katex.render(tex, el, { displayMode: true, throwOnError: false }); } catch { el.textContent = tex; }
  return el;
}

// A code panel for walkthrough step `step` (1-based) of `lessonId`. Returns {node, cleanup}.
export function codePanel({ lessonId, step }) {
  let view = null, cell = null, starter = "", runId = null, started = 0;
  const editorBox = h("div", { class: "qp-ide-editor" }, h("p", { class: "qp-ide-loading" }, "Loading the editor…"));
  const out = h("div", { class: "qp-ide-out", role: "log", "aria-live": "polite", "aria-label": "Output" });
  const statusLine = h("p", { class: "qp-ide-status", "aria-live": "polite" });
  const runBtn = button("▶ Run", () => run(), { primary: true, cls: "qp-btn-small" });
  const stopBtn = button("■ Stop", () => stop(), { cls: "qp-btn-small" });
  const resetBtn = button("Reset code", () => reset(), { cls: "qp-btn-small qp-ide-reset" });
  stopBtn.hidden = true;
  runBtn.title = "Run (Ctrl+Enter)";
  const placeholder = () => mount(out, h("p", { class: "qp-ide-hint" }, "Press Run (or Ctrl+Enter) to run this code. Change anything and run it again."));
  placeholder();

  let stdout = null; // the <pre> that printed text goes into
  const write = (text, cls) => {
    if (!stdout || stdout.dataset.kind !== cls) {
      stdout = h("pre", { class: `qp-ide-text ${cls}`, "data-kind": cls, tabindex: "0" });
      out.append(stdout);
    }
    stdout.textContent += text;
  };

  function setRunning(on) {
    runBtn.hidden = on;
    stopBtn.hidden = !on;
  }

  function run() {
    if (!view || runId !== null) return;
    mount(out);
    stdout = null;
    setRunning(true);
    started = performance.now();
    runId = runPython(view.state.doc.toString(), {
      event: (msg) => {
        if (msg.type === "stdout") write(msg.text, "qp-ide-stdout");
        else if (msg.type === "stderr") write(msg.text, "qp-ide-stderr");
        else if (msg.type === "display") { out.append(renderDisplay(msg.kind, msg.payload)); stdout = null; }
      },
      done: (result) => {
        runId = null;
        setRunning(false);
        if (result.stopped) out.append(h("p", { class: "qp-ide-hint" }, "Stopped."));
        else if (result.error) out.append(h("pre", { class: "qp-ide-text qp-ide-error", tabindex: "0" }, result.error));
        else if (result.latex) out.append(renderLatex(result.latex));
        else if (result.repr) out.append(h("pre", { class: "qp-ide-text qp-ide-stdout", tabindex: "0" }, result.repr));
        if (!out.childNodes.length) out.append(h("p", { class: "qp-ide-hint" }, "Done (nothing was printed). Use print() to see values."));
        if (!result.stopped) statusLine.textContent = `Ran in ${((performance.now() - started) / 1000).toFixed(1)} s.`;
      },
    });
  }

  function stop() {
    if (runId === null) return;
    stopPython();
  }

  function reset() {
    if (!view) return;
    view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: starter } });
    saveCode(`${lessonId}:${cell}`, null);
    placeholder();
  }

  const onStatus = (s) => {
    if (runId !== null || s.text) statusLine.textContent = s.text;
  };
  statusListeners.add(onStatus);

  const node = h("section", { class: "qp-ide", "aria-label": "Code editor" },
    h("div", { class: "qp-ide-bar" },
      h("span", { class: "qp-ide-title" }, "Python · Qiskit"),
      h("span", { class: "qp-ide-actions" }, resetBtn, stopBtn, runBtn)),
    editorBox,
    h("div", { class: "qp-ide-outhead" }, h("span", {}, "Output"), statusLine),
    out,
    h("p", { class: "qp-ide-note" },
      "Runs in your browser with Ancillia's built-in subset of Qiskit (same results as Qiskit, checked by tests). ",
      "Press Esc then Tab to leave the editor."));

  Promise.all([loadCodeMirror(), starterCode(lessonId, step)]).then(([m, s]) => {
    if (view === "closed") return; // the learner already left this step
    cell = s.cell;
    starter = s.code;
    const saved = savedCode()[`${lessonId}:${cell}`];
    mount(editorBox);
    view = makeEditor(m, editorBox, saved ?? starter, {
      label: `Python code for ${lessonId}, step ${step}`,
      onRun: run,
      onChange: (code) => saveCode(`${lessonId}:${cell}`, code === starter ? null : code),
    });
  }).catch((err) => {
    console.error(err);
    mount(editorBox, h("p", { class: "qp-ide-loading" }, "The code editor couldn't load."));
  });

  return {
    node,
    cleanup: () => {
      statusListeners.delete(onStatus);
      if (view && typeof view.destroy === "function") view.destroy();
      view = "closed";
      if (runId !== null) runs.delete(runId);
    },
  };
}
