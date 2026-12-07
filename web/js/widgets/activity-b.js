// Widgets for the lesson player. See js/widgets/index.js for the contract.
// Ported from ui/activity_widgets.py: teleport_flow, grover_trace, noise_detective, vqe_failure_lab,
// maxcut_builder, break_the_code.

import { h, mount, md, mdToHtml, feedback, button, radioGroup, slider, select, escapeXml, circuitDiagram, codeBlock, uniqueId } from "../ui.js";
import { State, C, Rho, minimize, countsFrom, outcomes, byOutcome } from "../quantum.js";

// Shared: a note at the top when the part was finished on an earlier visit.
function doneNote(ctx) {
  return ctx.isDone ? feedback("success", "You have already completed this part. You can keep playing with it.") : null;
}

const svgFigure = (label, svg, caption = "", cls = "") =>
  h("figure", { class: `qpab-figure ${cls}` },
    caption ? h("figcaption", {}, caption) : null,
    h("div", { role: "img", "aria-label": label, html: svg }));

const fmt = (x, digits = 3) => {
  const s = x.toFixed(digits);
  return /^-0\.0+$/.test(s) ? s.slice(1) : s;
};

// A simple labelled table (replaces st.dataframe).
function table(headers, rows, numericCols = []) {
  return h("div", { class: "qpab-table-wrap" }, h("table", { class: "qp-table" },
    h("thead", {}, h("tr", {}, headers.map((t, k) => h("th", { scope: "col", class: numericCols.includes(k) ? "qp-num" : "" }, t)))),
    h("tbody", {}, rows.map((r) => h("tr", {}, r.map((c, k) => h("td", { class: numericCols.includes(k) ? "qp-num" : "" }, String(c))))))));
}

// ---------------------------------------------------------------------------
// teleport_flow
// ---------------------------------------------------------------------------

const FLOW_ARROWS = {
  ebit: "Before the protocol: qubits A and B of the e-bit are delivered to Alice and Bob",
  bits: "After measuring: Alice's results a and b travel to Bob",
};
const FLOW_ANSWERS = { ebit: "Quantum channel", bits: "Classical channel" };
const CHANNELS = ["Quantum channel", "Classical channel"];

// The diagram of teleport_flow_dot as inline SVG: e-bit source -> Alice, e-bit source -> Bob, Alice -> Bob.
function teleportFlowSvg(labels) {
  const arrowStyle = (arrow) => {
    const channel = labels[arrow];
    if (!channel) return { color: "var(--qp-border-strong)", dash: "2 5", width: 1.5, extra: "(?)" };
    const quantum = channel === CHANNELS[0];
    return { color: quantum ? "var(--qp-primary)" : "var(--qp-brand-alt, var(--qp-primary))", dash: quantum ? "8 5" : "", width: 3, extra: channel.toLowerCase() };
  };
  const edge = (arrow, x1, y1, x2, y2, text, lx, ly, anchor = "middle") => {
    const s = arrowStyle(arrow);
    return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${s.color}" stroke-width="${s.width}" stroke-dasharray="${s.dash}" marker-end="url(#qpab-arrow-${arrow})"/>`
      + `<text class="qpab-flow-text" x="${lx}" y="${ly}" text-anchor="${anchor}" fill="${s.color}">${escapeXml(text)}</text>`
      + `<text class="qpab-flow-text qpab-flow-sub" x="${lx}" y="${ly + 17}" text-anchor="${anchor}" fill="${s.color}">${escapeXml(s.extra)}</text>`;
  };
  const marker = (arrow) => `<marker id="qpab-arrow-${arrow}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="${arrowStyle(arrow).color}"/></marker>`;
  const node = (x, y, w, hh, lines, ellipse) => {
    const shape = ellipse
      ? `<ellipse class="qpab-node" cx="${x}" cy="${y}" rx="${w / 2}" ry="${hh / 2}"/>`
      : `<rect class="qpab-node" x="${x - w / 2}" y="${y - hh / 2}" width="${w}" height="${hh}" rx="6"/>`;
    return shape + lines.map((t, k) => `<text class="qpab-node-text" x="${x}" y="${y + 5 + (k - (lines.length - 1) / 2) * 17}" text-anchor="middle">${escapeXml(t)}</text>`).join("");
  };
  return `<svg viewBox="0 0 520 290" width="100%" preserveAspectRatio="xMidYMid meet"><defs>${marker("ebit")}${marker("bits")}</defs>`
    + edge("ebit", 104, 126, 332, 62, "A", 190, 58)       // S -> Alice
    + edge("ebit", 104, 164, 332, 228, "B", 190, 232)     // S -> Bob
    + `<line x1="415" y1="94" x2="415" y2="196" stroke="${arrowStyle("bits").color}" stroke-width="${arrowStyle("bits").width}" stroke-dasharray="${arrowStyle("bits").dash}" marker-end="url(#qpab-arrow-bits)"/>`
    + `<text class="qpab-flow-text" x="428" y="140" fill="${arrowStyle("bits").color}">a, b</text>`
    + `<text class="qpab-flow-text qpab-flow-sub" x="428" y="157" fill="${arrowStyle("bits").color}">${escapeXml(arrowStyle("bits").extra)}</text>`
    + node(62, 145, 112, 50, ["e-bit source"], true)
    + node(415, 62, 170, 56, ["Alice", "Q (unknown state), A"], false)
    + node(415, 228, 170, 56, ["Bob", "B"], false)
    + "</svg>";
}

function teleportFlowAlt(labels) {
  const say = (arrow, name) => `${name}: ${labels[arrow] ? labels[arrow].toLowerCase() : "not labelled yet"}`;
  return `Diagram. An e-bit source sends qubit A to Alice and qubit B to Bob; Alice sends the bits a and b to Bob. `
    + `${say("ebit", "Arrows from the e-bit source")}. ${say("bits", "Arrow from Alice to Bob")}.`;
}

function teleportFlow(el, spec, ctx) {
  const labels = { ebit: null, bits: null };
  const diagram = h("div");
  const result = h("div", { "aria-live": "polite" });
  const update = () => {
    mount(diagram, svgFigure(teleportFlowAlt(labels), teleportFlowSvg(labels), "", "qpab-flow"));
    if (!labels.ebit || !labels.bits) return mount(result);
    if (labels.ebit === FLOW_ANSWERS.ebit && labels.bits === FLOW_ANSWERS.bits) {
      mount(result, feedback("success", "Right. The e-bit's qubits must physically reach Alice and Bob, but the protocol itself only sends two "
        + "ordinary bits, so it can't go faster than light, and Q's state is never copied."));
      ctx.done();
    } else {
      mount(result, feedback("warning", "Not quite. Which arrows carry qubits, and which carry ordinary bits?"));
    }
  };
  const selects = Object.entries(FLOW_ARROWS).map(([arrow, text]) => select({
    label: text, options: CHANNELS, placeholder: "Which channel?",
    onChange: (v) => { labels[arrow] = v; update(); },
  }));
  mount(el, doneNote(ctx), h("div", { class: "qpab-selects" }, selects), diagram, result);
  update();
}

// ---------------------------------------------------------------------------
// grover_trace
// ---------------------------------------------------------------------------

const GROVER_STAGES = [
  "Hadamard on both qubits",
  "Oracle $Z_f$: flip the sign of the marked item",
  "Diffusion $H Z_{\\mathrm{OR}} H$: reflect about the average",
];
const GROVER_CHART_TITLES = ["Hadamards", "Oracle Z_f", "Diffusion H·Z_OR·H"];
const GROVER_CHOICES = ["+1/2", "−1/2", "+1", "0"];
const GROVER_VALUES = [0.5, -0.5, 1.0, 0.0];

// |00>, then the amplitudes (real) after each stage of one Grover iteration G = H Z_OR H Z_f.
function groverTraceStates(marked) {
  const idx = parseInt(marked, 2);
  const hadamards = (s) => s.apply("h", 0).apply("h", 1);
  const flip = (s, keep) => { for (let k = 0; k < s.dim; k++) if (!keep(k)) { s.re[k] *= -1; s.im[k] *= -1; } return s; };
  const real = (s) => Array.from(s.re);
  const start = new State(2);
  const afterH = hadamards(start.clone());
  const afterOracle = flip(afterH.clone(), (k) => k !== idx);
  const afterDiffusion = hadamards(flip(hadamards(afterOracle.clone()), (k) => k === 0));
  return [start, afterH, afterOracle, afterDiffusion].map(real);
}

function groverStageAnswers(marked) {
  const idx = parseInt(marked, 2);
  return groverTraceStates(marked).slice(1).map((amps) => {
    const a = amps[idx];
    return GROVER_VALUES.map((v) => Math.abs(a - v)).reduce((best, d, k, all) => (d < all[best] ? k : best), 0);
  });
}

// Signed bar chart of real amplitudes (barChart has no negative bars).
function amplitudeSvg(amps, marked, average) {
  const W = 480, H = 240, top = 22, bottom = 34, plotH = H - top - bottom, left = 40;
  const scale = plotH / 2.2, zero = top + plotH / 2;
  const slot = (W - left - 12) / 4, bw = Math.min(64, slot * 0.6);
  const y = (v) => zero - v * scale;
  let svg = [1, 0.5, 0, -0.5, -1].map((t) => `<line class="qpab-grid" x1="${left}" x2="${W - 12}" y1="${y(t)}" y2="${y(t)}"/><text class="qp-chart-label qpab-tick" x="${left - 6}" y="${y(t) + 4}">${t}</text>`).join("");
  svg += `<line class="qp-chart-axis" x1="${left}" x2="${W - 12}" y1="${zero}" y2="${zero}"/>`;
  outcomes(2).forEach((o, k) => {
    const v = amps[k], x = left + slot * k + (slot - bw) / 2, hgt = Math.abs(v) * scale;
    const fill = o === marked ? "var(--qp-state1)" : "var(--qp-primary)";
    svg += `<rect x="${x.toFixed(1)}" y="${(v >= 0 ? y(v) : zero).toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.max(hgt, 0.5).toFixed(1)}" rx="3" fill="${fill}"/>`
      + `<text class="qp-chart-value" x="${(x + bw / 2).toFixed(1)}" y="${(v >= 0 ? y(v) - 6 : y(v) + 16).toFixed(1)}">${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(2)}</text>`
      + `<text class="qp-chart-label" x="${(x + bw / 2).toFixed(1)}" y="${H - 12}">|${o}⟩</text>`;
  });
  if (average !== null) {
    svg += `<line class="qpab-average" x1="${left}" x2="${W - 12}" y1="${y(average)}" y2="${y(average)}"/><text class="qpab-average-text" x="${W - 14}" y="${y(average) - 5}" text-anchor="end">average amplitude ${average.toFixed(2)}</text>`;
  }
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" preserveAspectRatio="xMidYMid meet">${svg}</svg>`;
}

function groverTrace(el, spec, ctx) {
  let marked = "00";
  let log = [];
  const chart = h("div");
  const history = h("ul", { class: "qpab-log" });
  const stageBox = h("div", { "aria-live": "polite" });
  const markedGroup = radioGroup({
    legend: "Marked item", options: outcomes(2), value: marked, horizontal: true,
    onChange: (_, k) => { marked = outcomes(2)[k]; log = []; draw(); },
  });

  function draw(focusNext = false) {
    const stage = log.length;
    const states = groverTraceStates(marked), answers = groverStageAnswers(marked);
    const amps = states[stage];
    const average = stage === 2 ? amps.reduce((s, a) => s + a, 0) / amps.length : null;
    const title = stage === 0 ? "Start: |00⟩" : `After stage ${stage}: ${GROVER_CHART_TITLES[stage - 1]}`;
    const alt = `${title}. Amplitudes: ${outcomes(2).map((o, k) => `|${o}⟩ ${amps[k] >= 0 ? "+" : "−"}${Math.abs(amps[k]).toFixed(2)}`).join(", ")}. The marked item is |${marked}⟩.`;
    mount(chart, svgFigure(alt, amplitudeSvg(amps, marked, average), title, "qp-chart"));
    mount(history, log.map((ok, i) => h("li", {},
      h("span", { "aria-hidden": "true" }, ok ? "✅ " : "❌ "), h("span", { class: "qp-sr-only" }, ok ? "Right: " : "Missed: "),
      md(`Stage ${i + 1} (${GROVER_STAGES[i]}): amplitude of |${marked}⟩ = **${GROVER_CHOICES[answers[i]]}**`, { tag: "span", inline: true }))));
    if (stage < GROVER_STAGES.length) {
      let guess = null;
      const apply = button("Apply it", () => { log.push(guess === answers[stage]); draw(true); }, { primary: true, disabled: true });
      const group = radioGroup({
        legend: `Next, stage ${stage + 1}: ${GROVER_STAGES[stage]}. What will the amplitude of |${marked}⟩ be?`,
        options: GROVER_CHOICES.map((label, k) => ({ label, value: k })), horizontal: true,
        onChange: (v) => { guess = v; apply.disabled = false; },
      });
      mount(stageBox, group, apply);
      if (focusNext) group.querySelector("input")?.focus();
      return;
    }
    const again = button("Trace again", () => { log = []; draw(); });
    const verdict = log.every(Boolean)
      ? feedback("success", `All three right. With N = 4, one iteration takes the probability of |${marked}⟩ from 1/4 to 1.`)
      : feedback("info", "Some predictions missed. Look at how the bars moved, then trace again.");
    mount(stageBox, again, verdict);
    if (log.every(Boolean)) ctx.done();
    if (focusNext) again.focus();
  }
  mount(el, doneNote(ctx), markedGroup, chart, history, stageBox);
  draw();
}

// ---------------------------------------------------------------------------
// noise_detective
// ---------------------------------------------------------------------------

const NOISE_CHALLENGES = [
  {
    label: "|+⟩ through complete dephasing (p = 1)", state: "|+⟩", channel: "Dephasing", p: 1.0,
    question: "Which information does the channel erase?",
    options: ["The standard-basis (Z) statistics", "The off-diagonal coherence, so the X-basis certainty", "Nothing"],
    answer: 1,
    why: "Dephasing zeros the off-diagonal entries. Pr(0) stays 1/2, but measuring after H no longer always gives 0.",
  },
  {
    label: "|0⟩ through complete dephasing (p = 1)", state: "|0⟩", channel: "Dephasing", p: 1.0,
    question: "Which information does the channel erase?",
    options: ["The standard-basis (Z) statistics", "The off-diagonal coherence", "Nothing: |0⟩⟨0| is already diagonal"],
    answer: 2,
    why: "|0⟩⟨0| has no off-diagonal entries, so dephasing leaves it exactly as it was.",
  },
  {
    label: "|1⟩ through complete depolarizing (p = 1)", state: "|1⟩", channel: "Depolarizing", p: 1.0,
    question: "What comes out?",
    options: ["|1⟩⟨1|, unchanged", "𝕀/2, the completely mixed state: everything about the input is lost", "|0⟩⟨0|"],
    answer: 1,
    why: "The completely depolarizing channel outputs 𝕀/2 for every input state.",
  },
  {
    label: "|+⟩ through dephasing with p = 0.5", state: "|+⟩", channel: "Dephasing", p: 0.5,
    question: "What is the purity Tr(ρ²) of the output?",
    options: ["1", "0.625", "0.5"],
    answer: 1,
    why: "The output is [[1/2, 1/4], [1/4, 1/2]], and Tr(ρ²) = 1/4 + 1/16 + 1/16 + 1/4 = 0.625.",
  },
];

const R = Math.SQRT1_2;
const NOISE_STATES = {
  "|0⟩": [C.of(1), C.of(0)],
  "|1⟩": [C.of(0), C.of(1)],
  "|+⟩": [C.of(R), C.of(R)],
  "|−⟩": [C.of(R), C.of(-R)],
};
const idealRho = (label) => Rho.fromState(...NOISE_STATES[label]);

// With probability p apply the completely dephasing or completely depolarizing channel.
function applyNoise(rho, channel, p) {
  const noisy = channel === "Dephasing"
    ? [[rho[0][0], C.of(0)], [C.of(0), rho[1][1]]]
    : (() => { const t = (rho[0][0].re + rho[1][1].re) / 2; return [[C.of(t), C.of(0)], [C.of(0), C.of(t)]]; })();
  return Rho.mix(rho, noisy, p);
}
const noisyState = (c) => applyNoise(idealRho(c.state), c.channel, c.p);

// LaTeX for a 2x2 complex matrix (as _latex_matrix).
function latexMatrix(m) {
  const entry = (z) => (Math.abs(z.im) < 5e-4 ? fmt(z.re) : `${fmt(z.re)}${z.im < 0 ? "-" : "+"}${fmt(Math.abs(z.im))}i`);
  return `\\begin{pmatrix} ${entry(m[0][0])} & ${entry(m[0][1])} \\\\ ${entry(m[1][0])} & ${entry(m[1][1])} \\end{pmatrix}`;
}

function noiseDetective(el, spec, ctx) {
  const solved = new Set();
  const choices = {}; // case index -> chosen option
  let current = 0;
  const list = h("ul", { class: "qpab-log qpab-cases" });
  const caseBox = h("div");
  const drawList = () => mount(list, NOISE_CHALLENGES.map((c, i) => h("li", {},
    h("span", { "aria-hidden": "true" }, solved.has(i) ? "✅ " : "⬜ "),
    h("span", { class: "qp-sr-only" }, solved.has(i) ? "Solved: " : "Not solved yet: "), c.label)));

  function drawCase() {
    const c = NOISE_CHALLENGES[current];
    const ideal = idealRho(c.state);
    const result = h("div", { "aria-live": "polite" });
    const show = (k) => {
      choices[current] = k;
      if (k !== c.answer) {
        mount(result, feedback("warning", "Not quite. Think about which entries of ρ the channel changes."));
        return;
      }
      solved.add(current);
      drawList();
      const out = noisyState(c);
      const [bx, by, bz] = Rho.bloch(out);
      const [ix, iy, iz] = Rho.bloch(ideal);
      mount(result,
        feedback("success", `Correct! ${c.why}`),
        md(`$$\\rho_{\\text{out}} = ${latexMatrix(out)}$$`),
        md(`Purity: **${fmt(Rho.purity(ideal))} → ${fmt(Rho.purity(out))}** · Bloch vector length **${Math.hypot(ix, iy, iz).toFixed(2)} → ${Math.hypot(bx, by, bz).toFixed(2)}**`));
      if (solved.size === NOISE_CHALLENGES.length) ctx.done();
    };
    const group = radioGroup({
      legend: c.question, options: c.options.map((label, k) => ({ label, value: k })),
      value: choices[current] ?? null, onChange: (k) => show(k),
    });
    mount(caseBox, md(`$$\\rho_{\\text{in}} = ${latexMatrix(ideal)}$$`), group, result);
    if (choices[current] !== undefined) show(choices[current]);
  }
  const caseGroup = radioGroup({
    legend: "Case", options: NOISE_CHALLENGES.map((c, k) => ({ label: c.label, value: k })), value: 0,
    onChange: (k) => { current = k; drawCase(); },
  });
  mount(el, doneNote(ctx), list, caseGroup, caseBox);
  drawList();
  drawCase();
}

// ---------------------------------------------------------------------------
// vqe_failure_lab
// ---------------------------------------------------------------------------

const VQE_SETUPS = [
  { label: "A · real_amplitudes ansatz (4 parameters), up to 300 optimizer steps", ansatz: "real_amplitudes", maxiter: 300 },
  { label: "B · the same ansatz, but the optimizer stops after 10 steps", ansatz: "real_amplitudes", maxiter: 10 },
  { label: "C · a single RY on qubit 0 (1 parameter), up to 300 iterations", ansatz: "single_ry", maxiter: 300 },
];
const VQE_VERDICTS = ["Reaches the ground energy", "The optimizer stopped too early", "The ansatz can't represent the ground state"];
const VQE_VERDICT_ANSWERS = [0, 1, 2];
const VQE_VERDICT_WHY = [
  "Its energy matches the exact ground energy.",
  "The energy was still falling when the iterations ran out.",
  "Even fully optimized, one RY on qubit 0 never touches qubit 1, so its best energy stays above the ground energy.",
];
// H = ZZ + 0.5 XI + 0.5 IX. On the span of |00>+|11> and |01>+|10> it is [[1, 1], [1, -1]] (eigenvalues ±√2),
// so the smallest eigenvalue of H is -√2.
const VQE_EXACT = -Math.SQRT2;

function vqeEnergy(ansatz, params) {
  const s = new State(2);
  s.apply("ry", params[0], 0);
  if (ansatz === "real_amplitudes") {
    s.apply("ry", params[1], 1).apply("cx", 0, 1).apply("ry", params[2], 0).apply("ry", params[3], 1);
  }
  return s.expectation("ZZ") + 0.5 * s.expectation("XI") + 0.5 * s.expectation("IX");
}

// Minimise <H>; like COBYLA's maxiter, `maxiter` counts cost evaluations. Returns {history, final}.
function runVqeSetup({ ansatz, maxiter }) {
  const history = [];
  const stop = Symbol("budget spent");
  const cost = (p) => {
    if (history.length >= maxiter) throw stop;
    const e = vqeEnergy(ansatz, p);
    history.push(e);
    return e;
  };
  try {
    minimize(cost, new Array(ansatz === "real_amplitudes" ? 4 : 1).fill(1), { maxiter: 2000, tol: 1e-10 });
  } catch (e) {
    if (e !== stop) throw e;
  }
  return { history, final: Math.min(...history) };
}

const SERIES_STYLES = [
  { color: "var(--qp-state0)", dash: "" },
  { color: "var(--qp-state1)", dash: "7 4" },
  { color: "var(--qp-text-soft)", dash: "2 4" },
];

function vqeChartSvg(runs, exact) {
  const W = 480, H = 260, left = 52, right = 12, top = 14, bottom = 36;
  const n = Math.max(...runs.map((r) => r.history.length));
  const all = runs.flatMap((r) => r.history).concat(exact);
  const lo = Math.min(...all), hi = Math.max(...all), pad = (hi - lo) * 0.06 || 0.1;
  const x = (i) => left + ((W - left - right) * i) / Math.max(n - 1, 1);
  const y = (v) => top + (H - top - bottom) * (1 - (v - (lo - pad)) / (hi - lo + 2 * pad));
  let svg = [0, 1, 2, 3, 4].map((k) => {
    const v = lo + ((hi - lo) * k) / 4;
    return `<line class="qpab-grid" x1="${left}" x2="${W - right}" y1="${y(v)}" y2="${y(v)}"/><text class="qp-chart-label qpab-tick" x="${left - 6}" y="${y(v) + 4}">${v.toFixed(2)}</text>`;
  }).join("");
  svg += `<line class="qp-chart-axis" x1="${left}" x2="${W - right}" y1="${H - bottom}" y2="${H - bottom}"/>`
    + `<text class="qp-chart-label" x="${(left + W - right) / 2}" y="${H - 8}">Cost evaluations</text>`
    + `<line class="qpab-average" x1="${left}" x2="${W - right}" y1="${y(exact)}" y2="${y(exact)}"/>`
    + `<text class="qpab-average-text" x="${W - right - 2}" y="${y(exact) - 5}" text-anchor="end">exact ground energy ${exact.toFixed(3)}</text>`;
  runs.forEach((r, k) => {
    const d = r.history.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join("");
    svg += `<path d="${d}" fill="none" stroke="${SERIES_STYLES[k].color}" stroke-width="2.5" stroke-dasharray="${SERIES_STYLES[k].dash}"/>`;
  });
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" preserveAspectRatio="xMidYMid meet">${svg}</svg>`;
}

// Put every item in one category (as sort_items); feedback stays live after the first check.
function diagnoseSort(items, categories, onAllRight) {
  let checked = false;
  const picks = items.map(() => null);
  const result = h("div", { "aria-live": "polite" });
  const notes = items.map(() => h("div", { class: "qpab-note" }));
  const update = () => {
    items.forEach((item, i) => {
      if (!checked || picks[i] === null) return mount(notes[i]);
      mount(notes[i], picks[i] === item.answer ? `✅ ${item.why}` : "❌ Not quite. Think again and pick another answer.");
    });
    if (!checked) return;
    const right = items.filter((item, i) => picks[i] === item.answer).length;
    if (right === items.length) {
      mount(result, feedback("success", `All ${items.length} right!`));
      onAllRight();
    } else {
      const unanswered = picks.filter((p) => p === null).length;
      mount(result, feedback("info", `${right} of ${items.length} right so far.${unanswered ? ` ${unanswered} still need an answer.` : ""}`));
    }
  };
  const groups = items.map((item, i) => h("div", {}, radioGroup({
    legend: item.text, options: categories.map((label, k) => ({ label, value: k })), horizontal: true,
    onChange: (k) => { picks[i] = k; update(); },
  }), notes[i]));
  return h("div", {}, groups, button("Check my answers", () => { checked = true; update(); }), result);
}

function vqeFailureLab(el, spec, ctx) {
  const output = h("div", { "aria-live": "polite" });
  const run = button("Run all three setups", () => {
    const runs = VQE_SETUPS.map(runVqeSetup);
    const legend = h("ul", { class: "qpab-legend" }, VQE_SETUPS.map((s, k) => h("li", {},
      h("span", { "aria-hidden": "true", html: `<svg width="34" height="10"><line x1="0" x2="34" y1="5" y2="5" stroke="${SERIES_STYLES[k].color}" stroke-width="2.5" stroke-dasharray="${SERIES_STYLES[k].dash}"/></svg>` }),
      ` ${s.label.split(" · ")[0]}`)));
    const alt = `Three VQE runs, energy against cost evaluations. Exact ground energy ${VQE_EXACT.toFixed(3)}. `
      + runs.map((r, k) => `Setup ${VQE_SETUPS[k].label[0]}: ${r.history.length} evaluations, final energy ${r.final.toFixed(4)}`).join("; ") + ".";
    mount(output,
      svgFigure(alt, vqeChartSvg(runs, VQE_EXACT), "Three VQE runs", "qp-chart"), legend,
      table(["Setup", "Final energy", "Gap to exact", "Evaluations"],
        runs.map((r, k) => [VQE_SETUPS[k].label, r.final.toFixed(4), (r.final - VQE_EXACT).toFixed(4), r.history.length]), [1, 2, 3]),
      md("**Diagnose each setup.**"),
      diagnoseSort(VQE_SETUPS.map((s, k) => ({ text: s.label, answer: VQE_VERDICT_ANSWERS[k], why: VQE_VERDICT_WHY[k] })), VQE_VERDICTS, () => ctx.done()));
  }, { primary: true });
  mount(el, doneNote(ctx),
    md("All three minimize $\\langle H\\rangle$ for the walkthrough's toy Hamiltonian $H = Z\\!Z + 0.5\\,X\\!I + 0.5\\,I\\!X$, here simulated in your browser with a derivative-free optimizer standing in for SciPy's COBYLA."),
    run, output);
}

// ---------------------------------------------------------------------------
// maxcut_builder
// ---------------------------------------------------------------------------

const MAXCUT_EDGES = [[0, 1], [0, 2], [0, 3], [1, 2], [1, 3], [2, 3]];
const MAXCUT_DEFAULT = ["0,1", "1,2", "0,2", "2,3"]; // a triangle with a tail
const NODES = 4;

// Edges crossing the partition (Qiskit order: bitstring[-1] is node 0).
function cutValue(bits, edges) {
  const side = Array.from({ length: NODES }, (_, i) => bits[NODES - 1 - i]);
  return edges.filter(([i, j]) => side[i] !== side[j]).length;
}

// Brute force: the maximum cut and every bitstring that achieves it.
function maxCut(edges) {
  const cuts = outcomes(NODES).map((b) => [b, cutValue(b, edges)]);
  const best = Math.max(...cuts.map(([, c]) => c));
  return [best, cuts.filter(([, c]) => c === best).map(([b]) => b)];
}

// p = 1 QAOA state: H on every qubit, exp(-i γ H_C) (an RZZ(γ) per edge), then RX(2β) on every qubit.
function qaoaState(gamma, beta, edges) {
  const s = new State(NODES);
  for (let q = 0; q < NODES; q++) s.apply("h", q);
  for (const [i, j] of edges) s.apply("rzz", gamma, i, j);
  for (let q = 0; q < NODES; q++) s.apply("rx", 2 * beta, q);
  return s;
}

function qaoaExpectedCut(gamma, beta, edges) {
  const probs = qaoaState(gamma, beta, edges).probabilities();
  return probs.reduce((sum, p, k) => sum + p * cutValue(outcomes(NODES)[k], edges), 0);
}

// Maximise the expected cut over gamma, beta in [0, π] (inputs are clamped to the box).
function optimizeQaoa(edges, start = [0.5, 0.5]) {
  const clamp = (v) => Math.min(Math.max(v, 0), Math.PI);
  const result = minimize((x) => -qaoaExpectedCut(clamp(x[0]), clamp(x[1]), edges), start, { maxiter: 400, step: 0.4, tol: 1e-10 });
  return [clamp(result.x[0]), clamp(result.x[1])];
}

// The graph as inline SVG, nodes on a circle. With a sampled bitstring, nodes are colored by side and cut edges dashed.
function maxcutSvg(edges, bits) {
  const cx = 130, cy = 120, r = 82;
  const pos = (i) => [cx + r * Math.cos(-Math.PI / 2 + (i * Math.PI) / 2), cy + r * Math.sin(-Math.PI / 2 + (i * Math.PI) / 2)];
  const side = (i) => (bits ? bits[NODES - 1 - i] : null);
  let svg = "";
  for (const [i, j] of edges) {
    const [x1, y1] = pos(i), [x2, y2] = pos(j);
    const cut = bits && side(i) !== side(j);
    svg += `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="${cut ? "var(--qp-primary)" : "var(--qp-border-strong)"}" stroke-width="${cut ? 3.5 : 2}" ${cut ? 'stroke-dasharray="7 4"' : ""}/>`;
  }
  for (let i = 0; i < NODES; i++) {
    const [x, y] = pos(i);
    const fill = bits ? (side(i) === "1" ? "var(--qp-state1)" : "var(--qp-state0)") : "var(--qp-surface)";
    const text = bits ? "var(--qp-on-primary)" : "var(--qp-text)";
    svg += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="19" fill="${fill}" stroke="var(--qp-border-strong)" stroke-width="2"/>`
      + `<text class="qpab-node-text" x="${x.toFixed(1)}" y="${(y + 5).toFixed(1)}" text-anchor="middle" fill="${text}">${i}</text>`
      + (bits ? `<text class="qpab-flow-sub" x="${x.toFixed(1)}" y="${(y < cy ? y - 26 : y + 36).toFixed(1)}" text-anchor="middle">side ${side(i)}</text>` : "");
  }
  return `<svg viewBox="0 0 260 240" width="260" height="240" style="max-width:100%">${svg}</svg>`;
}

function maxcutAlt(edges, bits) {
  const base = `Graph with 4 nodes (0 to 3) and ${edges.length} edge${edges.length === 1 ? "" : "s"}: ${edges.map(([i, j]) => `${i}-${j}`).join(", ")}.`;
  if (!bits) return base;
  const cuts = edges.filter(([i, j]) => bits[NODES - 1 - i] !== bits[NODES - 1 - j]).map(([i, j]) => `${i}-${j}`);
  return `${base} Sampled partition ${bits}: ${cuts.length ? `cut edges ${cuts.join(", ")}` : "no edges cut"}.`;
}

// to_list() of the cost Hamiltonian: one "ZZ" term per edge, qubit 0 on the right.
function hamiltonianTerm([i, j]) {
  const label = Array.from({ length: NODES }, (_, q) => (NODES - 1 - q === i || NODES - 1 - q === j ? "Z" : "I")).join("");
  return `('${label}', (0.5+0j))`;
}

function maxcutBuilder(el, spec, ctx) {
  const chosen = new Set(MAXCUT_DEFAULT);
  const predictions = {}; // edge signature -> predicted maximum cut
  let result = null;
  const signatureOf = (edges) => edges.map((e) => e.join("")).join("-");

  const edgeBox = h("fieldset", { class: "qpab-edges" }, h("legend", {}, "Edges of your graph (4 nodes)"),
    MAXCUT_EDGES.map((e) => {
      const id = uniqueId("edge");
      const input = h("input", { type: "checkbox", id, checked: chosen.has(e.join(",")) });
      input.addEventListener("change", () => { input.checked ? chosen.add(e.join(",")) : chosen.delete(e.join(",")); draw(); });
      return h("label", { class: "qp-radio-option", for: id }, input, `${e[0]} — ${e[1]}`);
    }));
  const body = h("div");

  function draw() {
    const edges = MAXCUT_EDGES.filter((e) => chosen.has(e.join(",")));
    if (!edges.length) return mount(body, feedback("info", "Pick at least one edge."));
    const sig = signatureOf(edges);
    const [best, bestStrings] = maxCut(edges);
    const sampled = result && result.sig === sig ? result : null;

    const terms = edges.map(([i, j]) => `("ZZ", [${i}, ${j}], 0.5)`).join(", ");
    const offset = -edges.length / 2;
    const offsetText = Number.isInteger(offset) ? offset.toFixed(1) : String(offset);

    // prediction
    const verdict = h("div", { "aria-live": "polite" });
    const checkPrediction = (value) => {
      predictions[sig] = value;
      const ok = value === best;
      if (value === null) mount(verdict);
      else if (ok) mount(verdict, feedback("success", `Correct: the maximum cut is ${best}, achieved by ${bestStrings.join(", ")}.`));
      else mount(verdict, feedback("warning", "Not quite. Try splitting the nodes into two groups so that as many edges as possible join different groups."));
      maybeDone();
    };
    const id = uniqueId("predict");
    const input = h("input", { type: "number", id, min: 0, max: edges.length, step: 1, inputmode: "numeric", value: predictions[sig] ?? "" });
    input.addEventListener("input", () => {
      const v = input.value === "" ? null : Number(input.value);
      checkPrediction(v !== null && Number.isInteger(v) && v >= 0 && v <= edges.length ? v : null);
    });
    const maybeDone = () => { if (sampled && predictions[sig] === best) ctx.done(); };

    const output = h("div", { "aria-live": "polite" });
    const run = button("Optimize γ and β, then sample 1000 shots", () => {
      const [gamma, beta] = optimizeQaoa(edges);
      const counts = countsFrom(qaoaState(gamma, beta, edges).probabilities(), NODES, 1000);
      const top = byOutcome(counts).map(([k]) => k).reduce((a, b) => (counts[b] > counts[a] ? b : a));
      result = { sig, gamma, beta, counts, top };
      draw();
      root.querySelector(".qpab-result")?.focus();
    }, { primary: true });

    if (sampled) {
      const expected = qaoaExpectedCut(sampled.gamma, sampled.beta, edges);
      const ranked = byOutcome(sampled.counts).sort((a, b) => b[1] - a[1]).slice(0, 6);
      const topCut = cutValue(sampled.top, edges);
      const bestSampled = Math.max(...Object.keys(sampled.counts).map((b) => cutValue(b, edges)));
      mount(output, h("div", { class: "qpab-result", tabindex: "-1" },
        md(`γ = **${sampled.gamma.toFixed(3)}**, β = **${sampled.beta.toFixed(3)}** · expected cut **${expected.toFixed(3)}** of a maximum **${best}** → approximation ratio **${(expected / best).toFixed(3)}**`),
        table(["Bitstring (node 3 … node 0)", "Count", "Cut value"], ranked.map(([b, c]) => [b, c, cutValue(b, edges)]), [1, 2]),
        md(`**Post-processing:** the most likely bitstring **${sampled.top}** cuts **${topCut}** edges (colored in the graph above); the best bitstring anywhere in the samples cuts **${bestSampled}**.`)));
    }
    mount(body,
      svgFigure(maxcutAlt(edges, sampled?.top), maxcutSvg(edges, sampled?.top), "", "qpab-graph"),
      md("**2. The cost Hamiltonian** (Qiskit labels put qubit 0 on the right):"),
      codeBlock(`H_C = SparsePauliOp.from_sparse_list([${terms}], num_qubits=4)\n# [${edges.map(hamiltonianTerm).join(", ")}]\n# offset = ${offsetText}   (cut = -(<H_C> + offset))`),
      md("**3. Predict, then run QAOA.**"),
      h("div", { class: "qp-field qpab-predict" }, h("label", { for: id }, "Your prediction: the maximum cut of this graph"), input),
      verdict, run, output);
    if (predictions[sig] !== undefined) checkPrediction(predictions[sig]);
    maybeDone();
  }
  const root = h("div", { class: "qpab-builder" }, md("**1. Pick the edges of your graph** (4 nodes)."), edgeBox, body);
  mount(el, doneNote(ctx), root);
  draw();
}

// ---------------------------------------------------------------------------
// break_the_code
// ---------------------------------------------------------------------------

const CODE_ERRORS = { None: null };
for (const g of ["x", "z"]) for (let q = 0; q < 3; q++) CODE_ERRORS[`${g.toUpperCase()} on qubit ${q}`] = [g, q];
const CODE_LESSONS = { "one bit flip": "a single bit flip", "two bit flips": "two bit flips", "a phase flip": "a phase flip" };
const SYNDROME_CORRECTION = { "00": null, "01": 0, "11": 1, "10": 2 };

// Qubits hit by an odd number of `gate` errors (two X's on one qubit cancel).
const net = (errors, gate) => new Set([0, 1, 2].filter((q) => errors.filter(([g, p]) => g === gate && p === q).length % 2));

// [logical X, logical Z] left on the code after correction.
function logicalEffect(errors, fix) {
  const flipped = net(errors, "x");
  if (fix !== null) flipped.has(fix) ? flipped.delete(fix) : flipped.add(fix);
  return [flipped.size === 3, net(errors, "z").size % 2 === 1];
}

// Which CODE_LESSONS scenario `errors` is an example of.
function codeScenario(errors) {
  const x = net(errors, "x").size, z = net(errors, "z").size;
  if (z && !x) return "a phase flip";
  if (x === 1 && !z) return "one bit flip";
  if (x === 2 && !z) return "two bit flips";
  return null;
}

// Data qubits 0-2, ancillas 3 (parity of 0,1) and 4 (parity of 1,2).
function repetitionOps(theta, errors) {
  return [["ry", theta, 0], ["cx", 0, 1], ["cx", 0, 2], ...errors.map(([g, q]) => [g, q]),
    ["cx", 0, 3], ["cx", 1, 3], ["cx", 1, 4], ["cx", 2, 4]];
}

// Returns [syndrome, corrected qubit or null, fidelity of the decoded logical qubit with the original].
function runRepetitionErrors(theta, errors) {
  const state = new State(5).run(repetitionOps(theta, errors));
  const probs = new Map(); // syndrome "q4 q3" -> probability
  state.probabilities().forEach((p, k) => {
    const s = `${(k >> 4) & 1}${(k >> 3) & 1}`;
    probs.set(s, (probs.get(s) ?? 0) + p);
  });
  const syndrome = [...probs].reduce((best, kv) => (kv[1] > best[1] ? kv : best))[0];
  const fix = SYNDROME_CORRECTION[syndrome];
  const decoded = state.clone();
  if (fix !== null) decoded.apply("x", fix);
  decoded.apply("cx", 0, 2).apply("cx", 0, 1);
  // Reduced state of qubit 0 (trace out the rest), then fidelity with cos|0> + sin|1>.
  let r00 = 0, r11 = 0, r01 = { re: 0, im: 0 };
  for (let rest = 0; rest < 16; rest++) {
    const a = decoded.amplitude(rest << 1), b = decoded.amplitude((rest << 1) | 1);
    r00 += C.abs2(a);
    r11 += C.abs2(b);
    r01 = C.add(r01, C.mul(a, C.conj(b)));
  }
  const c = Math.cos(theta / 2), s = Math.sin(theta / 2);
  const fidelity = c * c * r00 + s * s * r11 + 2 * c * s * r01.re;
  return [syndrome, fix, fidelity];
}

function breakTheCode(el, spec, ctx) {
  const tried = new Set();
  let theta = 1.2;
  const names = Object.keys(CODE_ERRORS);
  const picks = [names[1], names[0]];
  const output = h("div", { "aria-live": "polite" });
  const lessons = h("div");
  const circuit = h("div");

  function update() {
    const errors = picks.map((n) => CODE_ERRORS[n]).filter(Boolean);
    mount(circuit, circuitDiagram(5, repetitionOps(theta, errors), {
      measure: false, labels: ["q0", "q1", "q2", "syn3", "syn4"],
      caption: "Data qubits q0 to q2, syndrome ancillas q3 and q4. Errors appear as X or Z gates after the encoding.",
    }));
    const [syndrome, fix, fidelity] = runRepetitionErrors(theta, errors);
    const [logicalX, logicalZ] = logicalEffect(errors, fix);
    const action = fix === null ? "no correction" : `apply X to qubit ${fix}`;
    const parts = [md(`Syndrome **${syndrome}** → ${action} · fidelity of the recovered logical qubit with the original: **${fidelity.toFixed(4)}**`)];
    if (!(logicalX || logicalZ)) {
      parts.push(feedback("success", "The logical qubit is back to its original state."));
    } else {
      const damage = [["a logical X (bit flip)", logicalX], ["a logical Z (phase flip)", logicalZ]].filter(([, hit]) => hit).map(([n]) => n).join(" and ");
      const cause = syndrome === "00" ? "The syndrome didn't see the error" : "The syndrome pointed at the wrong qubit";
      parts.push(feedback("error", `${cause}, so the code is left with ${damage}.`));
      if (fidelity > 0.9999) parts.push(h("p", { class: "qp-muted" }, "This particular θ happens to be unchanged by that logical error. Move the slider to see it."));
    }
    mount(output, parts);
    const scenario = codeScenario(errors);
    if (scenario) tried.add(scenario);
    mount(lessons, h("p", {}, "Try each of these: ", Object.entries(CODE_LESSONS).map(([s, text], k) => [
      k ? " · " : "", h("span", { "aria-hidden": "true" }, tried.has(s) ? "✅ " : "⬜ "),
      h("span", { class: "qp-sr-only" }, tried.has(s) ? "done: " : "not yet: "), text])));
    if (Object.keys(CODE_LESSONS).every((s) => tried.has(s))) ctx.done();
  }

  const errorSelect = (label, k) => {
    const id = uniqueId("error");
    const sel = h("select", { id }, names.map((n) => h("option", { value: n, selected: n === picks[k] }, n)));
    sel.addEventListener("change", () => { picks[k] = sel.value; update(); });
    return h("div", { class: "qp-field" }, h("label", { for: id }, label), sel);
  };
  const angle = slider({ label: "Logical state angle θ: cos(θ/2)|0⟩ + sin(θ/2)|1⟩", min: 0, max: Math.PI, step: 0.05, value: theta, format: (v) => v.toFixed(2), onInput: (v) => { theta = v; update(); } });
  mount(el, doneNote(ctx), angle, h("div", { class: "qpab-selects" }, errorSelect("Error 1", 0), errorSelect("Error 2", 1)), circuit, output, lessons);
  update();
}

export const WIDGETS = {
  teleport_flow: teleportFlow,
  grover_trace: groverTrace,
  noise_detective: noiseDetective,
  vqe_failure_lab: vqeFailureLab,
  maxcut_builder: maxcutBuilder,
  break_the_code: breakTheCode,
};
