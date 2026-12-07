// Walkthrough widgets, part B: teleportation, superdense coding, Deutsch-Jozsa, Grover, noise, VQE, QAOA and the
// repetition code (ui/walkthrough_widgets.py). See js/widgets/index.js for the contract.
// Qiskit's qubit 0 is the rightmost bit of every result string.

import { h, mount, md, mdInline, slider, radioGroup, button, uniqueId, circuitDiagram, codeBlock, escapeXml } from "../ui.js";
import { State, C, Rho, gateMatrix, minimize, bitstring, outcomes, byOutcome } from "../quantum.js";

// ---------------------------------------------------------------------------
// Small helpers
// ---------------------------------------------------------------------------

const f = (x, d) => (Math.abs(x) < 0.5 * 10 ** -d ? 0 : x).toFixed(d); // like Python's "{:.3f}", without "-0.000"
const signed = (x, d) => (x < 0 ? "-" : "+") + f(Math.abs(x), d);
const noBarriers = (ops) => ops.filter(([name]) => name !== "barrier");
const simulate = (n, ops) => new State(n).run(ops);

// "{:.3e}" the way Python prints it: 1.23e-05
function sci(x, d) {
  const [m, e] = x.toExponential(d).split("e");
  return `${m}e${e[0] === "-" ? "-" : "+"}${e.replace(/^[+-]/, "").padStart(2, "0")}`;
}

// A labelled dropdown without a blank choice. options: [{label, value}]; onChange(value).
function choice(label, options, selected, onChange) {
  const id = uniqueId("wb-select");
  const sel = h("select", { id }, options.map((o, k) => h("option", { value: k, selected: o.value === selected }, o.label)));
  sel.addEventListener("change", () => onChange(options[Number(sel.value)].value));
  return h("div", { class: "qp-field" }, h("label", { for: id }, mdInline(label)), sel);
}

function table(headers, rows) {
  return h("div", { class: "qp-wb-tablewrap" },
    h("table", { class: "qp-table" },
      h("thead", {}, h("tr", {}, headers.map((x) => h("th", { scope: "col" }, x)))),
      h("tbody", {}, rows.map((r) => h("tr", {}, r.map((c) => h("td", {}, c)))))));
}

// A line/marker plot as inline SVG. series: [{ys, kind: "line" | "dots", cls}] (x = 0, 1, 2, ...); vline/hline are
// optional dotted guide lines. `summary` is the text alternative.
function plot({ series, xmax, ymin = 0, ymax = 1, xlabel, ylabel, vline = null, hline = null, summary, title }) {
  const W = 480, H = 260, L = 66, R = 14, T = 12, B = 44;
  const sx = (x) => L + ((W - L - R) * x) / (xmax || 1);
  const sy = (y) => T + (H - T - B) * (1 - (y - ymin) / (ymax - ymin || 1));
  let svg = `<line class="qp-chart-axis" x1="${L}" x2="${W - R}" y1="${H - B}" y2="${H - B}"/><line class="qp-chart-axis" x1="${L}" x2="${L}" y1="${T}" y2="${H - B}"/>`;
  for (let k = 0; k <= 4; k++) {
    const v = ymin + ((ymax - ymin) * k) / 4;
    svg += `<line class="qp-wb-grid" x1="${L}" x2="${W - R}" y1="${sy(v)}" y2="${sy(v)}"/><text class="qp-chart-label qp-wb-ytick" x="${L - 6}" y="${sy(v) + 4}">${f(v, 2)}</text>`;
  }
  const step = Math.max(1, Math.ceil(xmax / 10));
  for (let x = 0; x <= xmax; x += step) svg += `<text class="qp-chart-label" x="${sx(x)}" y="${H - B + 16}">${x}</text>`;
  if (hline !== null) svg += `<line class="qp-wb-guide" x1="${L}" x2="${W - R}" y1="${sy(hline)}" y2="${sy(hline)}"/>`;
  if (vline !== null) svg += `<line class="qp-wb-guide" x1="${sx(vline)}" x2="${sx(vline)}" y1="${T}" y2="${H - B}"/>`;
  for (const s of series) {
    if (s.kind === "line") svg += `<polyline class="qp-wb-line ${s.cls}" points="${s.ys.map((y, k) => `${sx(k).toFixed(1)},${sy(y).toFixed(1)}`).join(" ")}"/>`;
    else svg += s.ys.map((y, k) => `<circle class="qp-wb-dot ${s.cls}" cx="${sx(k).toFixed(1)}" cy="${sy(y).toFixed(1)}" r="4.5"/>`).join("");
  }
  svg += `<text class="qp-chart-label" x="${(L + W - R) / 2}" y="${H - 6}">${escapeXml(xlabel)}</text>`;
  svg += `<text class="qp-chart-label qp-wb-ylabel" transform="translate(10 ${(T + H - B) / 2}) rotate(-90)">${escapeXml(ylabel)}</text>`;
  return h("figure", { class: "qp-chart qp-wb-plot" },
    title ? h("figcaption", {}, title) : null,
    h("div", { role: "img", "aria-label": summary, html: `<svg viewBox="0 0 ${W} ${H}" width="100%" preserveAspectRatio="xMidYMid meet">${svg}</svg>` }));
}

function legend(items) {
  return h("ul", { class: "qp-wb-legend" }, items.map(([cls, text]) => h("li", {}, h("span", { class: `qp-wb-swatch ${cls}`, "aria-hidden": "true" }), text)));
}

// A feedback-style banner built here so it can sit inside a re-rendered live region.
function banner(kind, icon, sr, markdown) {
  return h("div", { class: `qp-feedback qp-feedback-${kind}`, role: "status" },
    h("span", { class: "qp-feedback-icon", "aria-hidden": "true" }, icon),
    h("div", {}, h("span", { class: "qp-sr-only" }, sr), md(markdown, { cls: "qp-md qp-feedback-text" })));
}

// ---------------------------------------------------------------------------
// Teleportation
// ---------------------------------------------------------------------------

// Qubits: 0 = Q (Alice's state), 1 = A (Alice's half of the e-bit), 2 = B (Bob's half). Bob's classically
// controlled X and Z are written as controlled gates (deferred measurement): the same result.
function teleportationOps(theta, phi) {
  return [["ry", theta, 0], ["p", phi, 0], ["barrier"], ["h", 1], ["cx", 1, 2], ["barrier"],
    ["cx", 0, 1], ["h", 0], ["barrier"], ["cx", 1, 2], ["cz", 0, 2]];
}

const qubitState = (theta, phi) => [C.of(Math.cos(theta / 2)), C.scale(C.exp(phi), Math.sin(theta / 2))];

// Alice's outcome probabilities (keys "ab" = A then Q) and the fidelity of Bob's qubit with the input.
function teleportResults(theta, phi) {
  const final = simulate(3, teleportationOps(theta, phi));
  const probs = {};
  const rho = [[C.of(0), C.of(0)], [C.of(0), C.of(0)]]; // Bob's reduced state: trace out Q and A
  for (let k = 0; k < 4; k++) { // k = the (A, Q) bits; Bob is qubit 2, the top bit
    const bob = [final.amplitude(k), final.amplitude(k | 4)];
    probs[bitstring(k, 2)] = C.abs2(bob[0]) + C.abs2(bob[1]);
    for (const i of [0, 1]) for (const j of [0, 1]) rho[i][j] = C.add(rho[i][j], C.mul(bob[i], C.conj(bob[j])));
  }
  const psi = qubitState(theta, phi);
  let fidelity = 0;
  for (const i of [0, 1]) for (const j of [0, 1]) fidelity += C.mul(C.mul(C.conj(psi[i]), rho[i][j]), psi[j]).re;
  return { probs, fidelity };
}

const complexText = (z) => `${f(z.re, 3)}${signed(z.im, 3)}j`;

function teleport(el) {
  let theta = 1.1, phi = 0.7;
  const out = h("div", { "aria-live": "polite" });
  const update = () => {
    const psi = qubitState(theta, phi);
    const { probs, fidelity } = teleportResults(theta, phi);
    const corrections = { "00": "nothing", "01": "Z", "10": "X", "11": "X then Z" };
    mount(out,
      md(`Q starts in ${f(psi[0].re, 3)}|0⟩ + (${complexText(psi[1])})|1⟩.`),
      circuitDiagram(3, noBarriers(teleportationOps(theta, phi)), { measure: false, labels: ["Q", "A", "B"] }),
      table(["Alice's bits ab", "Probability", "Bob applies"], ["00", "01", "10", "11"].map((k) => [k, f(probs[k], 4), corrections[k]])),
      banner("success", "✔", "Correct: ", `Fidelity between Bob's qubit and the original state: **${f(fidelity, 6)}** (1 means identical).`));
  };
  el.append(h("div", { class: "qp-wb-two" },
    slider({ label: "θ (polar angle)", min: 0, max: Math.PI, step: 0.05, value: theta, format: (v) => f(v, 2), onInput: (v) => { theta = v; update(); } }),
    slider({ label: "φ (phase)", min: 0, max: 2 * Math.PI, step: 0.05, value: phi, format: (v) => f(v, 2), onInput: (v) => { phi = v; update(); } })), out);
  update();
}

// ---------------------------------------------------------------------------
// Superdense coding
// ---------------------------------------------------------------------------

// Qubits: 0 = A (Alice), 1 = B (Bob). The result string is "BA" = "cd".
function superdenseOps(c, d) {
  return [["h", 0], ["cx", 0, 1], ...(d ? [["z", 0]] : []), ...(c ? [["x", 0]] : []), ["cx", 0, 1], ["h", 0]];
}

function superdense(el) {
  let c = 0, d = 0;
  const out = h("div", { "aria-live": "polite" });
  const update = () => {
    const ops = superdenseOps(c, d);
    const probs = byOutcome(simulate(2, ops).probabilitiesDict()).filter(([, p]) => p > 1e-9);
    mount(out, circuitDiagram(2, ops, { measure: false, labels: ["A", "B"] }),
      md("Bob measures B then A and reads: " + probs.map(([k, p]) => `**${k}** with probability ${f(p, 4)}`).join(", ") + `. He sent for **${c}${d}**.`));
  };
  const bit = (legendText, set) => radioGroup({
    legend: legendText, options: [{ label: "0", value: 0 }, { label: "1", value: 1 }], value: 0, horizontal: true,
    onChange: (v) => { set(v); update(); },
  });
  el.append(h("div", { class: "qp-wb-two" }, bit("Bit c", (v) => { c = v; }), bit("Bit d", (v) => { d = v; })), out);
  update();
}

// ---------------------------------------------------------------------------
// Deutsch-Jozsa
// ---------------------------------------------------------------------------

const DJ_N = 3;
// label: [constant value or null, input bits XORed together for balanced functions]
const DJ_FUNCTIONS = {
  "Constant: f(x) = 0": [0, []],
  "Constant: f(x) = 1": [1, []],
  "Balanced: f(x) = x₀": [null, [0]],
  "Balanced: f(x) = x₁ ⊕ x₂": [null, [1, 2]],
  "Balanced: f(x) = x₀ ⊕ x₁ ⊕ x₂": [null, [0, 1, 2]],
};

function djTruthTable(label) {
  const [constant, bits] = DJ_FUNCTIONS[label];
  return outcomes(DJ_N).map((x) => [x, constant !== null ? constant : bits.reduce((s, b) => s + Number(x[DJ_N - 1 - b]), 0) % 2]);
}

// Inputs on qubits 0..n-1, the query gate's output qubit on qubit n (prepared in |->).
function djOps(label) {
  const [constant, bits] = DJ_FUNCTIONS[label];
  const hs = (n) => Array.from({ length: n }, (_, q) => ["h", q]);
  return [["x", DJ_N], ...hs(DJ_N + 1), ...(constant === 1 ? [["x", DJ_N]] : []), ...bits.map((b) => ["cx", b, DJ_N]), ...hs(DJ_N)];
}

function djProbabilityAllZero(label) {
  return simulate(DJ_N + 1, djOps(label)).probabilities().reduce((s, p, k) => s + ((k & (2 ** DJ_N - 1)) === 0 ? p : 0), 0);
}

function deutsch_jozsa(el) {
  const labels = Object.keys(DJ_FUNCTIONS);
  const out = h("div", { "aria-live": "polite" });
  const update = (label) => {
    const rows = djTruthTable(label);
    const ones = rows.reduce((s, [, v]) => s + v, 0);
    const p0 = djProbabilityAllZero(label);
    mount(out,
      h("p", { class: "qp-wb-caption" }, "Truth table: " + rows.map(([x, v]) => `f(${x}) = ${v}`).join(" · ") + `  → ${ones} ones and ${rows.length - ones} zeros`),
      circuitDiagram(DJ_N + 1, noBarriers(djOps(label)), { measure: false }),
      md(`Probability that every measured bit is 0: **${f(p0, 4)}** → the algorithm answers **${p0 > 0.999 ? "constant" : "balanced"}** after one query.`));
  };
  el.append(choice("Hidden function (n = 3)", labels.map((l) => ({ label: l, value: l })), labels[0], update), out);
  update(labels[0]);
}

// ---------------------------------------------------------------------------
// Grover
// ---------------------------------------------------------------------------

const groverTheory = (n, t) => Math.sin((2 * t + 1) * Math.asin(Math.sqrt(1 / 2 ** n))) ** 2;
const groverRecommended = (n) => Math.floor(Math.PI / (4 * Math.asin(Math.sqrt(1 / 2 ** n))));

// Success probability of the marked string after 0..maxT iterations (Qiskit order: marked[-1] is qubit 0).
function groverSuccess(n, marked, maxT) {
  const all = Array.from({ length: n }, (_, q) => q);
  const zeros = all.filter((q) => marked[n - 1 - q] === "0");
  const target = parseInt(marked, 2);
  const flipAllOnes = (s) => s.apply("mcz", all.slice(0, n - 1), n - 1); // phase -1 on |1...1>
  const each = (s, gate, qubits) => qubits.forEach((q) => s.apply(gate, q));
  const state = simulate(n, all.map((q) => ["h", q]));
  const out = [state.probabilities()[target]];
  for (let t = 1; t <= maxT; t++) {
    each(state, "x", zeros);
    flipAllOnes(state); // oracle: phase -1 on the marked string
    each(state, "x", zeros);
    each(state, "h", all);
    each(state, "x", all);
    flipAllOnes(state); // diffusion: reflect about the uniform superposition
    each(state, "x", all);
    each(state, "h", all);
    out.push(state.probabilities()[target]);
  }
  return out;
}

function grover(el) {
  let n = 3;
  const markedFor = {}, tFor = {}; // remembered per n, as in the Python widget
  const markedHolder = h("div"), tHolder = h("div"), view = h("div", { "aria-live": "polite" });
  const recommended = () => groverRecommended(n);
  const markedNow = () => markedFor[n] ?? outcomes(n).at(-1);
  const tNow = () => Math.min(tFor[n] ?? recommended(), 2 * recommended() + 2);

  const draw = () => {
    const rec = recommended(), maxT = 2 * rec + 2, t = tNow(), marked = markedNow();
    const sim = groverSuccess(n, marked, maxT);
    mount(view,
      plot({
        title: `N = ${2 ** n}, recommended t = ⌊π/(4θ)⌋ = ${rec}`, xmax: maxT, ymax: 1, xlabel: "Iterations t", ylabel: "Probability of the marked item", vline: t,
        series: [{ ys: sim.map((_, k) => groverTheory(n, k)), kind: "line", cls: "qp-wb-s1" }, { ys: sim, kind: "dots", cls: "qp-wb-s2" }],
        summary: `Probability of the marked item against Grover iterations, N = ${2 ** n}. ` + sim.map((p, k) => `t = ${k}: ${f(p, 3)}`).join(", "),
      }),
      legend([["qp-wb-s1", "sin²((2t+1)θ)"], ["qp-wb-s2", "Simulation"]]),
      md(`After **${t}** iteration(s), measuring gives **${marked}** with probability **${f(sim[t], 4)}** (each iteration makes one query).`));
  };
  // The marked-item menu and t slider depend on n, so they are rebuilt when n changes (not while t moves).
  const rebuild = () => {
    mount(markedHolder, choice("Marked item", outcomes(n).map((o) => ({ label: o, value: o })), markedNow(), (v) => { markedFor[n] = v; draw(); }));
    mount(tHolder, slider({ label: "Grover iterations t", min: 0, max: 2 * recommended() + 2, step: 1, value: tNow(), onInput: (v) => { tFor[n] = v; draw(); } }));
    draw();
  };
  el.append(
    h("div", { class: "qp-wb-two" },
      slider({ label: "Qubits n (N = 2ⁿ items)", min: 2, max: 5, step: 1, value: n, onInput: (v) => { n = v; rebuild(); } }), markedHolder),
    tHolder, view);
  rebuild();
}

// ---------------------------------------------------------------------------
// Density matrices and noise
// ---------------------------------------------------------------------------

const NOISE_STATES = {
  "|0⟩": [C.of(1), C.of(0)],
  "|1⟩": [C.of(0), C.of(1)],
  "|+⟩": [C.of(Math.SQRT1_2), C.of(Math.SQRT1_2)],
  "|−⟩": [C.of(Math.SQRT1_2), C.of(-Math.SQRT1_2)],
};

// With probability p apply the completely dephasing or completely depolarizing channel.
function applyNoise(rho, channel, p) {
  const zero = C.of(0);
  const half = C.of((rho[0][0].re + rho[1][1].re) / 2);
  const noisy = channel === "Dephasing" ? [[rho[0][0], zero], [zero, rho[1][1]]] : [[half, zero], [zero, half]];
  return Rho.mix(rho, noisy, p);
}

function noise(el) {
  let label = "|+⟩", channel = "Dephasing", p = 0.5;
  const out = h("div", { "aria-live": "polite" });
  const update = () => {
    const [alpha, beta] = NOISE_STATES[label];
    const m = applyNoise(Rho.fromState(alpha, beta), channel, p);
    const afterH = Rho.apply(m, gateMatrix("h"));
    const [x, y, z] = Rho.bloch(m);
    mount(out,
      md(`$$\\rho_{\\text{out}} = \\begin{pmatrix} ${f(m[0][0].re, 3)} & ${f(m[0][1].re, 3)}${signed(m[0][1].im, 3)}i \\\\ ${f(m[1][0].re, 3)}${signed(m[1][0].im, 3)}i & ${f(m[1][1].re, 3)} \\end{pmatrix}$$`, { cls: "qp-md qp-wb-math" }),
      md(`Purity Tr(ρ²) = **${f(Rho.purity(m), 3)}** · Bloch vector (${f(x, 2)}, ${f(y, 2)}, ${f(z, 2)}), length ${f(Math.hypot(x, y, z), 2)}  \nStandard-basis Pr(0) = **${f(m[0][0].re, 3)}** · after H (X basis) Pr(0) = **${f(afterH[0][0].re, 3)}**`));
  };
  el.append(h("div", { class: "qp-wb-three" },
    choice("Input state", Object.keys(NOISE_STATES).map((v) => ({ label: v, value: v })), label, (v) => { label = v; update(); }),
    choice("Channel", ["Dephasing", "Depolarizing"].map((v) => ({ label: v, value: v })), channel, (v) => { channel = v; update(); }),
    slider({ label: "Probability p", min: 0, max: 1, step: 0.05, value: p, format: (v) => f(v, 2), onInput: (v) => { p = v; update(); } })), out);
  update();
}

// ---------------------------------------------------------------------------
// VQE: H = ZZ + 0.5 XI + 0.5 IX (a toy example, not a molecule), ansatz real_amplitudes(2, reps=1)
// ---------------------------------------------------------------------------

function vqeEnergy(p) {
  const s = simulate(2, [["ry", p[0], 0], ["ry", p[1], 1], ["cx", 0, 1], ["ry", p[2], 0], ["ry", p[3], 1]]);
  return s.expectation("ZZ") + 0.5 * s.expectation("XI") + 0.5 * s.expectation("IX");
}

// Smallest eigenvalue of H, by Jacobi rotations on its 4x4 real symmetric matrix.
function vqeExactGroundEnergy() {
  const a = Array.from({ length: 4 }, (_, i) => Array.from({ length: 4 }, (_, j) => {
    if (i === j) return (i ^ (i >> 1)) & 1 ? -1 : 1; // ZZ
    return [1, 2].includes(i ^ j) ? 0.5 : 0; // X on one qubit
  }));
  for (let sweep = 0; sweep < 50; sweep++) {
    for (let p = 0; p < 3; p++) {
      for (let q = p + 1; q < 4; q++) {
        if (Math.abs(a[p][q]) < 1e-15) continue;
        const th = 0.5 * Math.atan2(2 * a[p][q], a[q][q] - a[p][p]);
        const c = Math.cos(th), s = Math.sin(th);
        for (let k = 0; k < 4; k++) { const x = a[k][p], y = a[k][q]; a[k][p] = c * x - s * y; a[k][q] = s * x + c * y; }
        for (let k = 0; k < 4; k++) { const x = a[p][k], y = a[q][k]; a[p][k] = c * x - s * y; a[q][k] = s * x + c * y; }
      }
    }
  }
  return Math.min(a[0][0], a[1][1], a[2][2], a[3][3]);
}

// Minimise <H> from all-ones parameters; the optimiser is restarted a few times so it settles at the minimum.
function runVqe() {
  const history = [];
  const cost = (p) => { const e = vqeEnergy(p); history.push(e); return e; };
  let best = minimize(cost, [1, 1, 1, 1], { maxiter: 300 });
  for (let r = 0; r < 4; r++) best = minimize(cost, best.x, { maxiter: 300, step: 0.2 });
  return { history, final: best.fun };
}

const VQE_CODE = `from qiskit.circuit.library import real_amplitudes
from qiskit.primitives import StatevectorEstimator
from qiskit.quantum_info import SparsePauliOp
from scipy.optimize import minimize
import numpy as np

H = SparsePauliOp.from_list([("ZZ", 1.0), ("XI", 0.5), ("IX", 0.5)])
ansatz = real_amplitudes(2, reps=1)
estimator = StatevectorEstimator()

def cost(params):
    return estimator.run([(ansatz, H, params)]).result()[0].data.evs

result = minimize(cost, np.ones(ansatz.num_parameters), method="COBYLA")`;

function vqe(el) {
  const out = h("div", { "aria-live": "polite" });
  const run = () => {
    const { history, final } = runVqe();
    const exact = vqeExactGroundEnergy();
    mount(out,
      plot({
        title: "VQE convergence", xmax: history.length - 1, ymin: Math.min(exact, ...history), ymax: Math.max(...history), hline: exact,
        xlabel: "Cost evaluations", ylabel: "Energy", series: [{ ys: history, kind: "line", cls: "qp-wb-s1" }],
        summary: `Energy at each of ${history.length} cost evaluations, falling from ${f(history[0], 3)} to ${f(final, 5)}; the exact ground energy is ${f(exact, 5)}.`,
      }),
      legend([["qp-wb-s1", "⟨H⟩ at each evaluation"], ["qp-wb-s3", "exact ground energy (dotted line)"]]),
      md(`VQE energy **${f(final, 5)}** · exact ground energy **${f(exact, 5)}** (smallest eigenvalue of H) · difference ${sci(final - exact, 2)}, never below the exact value, as the variational theorem requires.`));
  };
  el.append(codeBlock(VQE_CODE), h("div", { class: "qp-row" }, button("Run VQE", run, { primary: true })), out);
}

// ---------------------------------------------------------------------------
// QAOA: Max-Cut on a 4-cycle, one layer
// ---------------------------------------------------------------------------

const QAOA_EDGES = [[0, 1], [1, 2], [2, 3], [3, 0]];
const QAOA_NODES = 4;

// Edges crossing the partition (Qiskit order: bits[-1] is node 0).
const cutValue = (bits) => QAOA_EDGES.filter(([i, j]) => bits[QAOA_NODES - 1 - i] !== bits[QAOA_NODES - 1 - j]).length;

// H on every qubit, then exp(-i γ H_C) with H_C = ½ Σ Z_i Z_j (an RZZ(γ) per edge), then the RX(2β) mixer.
function qaoaState(gamma, beta) {
  const s = new State(QAOA_NODES);
  for (let q = 0; q < QAOA_NODES; q++) s.apply("h", q);
  for (const [i, j] of QAOA_EDGES) s.apply("rzz", gamma, i, j);
  for (let q = 0; q < QAOA_NODES; q++) s.apply("rx", 2 * beta, q);
  return s;
}

const qaoaExpectedCut = (gamma, beta) =>
  qaoaState(gamma, beta).probabilities().reduce((s, p, k) => s + p * cutValue(bitstring(k, QAOA_NODES)), 0);

// Maximise the expected cut over γ, β in [0, π] (the sliders' range).
function optimizeQaoa(start) {
  const clip = (x) => Math.min(Math.max(x, 0), Math.PI);
  const cost = (x) => -qaoaExpectedCut(clip(x[0]), clip(x[1]));
  let best = minimize(cost, start, { maxiter: 200, step: 0.3 });
  best = minimize(cost, best.x, { maxiter: 200, step: 0.1 });
  return best.x.map(clip);
}

function qaoa(el) {
  let gamma = 0.5, beta = 0.5;
  const out = h("div", { "aria-live": "polite" });
  const best = Math.max(...outcomes(QAOA_NODES).map(cutValue));
  const update = () => {
    const expected = qaoaExpectedCut(gamma, beta);
    const top = byOutcome(qaoaState(gamma, beta).probabilitiesDict()).sort((a, b) => b[1] - a[1]).slice(0, 6);
    mount(out,
      md(`Expected cut **${f(expected, 3)}** of a maximum **${best}** → approximation ratio **${f(expected / best, 3)}**`),
      table(["Bitstring (node 3 … node 0)", "Probability", "Cut value"], top.map(([k, v]) => [k, f(v, 3), cutValue(k)])));
  };
  const sg = slider({ label: "γ (cost angle)", min: 0, max: Math.PI, step: 0.01, value: gamma, format: (v) => f(v, 2), onInput: (v) => { gamma = v; update(); } });
  const sb = slider({ label: "β (mixer angle)", min: 0, max: Math.PI, step: 0.01, value: beta, format: (v) => f(v, 2), onInput: (v) => { beta = v; update(); } });
  const optimise = () => {
    [gamma, beta] = optimizeQaoa([gamma, beta]);
    for (const [s, v] of [[sg, gamma], [sb, beta]]) { s.input.value = v; s.input.dispatchEvent(new Event("input")); }
  };
  el.append(h("div", { class: "qp-wb-two" }, sg, sb), h("div", { class: "qp-row" }, button("Optimize γ and β", optimise)), out);
  update();
}

// ---------------------------------------------------------------------------
// Repetition code
// ---------------------------------------------------------------------------

const REPETITION_ERRORS = {
  "No error": null,
  "Bit flip (X) on qubit 0": ["x", 0],
  "Bit flip (X) on qubit 1": ["x", 1],
  "Bit flip (X) on qubit 2": ["x", 2],
  "Phase flip (Z) on qubit 1": ["z", 1],
};
// Syndrome string (ancilla 4 = parity of qubits 1,2; ancilla 3 = parity of qubits 0,1) -> qubit to flip.
const SYNDROME_CORRECTION = { "00": null, "01": 0, "11": 1, "10": 2 };

// Data qubits 0-2, ancillas 3 (parity of 0,1) and 4 (parity of 1,2).
function repetitionOps(theta, error) {
  return [["ry", theta, 0], ["cx", 0, 1], ["cx", 0, 2], ["barrier"], ...(error ? [[error[0], error[1]]] : []), ["barrier"],
    ["cx", 0, 3], ["cx", 1, 3], ["cx", 1, 4], ["cx", 2, 4]];
}

// X and Z errors leave the ancillas in a definite state, so the syndrome is read straight from the statevector
// (no sampling); then the correction and decoding are applied and qubit 0 is compared with the original.
function runRepetitionCode(theta, errorName) {
  const state = simulate(5, repetitionOps(theta, REPETITION_ERRORS[errorName]));
  const probs = state.probabilities();
  let likeliest = 0;
  probs.forEach((p, k) => { if (p > probs[likeliest] + 1e-12) likeliest = k; });
  const syndrome = bitstring(likeliest >> 3, 2); // "ancilla 4, ancilla 3"
  const fix = SYNDROME_CORRECTION[syndrome];
  if (fix !== null) state.apply("x", fix);
  state.apply("cx", 0, 2).apply("cx", 0, 1); // decode
  const rho = [[C.of(0), C.of(0)], [C.of(0), C.of(0)]]; // qubit 0, tracing out the rest
  for (let rest = 0; rest < 16; rest++) {
    const a = [state.amplitude(rest << 1), state.amplitude((rest << 1) | 1)];
    for (const i of [0, 1]) for (const j of [0, 1]) rho[i][j] = C.add(rho[i][j], C.mul(a[i], C.conj(a[j])));
  }
  const orig = [Math.cos(theta / 2), Math.sin(theta / 2)];
  let fidelity = 0;
  for (const i of [0, 1]) for (const j of [0, 1]) fidelity += orig[i] * orig[j] * rho[i][j].re;
  return { syndrome, fix, fidelity };
}

function repetition_code(el) {
  let theta = 1.2, error = "Bit flip (X) on qubit 1";
  const out = h("div", { "aria-live": "polite" });
  const update = () => {
    const { syndrome, fix, fidelity } = runRepetitionCode(theta, error);
    const action = fix === null ? "no correction" : `apply X to qubit ${fix}`;
    mount(out,
      circuitDiagram(5, noBarriers(repetitionOps(theta, REPETITION_ERRORS[error])), { measure: false }),
      md(`Syndrome **${syndrome}** → ${action}. Fidelity of the recovered logical qubit with the original: **${f(fidelity, 4)}**`),
      fidelity < 0.9999 ? banner("warning", "!", "Heads up: ", "The code didn't recover the state: the 3-bit repetition code can't detect phase flips.") : null);
  };
  el.append(h("div", { class: "qp-wb-two" },
    slider({ label: "Logical state angle θ: cos(θ/2)|0⟩ + sin(θ/2)|1⟩", min: 0, max: Math.PI, step: 0.05, value: theta, format: (v) => f(v, 2), onInput: (v) => { theta = v; update(); } }),
    choice("Error", Object.keys(REPETITION_ERRORS).map((v) => ({ label: v, value: v })), error, (v) => { error = v; update(); })), out);
  update();
}

export const WIDGETS = { teleport, superdense, deutsch_jozsa, grover, noise, vqe, qaoa, repetition_code };
