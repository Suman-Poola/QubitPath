// Shared building blocks: DOM helpers, Markdown + math, and the design system's components
// (ui/components.py in the Python app). Every page and widget builds its UI from these.

import { marked } from "../vendor/marked/marked.esm.js";
import { bitstring, byOutcome } from "./quantum.js";

// ---------------------------------------------------------------------------
// DOM
// ---------------------------------------------------------------------------

// h("div", {class: "qp-card", onclick: fn}, "text", childNode, [more, children])
export function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else if (k === "style" && typeof v === "object") Object.assign(el.style, v);
    else if (k === "html") el.innerHTML = v;
    else if (v === true) el.setAttribute(k, "");
    else el.setAttribute(k, v);
  }
  append(el, children);
  return el;
}

export function append(el, children) {
  for (const c of children.flat(Infinity)) {
    if (c === null || c === undefined || c === false) continue;
    el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return el;
}

// Replace everything inside `el`.
export function mount(el, ...children) {
  el.replaceChildren();
  return append(el, children);
}

let uid = 0;
export const uniqueId = (prefix = "qp") => `${prefix}-${++uid}`;

// ---------------------------------------------------------------------------
// Markdown with $math$ (lesson content is trusted, written by us)
// ---------------------------------------------------------------------------

marked.use({ breaks: false, gfm: true });

function renderMath(tex, display) {
  try {
    return window.katex.renderToString(tex, { displayMode: display, throwOnError: false, output: "htmlAndMathml" });
  } catch {
    return tex;
  }
}

// Markdown source -> HTML string. Math is pulled out first so Markdown can't mangle its underscores and stars.
export function mdToHtml(text, { inline = false } = {}) {
  const math = [];
  const stash = (tex, display) => `\u0000${math.push(renderMath(tex, display)) - 1}\u0000`;
  let src = String(text ?? "")
    .replace(/\$\$([\s\S]+?)\$\$/g, (_, tex) => stash(tex, true))
    .replace(/(^|[^\\$])\$([^\s$](?:[^$]*?[^\s\\$])?)\$/g, (_, pre, tex) => pre + stash(tex, false))
    .replace(/\\\$/g, "$");
  const html = inline ? marked.parseInline(src) : marked.parse(src);
  return html.replace(/\u0000(\d+)\u0000/g, (_, k) => math[Number(k)]);
}

// A <div> (or `tag`) holding rendered Markdown.
export function md(text, { tag = "div", inline = false, cls = "qp-md" } = {}) {
  return h(tag, { class: cls, html: mdToHtml(text, { inline }) });
}

export const mdInline = (text) => md(text, { tag: "span", inline: true });

// ---------------------------------------------------------------------------
// Formatting
// ---------------------------------------------------------------------------

// 0.5 -> "50%", 0.123 -> "12.3%" (as percent() in ui/walkthroughs.py)
export function pct(value) {
  return `${(100 * value).toFixed(1).replace(/\.0$/, "")}%`;
}

export const ket = (label) => `|${label}⟩`;

// ---------------------------------------------------------------------------
// Components
// ---------------------------------------------------------------------------

export function button(label, onClick, { primary = false, small = false, disabled = false, cls = "", ariaLabel } = {}) {
  return h("button", {
    type: "button",
    class: ["qp-btn", primary && "qp-btn-primary", small && "qp-btn-small", cls].filter(Boolean).join(" "),
    onclick: onClick,
    disabled,
    "aria-label": ariaLabel,
  }, label);
}

export function pill(text) {
  return h("span", { class: "qp-pill" }, text);
}

export function card({ title, text, icon, tags = [], meta, body } = {}) {
  return h("div", { class: "qp-card" },
    tags.length ? h("div", { class: "qp-card-tags" }, tags.map(pill)) : null,
    title ? h("h3", {}, icon ? h("span", { class: "qp-card-icon", "aria-hidden": "true" }, icon, " ") : null, title) : null,
    text ? h("p", {}, text) : null,
    meta ? h("p", { class: "qp-muted" }, meta) : null,
    body ?? null,
  );
}

// Tabs: [[label, panelNode], ...]. Arrow keys move between tabs (the ARIA tabs pattern). `onChange(label)` reports
// the learner's choice; `selected` picks the starting tab.
export function tabs(panels, { label = "Views", selected = panels[0]?.[0], onChange } = {}) {
  const ids = panels.map(() => uniqueId("tab"));
  const buttons = panels.map(([name], k) => h("button", {
    type: "button", role: "tab", class: "qp-tab", id: ids[k], "aria-controls": `${ids[k]}-panel`,
  }, name));
  const views = panels.map(([, node], k) => h("div", { role: "tabpanel", class: "qp-tabpanel", id: `${ids[k]}-panel`, "aria-labelledby": ids[k], tabindex: "0" }, node));
  const pick = (k, focus = false) => {
    buttons.forEach((b, j) => { b.setAttribute("aria-selected", String(j === k)); b.tabIndex = j === k ? 0 : -1; });
    views.forEach((v, j) => { v.hidden = j !== k; });
    if (focus) buttons[k].focus();
  };
  buttons.forEach((b, k) => {
    b.addEventListener("click", () => { pick(k); onChange?.(panels[k][0]); });
    b.addEventListener("keydown", (e) => {
      const to = { ArrowRight: k + 1, ArrowLeft: k - 1, Home: 0, End: buttons.length - 1 }[e.key];
      if (to === undefined) return;
      e.preventDefault();
      const next = (to + buttons.length) % buttons.length;
      pick(next, true);
      onChange?.(panels[next][0]);
    });
  });
  pick(Math.max(0, panels.findIndex(([name]) => name === selected)));
  return h("div", { class: "qp-tabset" }, panels.length > 1 ? h("div", { role: "tablist", "aria-label": label, class: "qp-tabs" }, buttons) : null, views);
}

export function pageHeader(title, subtitle = "") {
  return h("div", { class: "qp-pagehead" }, h("h1", {}, title), subtitle ? h("p", {}, subtitle) : null);
}

const FEEDBACK = {
  success: ["✔", "Correct"],
  error: ["↺", "Not quite"], // an "again" arrow: a wrong answer is a retry, not an alarm
  warning: ["!", "Heads up"],
  info: ["i", "Note"],
};

// A banner answering something the learner just did. `message` is Markdown (or a Node). Screen readers announce it.
export function feedback(kind, message, { title = "" } = {}) {
  const [icon, label] = FEEDBACK[kind];
  const body = message instanceof Node ? message : md(message, { cls: "qp-md qp-feedback-text" });
  return h("div", { class: `qp-feedback qp-feedback-${kind}`, role: "status" },
    h("span", { class: "qp-feedback-icon", "aria-hidden": "true" }, icon),
    h("div", {}, title ? h("b", {}, title, " ") : h("span", { class: "qp-sr-only" }, `${label}: `), body));
}

export function progressBar(fraction, label) {
  const p = Math.round(100 * Math.min(Math.max(fraction, 0), 1));
  return h("div", { class: "qp-progress", role: "progressbar", "aria-label": label, "aria-valuemin": 0, "aria-valuemax": 100, "aria-valuenow": p },
    h("span", { style: { width: `${p}%` } }));
}

export function progressRing(fraction, label, size = 72) {
  const f = Math.min(Math.max(fraction, 0), 1);
  const p = Math.round(100 * f);
  const radius = 15.5, stroke = 3.5, circ = 2 * Math.PI * radius;
  const fill = p ? `<circle class="qp-ring-fill" cx="20" cy="20" r="${radius}" stroke-width="${stroke}" stroke-dasharray="${(circ * f).toFixed(2)} ${circ.toFixed(2)}" transform="rotate(-90 20 20)"/>` : "";
  return h("div", { class: "qp-ring", role: "img", "aria-label": `${label}: ${p}%` },
    h("span", { "aria-hidden": "true", html: `<svg viewBox="0 0 40 40" width="${size}" height="${size}"><circle class="qp-ring-track" cx="20" cy="20" r="${radius}" stroke-width="${stroke}"/>${fill}<text x="20" y="20" class="qp-ring-text">${p}%</text></svg>` }),
    h("span", { class: "qp-ring-label" }, label));
}

// ---------------------------------------------------------------------------
// Form controls (labelled, keyboard-friendly)
// ---------------------------------------------------------------------------

// A group of radio buttons. options: plain values (each is its own label and value) or {label, value}. Labels are
// Markdown. onChange(value, index). Returns the <fieldset>; its .value / .index give the current choice.
export function radioGroup({ legend, options, onChange, value = null, horizontal = false, name = uniqueId("radio") }) {
  const opts = options.map((o) => (typeof o === "object" && o !== null && "label" in o ? o : { label: String(o), value: o }));
  const fs = h("fieldset", { class: `qp-radio${horizontal ? " qp-radio-row" : ""}` },
    legend ? h("legend", {}, md(legend, { tag: "span", inline: true })) : null);
  fs.value = value;
  fs.index = opts.findIndex((o) => o.value === value);
  opts.forEach((o, k) => {
    const input = h("input", { type: "radio", name, value: k, checked: o.value === value });
    input.addEventListener("change", () => {
      fs.value = o.value;
      fs.index = k;
      onChange?.(o.value, k);
    });
    // An answer that is only maths gets a spoken "Option A:" first, so it has a name before its maths is read.
    const mathOnly = !String(o.label).replace(/\$[^$]*\$/g, "").replace(/[\s.,;:()]/g, "");
    fs.append(h("label", { class: "qp-radio-option" }, input,
      mathOnly ? h("span", { class: "qp-sr-only" }, `Option ${String.fromCharCode(65 + k)}: `) : null, mdInline(o.label)));
  });
  return fs;
}

// A labelled range slider. format(value) -> text shown beside the label. onInput(value) fires as it moves.
export function slider({ label, min, max, step = 1, value, format = String, onInput }) {
  const id = uniqueId("slider");
  const out = h("output", { for: id, class: "qp-slider-value" }, format(value));
  const input = h("input", { type: "range", id, min, max, step, value });
  input.addEventListener("input", () => {
    const v = Number(input.value);
    out.textContent = format(v);
    onInput?.(v);
  });
  const wrap = h("div", { class: "qp-slider" }, h("label", { for: id }, mdInline(label), " ", out), input);
  wrap.input = input;
  return wrap;
}

// A labelled <select>. options: strings or {label, value}. A blank first choice shows `placeholder`.
export function select({ label, options, onChange, value = null, placeholder = "Choose…" }) {
  const id = uniqueId("select");
  const opts = options.map((o, k) => (typeof o === "object" && o !== null && "label" in o ? o : { label: String(o), value: o }));
  const sel = h("select", { id }, h("option", { value: "" }, placeholder),
    opts.map((o, k) => h("option", { value: k, selected: o.value === value }, o.label)));
  sel.addEventListener("change", () => onChange?.(sel.value === "" ? null : opts[Number(sel.value)].value));
  return h("div", { class: "qp-field" }, h("label", { for: id }, mdInline(label)), sel);
}

export function textInput({ label, value = "", placeholder = "", onInput, inputmode }) {
  const id = uniqueId("text");
  const input = h("input", { id, type: "text", value, placeholder, inputmode, autocomplete: "off" });
  input.addEventListener("input", () => onInput?.(input.value));
  const wrap = h("div", { class: "qp-field" }, h("label", { for: id }, mdInline(label)), input);
  wrap.input = input;
  return wrap;
}

// ---------------------------------------------------------------------------
// Multiple-choice question (a walkthrough "check" or activity "check" part)
// ---------------------------------------------------------------------------

export const NUDGE = "Not quite. Have another look and try a different answer.";
const WRONG_TRIES_BEFORE_ANSWER = 2;

// spec: {question, options, answer, why, feedback?, hints?}. onCorrect() fires once, when answered correctly.
// After two wrong tries the right answer is shown, with its explanation.
export function checkQuestion(spec, { onCorrect, onWrong } = {}) {
  let wrong = 0;
  let solved = false;
  const result = h("div", { class: "qp-check-result", "aria-live": "polite" });
  const group = radioGroup({
    legend: spec.question,
    options: spec.options,
    onChange: (_, k) => {
      if (solved) return;
      if (k === spec.answer) {
        solved = true;
        mount(result, feedback("success", `Correct! ${spec.why}`));
        onCorrect?.();
      } else {
        wrong += 1;
        onWrong?.(k);
        if (wrong >= WRONG_TRIES_BEFORE_ANSWER) {
          mount(result, feedback("info", `The answer is **${spec.options[spec.answer]}**. ${spec.why}`));
        } else {
          mount(result, feedback("error", hint(spec, k, wrong)));
        }
      }
    },
  });
  return h("div", { class: "qp-check" }, group, result);
}

function hint(spec, choice, wrongCount) {
  const per = spec.feedback;
  if (Array.isArray(per) && per[choice]) return per[choice];
  const hints = spec.hints || [];
  if (hints.length) return hints[Math.min(wrongCount, hints.length) - 1];
  return NUDGE;
}

// ---------------------------------------------------------------------------
// Charts (small SVGs, colors from the design tokens)
// ---------------------------------------------------------------------------

// Vertical bar chart. bars: [{label, value, color?}]. Each bar is labelled with its value. Screen readers get a
// text summary. Options: title, max (y-axis top), format(value) for the labels, height.
export function barChart(bars, { title = "", max = null, format = (v) => String(v), height = 220 } = {}) {
  const W = 480, H = height, top = 28, bottom = 34, left = 12, right = 12;
  const top_ = max ?? Math.max(1e-9, ...bars.map((b) => b.value));
  const slot = (W - left - right) / Math.max(bars.length, 1);
  const bw = Math.min(64, slot * 0.6);
  const plotH = H - top - bottom;
  const parts = bars.map((b, k) => {
    const x = left + slot * k + (slot - bw) / 2;
    const bh = top_ > 0 ? (plotH * b.value) / top_ : 0;
    const y = top + plotH - bh;
    const fill = b.color || "var(--qp-state0)";
    return `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.max(bh, 0).toFixed(1)}" rx="3" fill="${fill}"/>`
      + `<text class="qp-chart-value" x="${(x + bw / 2).toFixed(1)}" y="${(y - 6).toFixed(1)}">${escapeXml(format(b.value))}</text>`
      + `<text class="qp-chart-label" x="${(x + bw / 2).toFixed(1)}" y="${H - 12}">${escapeXml(b.label)}</text>`;
  }).join("");
  const summary = `${title ? `${title}: ` : ""}${bars.map((b) => `${b.label} ${format(b.value)}`).join(", ")}`;
  return h("figure", { class: "qp-chart" },
    title ? h("figcaption", {}, title) : null,
    h("div", { role: "img", "aria-label": summary,
      html: `<svg viewBox="0 0 ${W} ${H}" width="100%" preserveAspectRatio="xMidYMid meet"><line class="qp-chart-axis" x1="${left}" x2="${W - right}" y1="${top + plotH}" y2="${top + plotH}"/>${parts}</svg>` }));
}

// Counts from a run ({"00": 12, ...}) as a bar chart: outcomes in order, |0⟩-ish bars and |1⟩-ish bars colored.
export function countsChart(counts, { title = "Results" } = {}) {
  const bars = byOutcome(counts).map(([label, value]) => ({
    label, value, color: /^0+$/.test(label) ? "var(--qp-state0)" : /^1+$/.test(label) ? "var(--qp-state1)" : "var(--qp-brand-alt, var(--qp-primary))",
  }));
  return barChart(bars, { title });
}

export function escapeXml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

// ---------------------------------------------------------------------------
// Circuit diagrams (replaces Qiskit's text drawing)
// ---------------------------------------------------------------------------

const GATE_LABEL = { h: "H", x: "X", y: "Y", z: "Z", s: "S", sdg: "S†", t: "T", tdg: "T†", rx: "Rx", ry: "Ry", rz: "Rz", p: "P" };

// An SVG drawing of `ops` on `qubits` wires (qubit 0 on top, as in Qiskit). measure adds meters at the end.
// labels: optional wire names, e.g. ["q0", "q1"] (default) or kid-friendly ones.
export function circuitDiagram(qubits, ops, { measure = true, labels = null, caption = "" } = {}) {
  const colW = 56, rowH = 48, left = 44, pad = 16;
  const cols = ops.length + (measure ? 1 : 0);
  const W = left + Math.max(cols, 1) * colW + pad, H = qubits * rowH + 8;
  const y = (q) => 4 + rowH / 2 + q * rowH;
  const x = (c) => left + c * colW + colW / 2;
  let svg = "";
  for (let q = 0; q < qubits; q++) {
    svg += `<text class="qp-circ-label" x="4" y="${y(q) + 5}">${escapeXml(labels?.[q] ?? `q${q}`)}</text>`;
    svg += `<line class="qp-circ-wire" x1="${left - 6}" x2="${W - pad / 2}" y1="${y(q)}" y2="${y(q)}"/>`;
  }
  const box = (cx, cy, text) => `<rect class="qp-circ-gate" x="${cx - 17}" y="${cy - 17}" width="34" height="34" rx="6"/><text class="qp-circ-gate-text" x="${cx}" y="${cy + 6}">${escapeXml(text)}</text>`;
  const dot = (cx, cy) => `<circle class="qp-circ-dot" cx="${cx}" cy="${cy}" r="6"/>`;
  const describe = [];
  ops.forEach(([name, ...args], c) => {
    const cx = x(c);
    if (name === "cx" || name === "cz" || name === "cy") {
      const [ctl, tgt] = args;
      svg += `<line class="qp-circ-link" x1="${cx}" x2="${cx}" y1="${y(ctl)}" y2="${y(tgt)}"/>` + dot(cx, y(ctl));
      svg += name === "cx"
        ? `<circle class="qp-circ-target" cx="${cx}" cy="${y(tgt)}" r="13"/><line class="qp-circ-plus" x1="${cx - 13}" x2="${cx + 13}" y1="${y(tgt)}" y2="${y(tgt)}"/><line class="qp-circ-plus" x1="${cx}" x2="${cx}" y1="${y(tgt) - 13}" y2="${y(tgt) + 13}"/>`
        : name === "cz" ? dot(cx, y(tgt)) : box(cx, y(tgt), "Y");
      describe.push(`${name.toUpperCase()} from q${ctl} to q${tgt}`);
    } else if (name === "swap") {
      const [a, b] = args;
      const cross = (cy) => `<path class="qp-circ-link" d="M${cx - 8} ${cy - 8}L${cx + 8} ${cy + 8}M${cx + 8} ${cy - 8}L${cx - 8} ${cy + 8}"/>`;
      svg += `<line class="qp-circ-link" x1="${cx}" x2="${cx}" y1="${y(a)}" y2="${y(b)}"/>` + cross(y(a)) + cross(y(b));
      describe.push(`SWAP q${a} and q${b}`);
    } else if (["rx", "ry", "rz", "p"].includes(name)) {
      svg += box(cx, y(args[1]), GATE_LABEL[name]);
      describe.push(`${GATE_LABEL[name]} on q${args[1]}`);
    } else {
      svg += box(cx, y(args[0]), GATE_LABEL[name] ?? name.toUpperCase());
      describe.push(`${GATE_LABEL[name] ?? name.toUpperCase()} on q${args[0]}`);
    }
  });
  if (measure) {
    const cx = x(ops.length);
    for (let q = 0; q < qubits; q++) {
      svg += `<rect class="qp-circ-meter" x="${cx - 17}" y="${y(q) - 17}" width="34" height="34" rx="6"/><path class="qp-circ-meter-arc" d="M${cx - 10} ${y(q) + 6}A11 11 0 0 1 ${cx + 10} ${y(q) + 6}"/><line class="qp-circ-meter-arc" x1="${cx}" y1="${y(q) + 6}" x2="${cx + 8}" y2="${y(q) - 9}"/>`;
    }
    describe.push("then measure");
  }
  const label = `Circuit on ${qubits} qubit${qubits > 1 ? "s" : ""}: ${describe.join(", ") || "no gates"}`;
  return h("figure", { class: "qp-circuit" },
    h("div", { role: "img", "aria-label": label, html: `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}">${svg}</svg>` }),
    caption ? h("figcaption", {}, caption) : null);
}

// The Qiskit program for a circuit (shown to Erudite learners as code).
export function circuitCode(qubits, ops, shots) {
  return [
    "from qiskit import QuantumCircuit",
    "from qiskit.primitives import StatevectorSampler",
    "",
    `qc = QuantumCircuit(${qubits})`,
    ...ops.map(([name, ...t]) => `qc.${name}(${t.join(", ")})`),
    "qc.measure_all()",
    "",
    `result = StatevectorSampler().run([qc], shots=${shots}).result()`,
    "print(result[0].data.meas.get_counts())",
  ].join("\n");
}

// Focusable, so a keyboard can scroll a block wider than the screen.
export function codeBlock(code) {
  return h("pre", { class: "qp-code", tabindex: "0" }, h("code", {}, code));
}

// "|00⟩" style labels for every basis state of n qubits.
export const basisLabels = (n) => Array.from({ length: 1 << n }, (_, k) => ket(bitstring(k, n)));
