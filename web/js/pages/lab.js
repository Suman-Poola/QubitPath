// Quantum Lab (#/lab): Magic Coin Machine (Elementary), Circuit Playground (Proficient), Quantum Lab (Erudite)
// (app.py "Quantum Lab" page and ui/lab.py).

import { XP } from "../../data/content.js";
import { h, mount, md, pageHeader, button, feedback, slider, circuitDiagram, countsChart, uniqueId } from "../ui.js";
import { runCircuit, sampleCounts, bitstring } from "../quantum.js";
import * as store from "../state.js";

const PREDICTIONS = ["Mostly 0", "Mostly 1", "Balanced outcomes", "Only correlated all-zero/all-one outcomes"];
const BALANCED_HELP = "Balanced means each outcome comes up between 40% and 60% of the time.";
const BALANCED_BAND = 0.10;
const SHOTS = [100, 256, 512, 1024, 2048, 4096];

const ry1 = (theta) => Math.sin(theta / 2) ** 2; // P(1) after RY(theta) on |0>

// The prediction that matches an experiment's ideal outcome pattern (ui/lab.py expected_prediction).
function expectedPrediction(experiment, theta) {
  if (experiment === "Quantum coin (H gate)") return "Balanced outcomes";
  if (experiment === "Bell entanglement" || experiment === "Three-qubit GHZ") return "Only correlated all-zero/all-one outcomes";
  const p1 = ry1(theta);
  if (Math.abs(p1 - 0.5) <= BALANCED_BAND + 1e-9) return "Balanced outcomes";
  return p1 > 0.5 ? "Mostly 1" : "Mostly 0";
}

// [qubits, ops, expectation] for an experiment (app.py make_circuit).
function makeCircuit(experiment, theta) {
  if (experiment === "Quantum coin (H gate)") return [1, [["h", 0]], "0 and 1 should be approximately balanced."];
  if (experiment === "Bell entanglement") return [2, [["h", 0], ["cx", 0, 1]], "Only 00 and 11 should appear in the ideal simulator."];
  if (experiment === "Three-qubit GHZ") return [3, [["h", 0], ["cx", 0, 1], ["cx", 1, 2]], "Only 000 and 111 should appear in the ideal simulator."];
  return [1, [["ry", theta, 0]], "The probability of 1 is sin²(theta/2)."];
}

// A labelled <select> with no blank choice. options: strings or {label, value}.
function choice(label, options, value, onChange, help = "") {
  const id = uniqueId("lab-select");
  const opts = options.map((o) => (typeof o === "object" ? o : { label: String(o), value: o }));
  const sel = h("select", { id, "aria-describedby": help ? `${id}-help` : null },
    opts.map((o, k) => h("option", { value: k, selected: o.value === value }, o.label)));
  sel.addEventListener("change", () => onChange(opts[Number(sel.value)].value));
  return h("div", { class: "qp-field" }, h("label", { for: id }, label),
    sel, help ? h("small", { id: `${id}-help`, class: "qp-muted" }, help) : null);
}

function metric(label, value) {
  return h("div", { class: "qp-lab-metric" }, h("span", { class: "qp-muted" }, label), h("b", {}, String(value)));
}

function table(headers, rows) {
  return h("div", { class: "qp-lab-scroll" }, h("table", { class: "qp-table" },
    h("thead", {}, h("tr", {}, headers.map((t, i) => h("th", { class: i ? "qp-num" : "" }, t)))),
    h("tbody", {}, rows.map((r) => h("tr", {}, r.map((c, i) => h("td", { class: i ? "qp-num" : "" }, c)))))));
}

// ---- Elementary: the Magic Coin Machine ----

function coinMachine(root, level) {
  const out = h("div", { "aria-live": "polite" });
  const spin = () => {
    const counts = sampleCounts(1, [["h", 0]], 20);
    const heads = counts["0"], tails = counts["1"];
    store.awardOnce("coin_spin", XP.coin);
    mount(out,
      h("div", { class: "qp-lab-metrics" }, metric("🙂 Heads (0)", heads), metric("🙃 Tails (1)", tails)),
      feedback("success", "About half heads, about half tails — that’s superposition! "
        + "Spin again and the exact numbers will wiggle a little, just like flipping a real coin."));
  };
  mount(root, h("div", {},
    pageHeader("The Magic Coin Machine", "Flip a quantum coin and see how many times it lands on each side."),
    h("div", { class: "qp-card qp-dotgrid qp-lab-coin" },
      h("p", { class: "qp-lab-emoji", "aria-hidden": "true" }, "🪙"),
      md("This is the same trick from **The Magic Spinning Coin** lesson: while it's “spinning,” it's a mix of heads and tails. "
        + "Press the button to spin it 20 times and see what happens!")),
    h("p", {}, button("Spin the Magic Coin! 🪙", spin, { primary: true, cls: "qp-lab-block" })),
    out));
}

// ---- Proficient and Erudite: experiments ----

function experimentLab(root, level) {
  const erudite = level === "Erudite";
  const options = erudite
    ? ["Quantum coin (H gate)", "Bell entanglement", "Three-qubit GHZ", "Custom Ry rotation"]
    : ["Quantum coin (H gate)", "Bell entanglement"];
  let experiment = options[0], theta = Math.PI / 2, shots = 1024, prediction = PREDICTIONS[0];

  const thetaBox = h("div");
  const circuitBox = h("div");
  const results = h("div", { "aria-live": "polite" });

  const drawControls = () => {
    mount(thetaBox, experiment === "Custom Ry rotation"
      ? slider({ label: "Rotation angle θ", min: 0, max: +(2 * Math.PI).toFixed(2), step: 0.05, value: theta,
        format: (v) => v.toFixed(2), onInput: (v) => { theta = v; drawCircuit(); } })
      : null);
  };
  const drawCircuit = () => {
    const [qubits, ops] = makeCircuit(experiment, theta);
    mount(circuitBox, circuitDiagram(qubits, ops, { measure: false }));
    mount(results); // the old run no longer matches the settings
  };

  const run = () => {
    const [qubits, ops, expectation] = makeCircuit(experiment, theta);
    const counts = sampleCounts(qubits, ops, shots);
    const state = runCircuit(qubits, ops);
    const probs = state.probabilities();
    const amps = state.amplitudes();
    const side = erudite
      ? [h("h3", {}, "Statevector amplitudes"),
        table(["basis", "real", "imag", "probability"], amps.map((a, k) =>
          [bitstring(k, qubits), a.re.toFixed(4), a.im.toFixed(4), probs[k].toFixed(4)]))]
      : [h("h3", {}, "Outcome probabilities"),
        table(["basis", "probability"], probs.map((p, k) => [bitstring(k, qubits), `${(100 * p).toFixed(0)}%`]))];

    let verdict;
    if (prediction === expectedPrediction(experiment, theta)) {
      const gained = store.awardOnce(`lab:${experiment}`, XP.lab);
      verdict = feedback("success", "Your prediction matched the ideal pattern." + (gained ? ` +${gained} XP` : ""));
    } else {
      const at = experiment === "Custom Ry rotation" ? ` At θ = ${theta.toFixed(2)}, that's ${(100 * ry1(theta)).toFixed(0)}%.` : "";
      verdict = feedback("warning", `Compare your prediction with this expectation: ${expectation}${at}`);
    }
    mount(results,
      h("div", { class: "qp-lab-results" },
        countsChart(counts, { title: "Sampled measurement counts" }),
        h("div", {}, side, feedback("info", expectation))),
      h("div", { class: "qp-lab-out" }, verdict));
  };

  const controls = h("div", {},
    choice("Experiment", options, experiment, (v) => { experiment = v; drawControls(); drawCircuit(); }),
    thetaBox,
    choice("Measurement shots", SHOTS, shots, (v) => { shots = v; }),
    choice("Predict the dominant ideal outcome pattern", PREDICTIONS, prediction, (v) => { prediction = v; }, BALANCED_HELP),
    button("Run quantum experiment", run, { primary: true, cls: "qp-lab-block" }),
    h("p", { class: "qp-muted" }, "The simulator is ideal and does not include hardware noise."));
  drawControls();
  drawCircuit();

  mount(root, h("div", {},
    erudite
      ? pageHeader("Qiskit quantum laboratory", "Create an ideal circuit, inspect its state, and compare your prediction with sampled measurement counts.")
      : pageHeader("Circuit Playground", "Build a simple circuit and compare your prediction with the sampled measurement counts."),
    h("div", { class: "qp-lab-cols" }, controls, h("div", {}, h("h2", { class: "qp-lab-heading" }, "Circuit"), circuitBox)),
    results));
}

export function render(root, { level }) {
  if (level === "Elementary") coinMachine(root, level);
  else experimentLab(root, level);
}
