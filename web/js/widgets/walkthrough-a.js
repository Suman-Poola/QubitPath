// Widgets for the lesson player. See js/widgets/index.js for the contract.
// Ported from ui/walkthrough_widgets.py (the first group: bits, shots, state vectors, entanglement).

import { h, md, button, slider, radioGroup, barChart, codeBlock, feedback, uniqueId, pct } from "../ui.js";
import { State, C, sampleCounts, bitstring, outcomes } from "../quantum.js";

const f4 = (x) => x.toFixed(4);
const signed4 = (x) => `${x < 0 || Object.is(x, -0) ? "-" : "+"}${Math.abs(x).toFixed(4)}`;
// Python-style complex formatting: 0.5774+0.5774j
const cplx = (z) => `${f4(z.re)}${signed4(z.im)}j`;
const live = () => h("div", { class: "qp-wa-result", "aria-live": "polite" });
const setMd = (el, text) => { el.replaceChildren(md(text)); };

// ---------------------------------------------------------------------------
// Elementary
// ---------------------------------------------------------------------------

function bitSwitches(el, spec) {
  const n = spec.switches;
  const on = Array(n).fill(false);
  const result = live();
  const bulbs = [];
  const row = h("div", { class: "qp-wa-switches" });
  for (let i = 0; i < n; i++) {
    const box = h("input", { type: "checkbox", id: uniqueId("wa-sw") });
    const bulb = h("div", { class: "qp-wa-bulb", "aria-hidden": "true" });
    bulbs.push(bulb);
    box.addEventListener("change", () => { on[i] = box.checked; update(); });
    row.append(h("div", { class: "qp-wa-switch" }, h("label", { class: "qp-wa-toggle", for: box.id }, box, `Switch ${i + 1}`), bulb));
  }
  function update() {
    on.forEach((v, i) => { bulbs[i].textContent = `${v ? "\u{1F4A1}" : "⚫"} ${v ? 1 : 0}`; });
    const pattern = on.map((v) => (v ? "1" : "0")).join("");
    if (n === 1) {
      setMd(result, `The switch is **${pattern === "1" ? "on" : "off"}**, so the bit is **${pattern}**.`);
      return;
    }
    const all = outcomes(n);
    setMd(result, `Your pattern is **${pattern}**. As a binary number that's **${parseInt(pattern, 2)}**.\n\n`
      + `With ${n} switches there are **${all.length}** patterns: `
      + all.map((p) => (p === pattern ? `**\`${p}\`**` : `\`${p}\``)).join(" "));
  }
  update();
  el.append(row, result);
}

// ---------------------------------------------------------------------------
// Shots and single-qubit rotations
// ---------------------------------------------------------------------------

// Fraction of 1s in each of `runs` independent runs of the given 1-qubit circuit.
function onesFraction(ops, shots, runs) {
  return Array.from({ length: runs }, () => sampleCounts(1, ops, shots)["1"] / shots);
}

function shotSpread(el) {
  const out = live();
  const run = button("Run the H-gate circuit 5 times with 10 shots and 5 times with 1000 shots", () => {
    const small = onesFraction([["h", 0]], 10, 5);
    const big = onesFraction([["h", 0]], 1000, 5);
    const spread = (xs) => Math.max(...xs) - Math.min(...xs);
    const rows = small.map((s, i) => h("tr", {}, h("td", { class: "qp-num" }, i + 1), h("td", { class: "qp-num" }, pct(s)), h("td", { class: "qp-num" }, pct(big[i]))));
    out.replaceChildren(
      h("div", { class: "qp-wa-scroll" }, h("table", { class: "qp-table" },
        h("thead", {}, h("tr", {}, h("th", { class: "qp-num" }, "Run"), h("th", { class: "qp-num" }, "% of 1s with 10 shots"), h("th", { class: "qp-num" }, "% of 1s with 1000 shots"))),
        h("tbody", {}, rows))),
      md(`Spread (highest − lowest): **${pct(spread(small))}** with 10 shots vs. **${pct(spread(big))}** with 1000 shots. Theory: 50%.`));
  }, { primary: true });
  el.append(run, out);
}

function rySlider(el) {
  let degrees = 60;
  let measured = null; // {degrees, fraction}
  const theta = () => (degrees * Math.PI) / 180;
  const predicted = () => Math.sin(theta() / 2) ** 2;
  const info = live();
  const code = h("div");
  const result = live();
  function update() {
    setMd(info, `θ = ${degrees}° = ${theta().toFixed(3)} rad → predicted chance of 1 = sin²(θ/2) = **${pct(predicted())}**`);
    code.replaceChildren(codeBlock(`qc = QuantumCircuit(1)\nqc.ry(${theta().toFixed(4)}, 0)\nqc.measure_all()`));
    if (measured && measured.degrees === degrees) setMd(result, `Measured: **${pct(measured.fraction)}** of shots were 1 (predicted ${pct(predicted())}).`);
    else result.replaceChildren();
  }
  const s = slider({ label: "Angle θ (degrees)", min: 0, max: 180, step: 5, value: degrees, onInput: (v) => { degrees = v; update(); } });
  const run = button("Run 1000 shots", () => {
    measured = { degrees, fraction: sampleCounts(1, [["ry", theta(), 0]], 1000)["1"] / 1000 };
    update();
  }, { primary: true });
  update();
  el.append(s, info, code, run, result);
}

// ---------------------------------------------------------------------------
// State vectors
// ---------------------------------------------------------------------------

// The three vectors from the course's Qiskit lesson (u, v, w), with the code that builds them.
const COURSE_VECTORS = [
  { label: "u = [1/sqrt(2), 1/sqrt(2)]", amps: [C.of(Math.SQRT1_2), C.of(Math.SQRT1_2)] },
  { label: "v = [(1 + 2.0j) / 3, -2 / 3]", amps: [C.of(1 / 3, 2 / 3), C.of(-2 / 3)] },
  { label: "w = [1 / 3, 2 / 3]", amps: [C.of(1 / 3), C.of(2 / 3)] },
];

function statevectorCheck(el) {
  const out = h("div", { "aria-live": "polite" });
  const code = h("div");
  function show(v) {
    const [name, expr] = v.label.split(" = ");
    code.replaceChildren(codeBlock(`from qiskit.quantum_info import Statevector\nfrom numpy import sqrt\n\n${name} = Statevector(${expr})\n${name}.is_valid()`));
    const normSq = v.amps.reduce((s, a) => s + C.abs2(a), 0);
    if (Math.abs(normSq - 1) < 1e-8) {
      out.replaceChildren(feedback("success", `\`is_valid()\` → **True** (sum of |entries|² = ${f4(normSq)}). Measurement probabilities: 0 → ${f4(C.abs2(v.amps[0]))}, 1 → ${f4(C.abs2(v.amps[1]))}.`));
    } else {
      out.replaceChildren(feedback("error", `\`is_valid()\` → **False**: the sum of |entries|² is ${f4(normSq)}, not 1.`));
    }
  }
  const group = radioGroup({ legend: "Vector", options: COURSE_VECTORS.map((v, k) => ({ label: `\`${v.label}\``, value: k })), value: 0, onChange: (k) => show(COURSE_VECTORS[k]) });
  show(COURSE_VECTORS[0]);
  el.append(group, code, out);
}

function normalize(el) {
  const labels = ["Re α", "Im α", "Re β", "Im β"];
  const values = [1, 0, 1, 1];
  const out = live();
  function update() {
    const alpha = C.of(values[0], values[1]);
    const beta = C.of(values[2], values[3]);
    const total = C.abs2(alpha) + C.abs2(beta);
    if (Math.sqrt(total) < 1e-12) {
      out.replaceChildren(feedback("warning", "At least one amplitude must be nonzero."));
      return;
    }
    const norm = Math.sqrt(total);
    const a = C.scale(alpha, 1 / norm), b = C.scale(beta, 1 / norm);
    const p0 = C.abs2(a), p1 = C.abs2(b);
    setMd(out, `|α|² + |β|² before normalizing = **${f4(total)}**. Normalized: α = ${cplx(a)}, β = ${cplx(b)} (\`Statevector.is_valid()\` → True).  \n`
      + `Pr(0) = |α|² = **${f4(p0)}**, Pr(1) = |β|² = **${f4(p1)}**, sum = ${f4(p0 + p1)}.`);
  }
  const fields = labels.map((label, i) => {
    const id = uniqueId("wa-num");
    const input = h("input", { id, type: "number", step: 0.5, value: values[i] });
    input.addEventListener("input", () => { values[i] = Number(input.value) || 0; update(); });
    return h("div", { class: "qp-field" }, h("label", { for: id }, label), input);
  });
  update();
  el.append(h("div", { class: "qp-wa-fields" }, fields), out);
}

function statevectorView(el) {
  el.append(codeBlock("from qiskit.quantum_info import Statevector\n\nstate = Statevector.from_instruction(qc)\nprint(state.probabilities_dict())"));
  const state = new State(2).run([["h", 0], ["cx", 0, 1]]);
  const amps = state.amplitudes();
  const probs = state.probabilities();
  const rows = outcomes(2).map((o, k) => h("tr", {}, h("td", {}, `|${o}⟩`), h("td", { class: "qp-num" }, signed4(amps[k].re)), h("td", { class: "qp-num" }, f4(probs[k]))));
  el.append(h("div", { class: "qp-wa-scroll" }, h("table", { class: "qp-table" },
    h("thead", {}, h("tr", {}, h("th", {}, "Basis state"), h("th", { class: "qp-num" }, "Amplitude"), h("th", { class: "qp-num" }, "Probability"))),
    h("tbody", {}, rows))));
}

// ---------------------------------------------------------------------------
// Multiple qubits and entanglement
// ---------------------------------------------------------------------------

function basisStates(el) {
  const out = live();
  const codeWrap = h("div");
  function update(n) {
    const states = outcomes(n);
    setMd(out, `**2^${n} = ${states.length}** classical states / state-vector entries:`);
    codeWrap.replaceChildren(codeBlock(states.join(" ")));
  }
  el.append(slider({ label: "Number of qubits n", min: 1, max: 6, value: 3, onInput: update }), out, codeWrap);
  update(3);
}

// Single-qubit states |0>, |1>, |+>, |-> as real amplitude pairs.
const R = Math.SQRT1_2;
const SINGLE = { "0": [1, 0], "1": [0, 1], "+": [R, R], "-": [R, -R] };
// Gates that prepare each one from |0> (to cross-check the hand-made tensor product).
const PREP = { "0": [], "1": ["x"], "+": ["h"], "-": ["x", "h"] };

function tensorProduct(el) {
  let left = "0", right = "+";
  const out = live();
  const code = h("div");
  const pick = (label, value, onChange) => {
    const id = uniqueId("wa-sel");
    const sel = h("select", { id }, Object.keys(SINGLE).map((s) => h("option", { value: s, selected: s === value }, `|${s}⟩`)));
    sel.addEventListener("change", () => onChange(sel.value));
    return h("div", { class: "qp-field" }, h("label", { for: id }, label), sel);
  };
  function update() {
    code.replaceChildren(codeBlock(`Statevector.from_label("${left}").tensor(Statevector.from_label("${right}"))`));
    const product = [0, 1, 2, 3].map((i) => SINGLE[left][i >> 1] * SINGLE[right][i & 1]);
    // Compare with the same two qubits prepared by gates (left on qubit 1, right on qubit 0).
    const s = new State(2);
    for (const g of PREP[left]) s.apply(g, 1);
    for (const g of PREP[right]) s.apply(g, 0);
    const direct = s.amplitudes();
    const same = product.every((x, i) => Math.abs(x - direct[i].re) < 1e-9);
    const terms = product.map((x, i) => (Math.abs(x) > 1e-12 ? `(${signed4(x)})|${bitstring(i, 2)}⟩` : null)).filter(Boolean);
    setMd(out, `Result: ${terms.join(" ")}  \nSame as \`Statevector.from_label("${left}${right}")\`: **${same ? "True" : "False"}**`);
  }
  update();
  el.append(h("div", { class: "qp-wa-fields" },
    pick("Left factor (qubit 1)", left, (v) => { left = v; update(); }),
    pick("Right factor (qubit 0)", right, (v) => { right = v; update(); })), code, out);
}

// Exact outcome probabilities for |phi+> and for the classical 50/50 mixture of 00 and 11.
function correlationProbabilities(hadamardFirst) {
  const hh = hadamardFirst ? [["h", 0], ["h", 1]] : [];
  const entangled = new State(2).run([["h", 0], ["cx", 0, 1], ...hh]).probabilities();
  const p00 = new State(2).run(hh).probabilities();
  const p11 = new State(2).run([["x", 0], ["x", 1], ...hh]).probabilities();
  const classical = p00.map((p, k) => 0.5 * p + 0.5 * p11[k]);
  return { entangled, classical };
}

function correlationVsEntanglement(el) {
  const chart = h("div", { "aria-live": "polite" });
  function update(after) {
    const { entangled, classical } = correlationProbabilities(after);
    const keys = outcomes(2);
    const series = (title, probs, color) => barChart(keys.map((k, i) => ({ label: k, value: probs[i], color })),
      { title, max: 1, format: (v) => v.toFixed(2), height: 200 });
    chart.replaceChildren(h("p", { class: "qp-wa-caption" }, "Exact outcome probabilities"),
      h("div", { class: "qp-wa-charts" },
        series("Entangled |φ⁺⟩", entangled, "var(--qp-state0)"),
        series("Classical 00-or-11 pair", classical, "var(--qp-state1)")));
  }
  const group = radioGroup({ legend: "Measure", horizontal: true, value: false, onChange: update,
    options: [{ label: "Directly (standard basis)", value: false }, { label: "After a Hadamard on both qubits", value: true }] });
  update(false);
  el.append(group, chart);
}

export const WIDGETS = {
  bit_switches: bitSwitches,
  shot_spread: shotSpread,
  ry_slider: rySlider,
  statevector_check: statevectorCheck,
  normalize,
  statevector_view: statevectorView,
  basis_states: basisStates,
  tensor_product: tensorProduct,
  correlation_vs_entanglement: correlationVsEntanglement,
};
