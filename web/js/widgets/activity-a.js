// Activity parts, first half (ui/activity_widgets.py): the generic kinds sort / order / check, and the
// widgets coin_race, partner_game, percent_challenge, circuit_builder, born_rule_drill, basis_list,
// product_state_predict and bell_statistics. See js/widgets/index.js for the contract.
// Each part calls ctx.done() at the moment the Python function returned True.

import {
  h, md, mount, feedback, button, radioGroup, textInput, checkQuestion, barChart, countsChart,
  circuitDiagram, circuitCode, codeBlock, pct, uniqueId, escapeXml,
} from "../ui.js";
import { State, outcomes, byOutcome, idealProbabilities, sampleCounts, countsFrom, runCircuit, seededRandom } from "../quantum.js";

// ---------------------------------------------------------------------------
// Small helpers
// ---------------------------------------------------------------------------

// A note shown when the part was completed on an earlier visit (the learner can still play).
function doneNote(ctx) {
  return ctx.isDone ? feedback("success", "You already completed this part. Feel free to play it again.") : null;
}

// A polite live region for results that appear after an action.
const live = () => h("div", { class: "qp-aa-live", "aria-live": "polite" });

// A labelled <select> without a blank choice. Returns the wrapper; .sel is the <select>.
function plainSelect(label, options, onChange) {
  const id = uniqueId("aa-sel");
  const sel = h("select", { id }, options.map((o, k) => h("option", { value: k }, o)));
  sel.addEventListener("change", () => onChange(Number(sel.value)));
  const wrap = h("div", { class: "qp-field" }, h("label", { for: id }, label), sel);
  wrap.sel = sel;
  return wrap;
}

// A labelled number input. Returns the wrapper; .input is the <input>.
function numberInput(label, { min = null, max = null, step = 1, value = "", onInput }) {
  const id = uniqueId("aa-num");
  const input = h("input", { id, type: "number", min, max, step, value, inputmode: "decimal" });
  input.addEventListener("input", () => onInput?.(input.value === "" ? null : Number(input.value)));
  const wrap = h("div", { class: "qp-field" }, h("label", { for: id }, md(label, { tag: "span", inline: true })), input);
  wrap.input = input;
  return wrap;
}

// Checkboxes for picking several values. onChange(selectedValues).
function checkGroup(legend, values, labelOf, onChange) {
  const picked = new Set();
  const fs = h("fieldset", { class: "qp-radio qp-radio-row" }, h("legend", {}, md(legend, { tag: "span", inline: true })));
  values.forEach((v) => {
    const input = h("input", { type: "checkbox", value: v });
    input.addEventListener("change", () => {
      if (input.checked) picked.add(v); else picked.delete(v);
      onChange([...picked]);
    });
    fs.append(h("label", { class: "qp-radio-option" }, input, h("span", {}, labelOf(v))));
  });
  return fs;
}

// A signed 4-decimal number, like Python's f"{x:+.4f}".
const signed = (x) => `${x < 0 ? "-" : "+"}${Math.abs(x).toFixed(4)}`;

function table(headers, rows) {
  return h("div", { class: "qp-aa-scroll" }, h("table", { class: "qp-table" },
    h("thead", {}, h("tr", {}, headers.map((t) => h("th", { scope: "col" }, t)))),
    h("tbody", {}, rows.map((r) => h("tr", {}, r.map((c) => h("td", {}, c)))))));
}

// ---------------------------------------------------------------------------
// Generic parts
// ---------------------------------------------------------------------------

// Put every item in one category. Feedback stays live after the first check.
function sortItems(el, spec, ctx) {
  const { categories, items } = spec;
  const choices = items.map(() => null);
  let checked = false;
  const notes = items.map(() => h("p", { class: "qp-aa-note", "aria-live": "polite" }));
  const summary = live();

  function update() {
    items.forEach((item, i) => {
      if (checked && choices[i] !== null) {
        mount(notes[i], choices[i] === item.answer
          ? `✅ ${item.why}`
          : "❌ Not quite. Think again and pick another answer.");
      } else mount(notes[i]);
    });
    if (!checked) return;
    const right = items.filter((item, i) => choices[i] === item.answer).length;
    if (right === items.length) {
      mount(summary, feedback("success", `All ${items.length} right!`));
      ctx.done();
    } else {
      const unanswered = choices.filter((c) => c === null).length;
      mount(summary, feedback("info", `${right} of ${items.length} right so far.` + (unanswered ? ` ${unanswered} still need an answer.` : "")));
    }
  }

  const groups = items.map((item, i) => h("div", { class: "qp-aa-item" },
    radioGroup({ legend: item.text, options: categories, horizontal: true, onChange: (_, k) => { choices[i] = k; update(); } }),
    notes[i]));
  mount(el, doneNote(ctx), groups,
    button("Check my answers", () => { checked = true; update(); }, { primary: true }), summary);
}

// ``steps`` in a fixed (per key) order that is never already the right one.
function shuffledSteps(key, steps) {
  let seed = 0;
  for (const ch of key) seed = (seed * 31 + ch.charCodeAt(0)) >>> 0;
  const rand = seededRandom(seed);
  const order = [...steps];
  const same = () => order.every((s, i) => s === steps[i]);
  for (let guard = 0; order.length > 1 && same() && guard < 100; guard++) {
    for (let i = order.length - 1; i > 0; i--) {
      const j = Math.floor(rand() * (i + 1));
      [order[i], order[j]] = [order[j], order[i]];
    }
  }
  return order;
}

// Choose which step comes 1st, 2nd, ... spec.steps is the correct order.
function orderSteps(el, spec, ctx) {
  const steps = spec.steps;
  const options = shuffledSteps(ctx.key, steps);
  const picks = steps.map(() => null);
  let checked = false;
  const notes = steps.map(() => h("p", { class: "qp-aa-note", "aria-live": "polite" }));
  const summary = live();

  function update() {
    steps.forEach((s, i) => {
      mount(notes[i], checked && picks[i] !== null && picks[i] !== s ? "❌ Something else happens here." : null);
    });
    if (!checked) return;
    if (picks.every((p, i) => p === steps[i])) {
      mount(summary, feedback("success", "That's the right order!" + (spec.why ? ` ${spec.why}` : "")));
      ctx.done();
    } else {
      const right = steps.filter((s, i) => picks[i] === s).length;
      mount(summary, feedback("info", `${right} of ${steps.length} steps are in the right place.`));
    }
  }

  const fields = steps.map((_, i) => {
    const f = plainSelectBlank(`Step ${i + 1}`, options, (v) => { picks[i] = v; update(); });
    return h("div", {}, f, notes[i]);
  });
  mount(el, doneNote(ctx), fields,
    button("Check the order", () => { checked = true; update(); }, { primary: true }), summary);
}

// A labelled <select> with a "Choose a step…" blank first option; onChange(value | null).
function plainSelectBlank(label, options, onChange) {
  const id = uniqueId("aa-sel");
  const sel = h("select", { id }, h("option", { value: "" }, "Choose a step…"),
    options.map((o, k) => h("option", { value: k }, o)));
  sel.addEventListener("change", () => onChange(sel.value === "" ? null : options[Number(sel.value)]));
  return h("div", { class: "qp-field" }, h("label", { for: id }, label), sel);
}

// One multiple-choice question.
function checkPart(el, spec, ctx) {
  mount(el, doneNote(ctx), checkQuestion(spec, { onCorrect: () => ctx.done() }));
}

export const KINDS = { sort: sortItems, order: orderSteps, check: checkPart };

// ---------------------------------------------------------------------------
// Elementary
// ---------------------------------------------------------------------------

const COIN_FACE = { 0: "🙂 Heads (0)", 1: "🙃 Tails (1)" };

// Your coin vs. the magic coin (one qubit with an H gate; heads is 0).
function coinRace(el, spec, ctx) {
  let heads = 0, tails = 0;
  const headsIn = numberInput("🙂 Heads", { min: 0, max: 100, value: 0, onInput: (v) => { heads = v ?? 0; sync(); } });
  const tailsIn = numberInput("🙃 Tails", { min: 0, max: 100, value: 0, onInput: (v) => { tails = v ?? 0; sync(); } });
  const pretend = button("No coin? Flip a pretend one 10 times", () => {
    heads = 0;
    for (let i = 0; i < 10; i++) if (Math.random() < 0.5) heads++;
    tails = 10 - heads;
    headsIn.input.value = heads;
    tailsIn.input.value = tails;
    sync();
  });
  const spin = button("", spinIt, { primary: true });
  const hint = h("p", { class: "qp-muted" }, "Type your coin's results (or use the pretend coin), then spin the magic coin.");
  const out = live();
  let result = null;

  function total() { return Math.max(0, Math.floor(heads)) + Math.max(0, Math.floor(tails)); }
  function sync() {
    spin.textContent = `Spin the magic coin ${total()} times! 🪙`;
    spin.disabled = total() === 0;
  }
  function spinIt() {
    const spins = total();
    const counts = sampleCounts(1, [["h", 0]], spins);
    result = { spins, magicHeads: counts["0"], magicTails: counts["1"], heads: Math.floor(heads), tails: Math.floor(tails) };
    show();
    ctx.done();
  }
  function show() {
    const r = result;
    hint.hidden = true;
    mount(out,
      barChart([
        { label: "Your heads", value: r.heads, color: "var(--qp-state0)" },
        { label: "Your tails", value: r.tails, color: "var(--qp-state1)" },
        { label: "Magic heads", value: r.magicHeads, color: "var(--qp-state0)" },
        { label: "Magic tails", value: r.magicTails, color: "var(--qp-state1)" },
      ], { title: `Your coin vs. the magic coin (${r.spins} spins)` }),
      md(`Magic coin: **${r.magicHeads}** heads and **${r.magicTails}** tails out of ${r.spins} spins.`));
  }
  sync();
  mount(el, doneNote(ctx), h("div", { class: "qp-aa-controls" }, headsIn, tailsIn, pretend), spin, hint, out);
}

// Your coin is qubit 0 (the right-hand bit of each result), your friend's is qubit 1.
const PARTNER_MODES = {
  "Partner coins (linked)": [["h", 0], ["cx", 0, 1]],
  "Ordinary coins (not linked)": [["h", 0], ["h", 1]],
};
const PARTNER = "Partner coins (linked)";

// [your coin, your friend's coin] from one shot of the mode's circuit.
function coinPair(mode) {
  const counts = sampleCounts(2, PARTNER_MODES[mode], 1);
  const outcome = Object.keys(counts).find((o) => counts[o]);
  return [outcome[1], outcome[0]];
}

function partnerGame(el, spec, ctx) {
  const modes = Object.keys(PARTNER_MODES);
  const needed = spec.rounds ?? 5;
  const rounds = [];
  let mode = modes[0];
  let pair = null; // [mode, mine, friend]
  let guess = null;
  const modeGroup = radioGroup({ legend: "Which coins?", options: modes, horizontal: true, value: mode,
    onChange: (v) => { mode = v; draw(); } });
  const play = live();
  const tableBox = live();
  const progress = h("p", { class: "qp-muted", "aria-live": "polite" });
  const win = live();
  let finished = false;

  function draw() {
    if (pair === null || pair[0] !== mode) {
      pair = null;
      const last = rounds[rounds.length - 1];
      const lastNote = last
        ? md(`Last round: your coin ${COIN_FACE[last.mine]}, your friend's coin ${COIN_FACE[last.friend]}. `
          + `${last.mine === last.friend ? "The coins **matched**." : "The coins **didn't match**."} `
          + `${last.guess === last.friend ? "You guessed right! 🎉" : "Not this time."}`)
        : null;
      mount(play, lastNote, button("🪙 Make a new pair and peek at YOUR coin", () => {
        pair = [mode, ...coinPair(mode)];
        guess = null;
        draw();
      }, { primary: true }));
    } else {
      guess = null;
      const reveal = button("Reveal my friend's coin", () => {
        rounds.push({ mode: pair[0], mine: pair[1], friend: pair[2], guess });
        pair = null;
        draw();
        score();
      }, { disabled: true });
      const guessGroup = radioGroup({ legend: "What will your friend's coin show?", options: [
        { label: COIN_FACE[0], value: "0" }, { label: COIN_FACE[1], value: "1" }], horizontal: true,
      onChange: (v) => { guess = v; reveal.disabled = false; } });
      mount(play, md(`Your coin: **${COIN_FACE[pair[1]]}**. Your friend's coin is still hidden. 🤫`), guessGroup, reveal);
    }
  }

  function score() {
    if (rounds.length) {
      mount(tableBox, table(["Coins", "Rounds", "Coins matched", "Your right guesses"],
        modes.map((m) => [m, rounds.filter((r) => r.mode === m)]).filter(([, rs]) => rs.length).map(([m, rs]) => [
          m, rs.length, rs.filter((r) => r.mine === r.friend).length, rs.filter((r) => r.guess === r.friend).length])));
    }
    const partner = rounds.filter((r) => r.mode === PARTNER);
    if (partner.length < needed) {
      mount(progress, `Partner rounds played: ${partner.length} of ${needed}.`);
      return;
    }
    mount(progress);
    mount(win, feedback("success", `Partner coins matched in all ${partner.length} rounds, so peeking at your coin tells you your friend's. `
      + "That's entanglement! Ordinary coins only match about half the time."));
    if (!finished) { finished = true; ctx.done(); }
  }

  draw();
  score();
  mount(el, doneNote(ctx), modeGroup, play, tableBox, progress, win);
}

// ---------------------------------------------------------------------------
// Proficient
// ---------------------------------------------------------------------------

const PERCENT_ROUNDS = [
  { label: "Round 1: the H-gate coin, 100 shots", theta: Math.PI / 2, shots: 100 },
  { label: "Round 2: a lopsided coin, RY(60°), 200 shots", theta: Math.PI / 3, shots: 200 },
];

function percentChallenge(el, spec, ctx) {
  const solved = PERCENT_ROUNDS.map(() => false);
  let finished = false;
  const rounds = PERCENT_ROUNDS.map((rnd, r) => {
    let ones = null;
    let answer = null;
    const title = h("p", {});
    const body = live();
    const showTitle = () => mount(title, h("b", {}, rnd.label), solved[r] ? " ✅" : "");

    function check() {
      if (ones === null || answer === null) { mount(result); return; }
      const exact = (100 * ones) / rnd.shots;
      if (Math.abs(answer - exact) <= 0.5) {
        const theory = pct(Math.sin(rnd.theta / 2) ** 2);
        mount(result, feedback("success", `Right: ${ones} ÷ ${rnd.shots} × 100 = ${pct(ones / rnd.shots)}. Theory predicts ${theory}.`));
        solved[r] = true;
        showTitle();
        if (!finished && solved.every(Boolean)) { finished = true; ctx.done(); }
      } else {
        mount(result, feedback("warning", "Not quite. Divide the number of 1s by the number of shots, then multiply by 100."));
      }
    }
    const result = live();
    const input = numberInput("What percent of the shots were 1?", { min: 0, max: 100, step: 0.5, onInput: (v) => { answer = v; check(); } });
    const run = button("Run it", () => {
      ones = sampleCounts(1, [["ry", rnd.theta, 0]], rnd.shots)["1"];
      mount(body, md(`Out of **${rnd.shots}** shots you got **${ones}** ones and **${rnd.shots - ones}** zeros.`), input, result);
      check();
    });
    showTitle();
    return h("div", { class: "qp-aa-block" }, title, run, body);
  });
  mount(el, doneNote(ctx), rounds);
}

// None if the circuit built from `picks` meets `challenge`, otherwise a hint.
function challengeProblem(challenge, qubits, menu, picks) {
  const used = picks.filter((p) => menu[p]);
  const ops = used.map((p) => menu[p]);
  if (challenge.only && used.some((p) => !challenge.only.includes(p))) {
    return `For this challenge, use only ${challenge.only.join(" and ")}.`;
  }
  if (used.length < (challenge.min_gates ?? 0)) return `Use at least ${challenge.min_gates} gates for this challenge.`;
  if (challenge.probs) {
    const probs = idealProbabilities(qubits, ops);
    if (Object.entries(probs).some(([o, p]) => Math.abs(p - (challenge.probs[o] ?? 0)) > 1e-9)) {
      const target = byOutcome(challenge.probs).map(([o, p]) => `${o} → ${pct(p)}`).join(", ");
      return `Not yet. The target is ${target}.`;
    }
  }
  if (challenge.state) {
    // Equal up to a global phase: |<target|state>|^2 = 1.
    const amps = runCircuit(qubits, ops).amplitudes();
    let re = 0, im = 0;
    challenge.state.forEach((t, k) => {
      const tr = t.re ?? t, ti = t.im ?? 0;
      re += tr * amps[k].re + ti * amps[k].im;
      im += tr * amps[k].im - ti * amps[k].re;
    });
    if (Math.abs(re * re + im * im - 1) > 1e-9) return "Not yet: the final state isn't the target state. Check the amplitudes below.";
  }
  return null;
}

function stateTable(qubits, ops) {
  const amps = runCircuit(qubits, ops).amplitudes();
  return table(["Basis state", "Amplitude", "Probability"], outcomes(qubits).map((o, k) => [
    `|${o}⟩`,
    signed(amps[k].re) + (Math.abs(amps[k].im) > 1e-9 ? `${signed(amps[k].im)}i` : ""),
    (amps[k].re ** 2 + amps[k].im ** 2).toFixed(4),
  ]));
}

const ONE_QUBIT_PREDICT = ["Always 0", "Always 1", "About half 0, half 1"];

function oneQubitPrediction(probs) {
  if (probs["0"] > 0.999) return 0;
  if (probs["1"] > 0.999) return 1;
  return 2;
}

function circuitBuilder(el, spec, ctx) {
  const { qubits, menu, challenges } = spec;
  const names = Object.keys(menu);
  const picks = Array.from({ length: spec.slots }, () => names[0]);
  const solved = new Set();
  let current = 0;
  let prediction = qubits === 1 ? null : [];
  let result = null; // { picks, counts }
  let finished = false;

  const list = h("ul", { class: "qp-aa-checklist", "aria-live": "polite" });
  const drawList = () => mount(list, challenges.map((c, i) => h("li", {}, solved.has(i) ? "✅ " : "⬜ ", c.label)));
  const diagram = h("div", {});
  const code = h("div", {});
  const out = live();

  function ops() { return picks.filter((p) => menu[p]).map((p) => menu[p]); }

  function drawCircuit() {
    mount(diagram, circuitDiagram(qubits, ops(), { labels: qubits === 1 ? ["qubit"] : null }));
    if (spec.show_code) mount(code, codeBlock(circuitCode(qubits, ops(), 1000)));
  }

  // The results area: shown only for the circuit that was last run.
  function drawResult() {
    if (!result || result.picks.join("\u0001") !== picks.join("\u0001")) { mount(out); return; }
    const probs = idealProbabilities(qubits, ops());
    const parts = [countsChart(result.counts, { title: "Results from 1000 shots" })];
    if (qubits === 1 && prediction !== null) {
      const expected = oneQubitPrediction(probs);
      parts.push(md(prediction === expected ? "✅ Your prediction matches the theory."
        : `❌ Theory says **${ONE_QUBIT_PREDICT[expected]}**. Compare that with your results.`));
    } else if (qubits > 1 && prediction.length) {
      const support = outcomes(qubits).filter((o) => probs[o] > 1e-9);
      parts.push(md([...prediction].sort().join() === support.join() ? "✅ Your prediction matches the theory."
        : `❌ Theory says only **${support.join(", ")}** can appear.`));
    }
    if (spec.show_state) parts.push(stateTable(qubits, ops()));
    const problem = challengeProblem(challenges[current], qubits, menu, picks);
    if (problem === null) {
      solved.add(current);
      drawList();
      parts.push(feedback("success", `Challenge solved: ${challenges[current].label}!`));
    } else {
      parts.push(feedback("info", problem));
    }
    mount(out, parts);
    if (!finished && solved.size === challenges.length) { finished = true; ctx.done(); }
  }

  const slots = h("div", { class: "qp-aa-slots" }, picks.map((_, s) =>
    plainSelect(`Gate ${s + 1}`, names, (k) => { picks[s] = names[k]; drawCircuit(); drawResult(); })));
  const working = challenges.length > 1
    ? radioGroup({ legend: "Working on", options: challenges.map((c, i) => ({ label: c.label, value: i })), horizontal: true, value: 0,
      onChange: (v) => { current = v; drawResult(); } })
    : null;
  const predictor = qubits === 1
    ? radioGroup({ legend: "Your prediction", options: ONE_QUBIT_PREDICT.map((label, i) => ({ label, value: i })), horizontal: true,
      onChange: (v) => { prediction = v; drawResult(); } })
    : checkGroup("Your prediction: which results will appear?", outcomes(qubits), (o) => o,
      (v) => { prediction = v; drawResult(); });
  const run = button("Run 1000 shots", () => {
    result = { picks: [...picks], counts: sampleCounts(qubits, ops(), 1000) };
    drawResult();
  }, { primary: true });

  drawList();
  drawCircuit();
  mount(el, doneNote(ctx), list, working, slots, diagram, code, predictor, run, out);
}

// ---------------------------------------------------------------------------
// Erudite: foundations
// ---------------------------------------------------------------------------

const S2 = Math.SQRT1_2;
// label: amplitudes (alpha, beta) as {re, im}. Pr(1) = |beta|^2.
const BORN_STATES = [
  { label: String.raw`$\tfrac{\sqrt3}{2}|0\rangle + \tfrac12|1\rangle$`, amps: [{ re: Math.sqrt(3) / 2, im: 0 }, { re: 0.5, im: 0 }] },
  { label: String.raw`$\tfrac{1}{\sqrt2}|0\rangle - \tfrac{i}{\sqrt2}|1\rangle$`, amps: [{ re: S2, im: 0 }, { re: 0, im: -S2 }] },
  { label: String.raw`$\tfrac45|0\rangle - \tfrac{3i}{5}|1\rangle$`, amps: [{ re: 0.8, im: 0 }, { re: 0, im: -0.6 }] },
  { label: String.raw`$\tfrac13|0\rangle + \tfrac{2\sqrt2}{3}|1\rangle$`, amps: [{ re: 1 / 3, im: 0 }, { re: (2 * Math.SQRT2) / 3, im: 0 }] },
  { label: String.raw`$\tfrac{1+i}{2}|0\rangle + \tfrac{1}{\sqrt2}|1\rangle$`, amps: [{ re: 0.5, im: 0.5 }, { re: S2, im: 0 }] },
];

function bornRuleDrill(el, spec, ctx) {
  const needed = spec.needed ?? 3;
  const solved = new Set();
  const guesses = BORN_STATES.map(() => null);
  const results = BORN_STATES.map(() => null);
  let cur = 0;
  let shots = 100;
  let finished = false;
  const exact = (k) => BORN_STATES[k].amps[1].re ** 2 + BORN_STATES[k].amps[1].im ** 2;

  const count = h("p", { class: "qp-muted", "aria-live": "polite" });
  const drawCount = () => mount(count, `Solved ${Math.min(solved.size, needed)} of ${needed}.`);
  const verdict = live();
  const sample = live();

  const input = numberInput(String.raw`Your prediction for $\Pr(1)$`, { min: 0, max: 1, step: 0.01, onInput: (v) => { guesses[cur] = v; drawVerdict(); } });
  function drawVerdict() {
    const g = guesses[cur];
    if (g === null) { mount(verdict); return; }
    if (Math.abs(g - exact(cur)) <= 0.005) {
      mount(verdict, feedback("success", `Correct: $\\Pr(1) = |\\beta|^2 = ${exact(cur).toFixed(4)}$.`));
      solved.add(cur);
      drawCount();
      if (!finished && solved.size >= needed) { finished = true; ctx.done(); }
    } else {
      mount(verdict, feedback("warning", String.raw`Not quite. Take the absolute value of the $|1\rangle$ amplitude and square it.`));
    }
  }
  function drawSample() {
    const r = results[cur];
    if (!r) { mount(sample); return; }
    const f = r.ones / r.shots;
    mount(sample, md(`Measured frequency of 1: **${f.toFixed(3)}** (${r.ones} of ${r.shots} shots) · Born rule: **${exact(cur).toFixed(3)}** · `
      + `difference ${Math.abs(f - exact(cur)).toFixed(3)}`));
  }

  const stateGroup = radioGroup({ legend: "State", options: BORN_STATES.map((s, k) => ({ label: s.label, value: k })), value: 0,
    onChange: (v) => { cur = v; input.input.value = guesses[cur] ?? ""; drawVerdict(); drawSample(); } });
  const shotsGroup = radioGroup({ legend: "Shots", options: [10, 100, 1000].map((n) => ({ label: String(n), value: n })), value: 100,
    horizontal: true, onChange: (v) => { shots = v; } });
  const run = button("Sample it on the simulator", () => {
    const p1 = exact(cur);
    const ones = countsFrom([1 - p1, p1], 1, shots)["1"];
    results[cur] = { shots, ones };
    drawSample();
  });
  drawCount();
  mount(el, doneNote(ctx), count, stateGroup, input, verdict, shotsGroup, run, sample);
}

// Bitstrings typed in any format: '000, 001', '|010⟩ |011>', ...
const basisTokens = (text) => text.match(/[01]+/g) ?? [];

function basisList(el, spec, ctx) {
  const n = spec.qubits;
  const expected = 2 ** n;
  const out = live();
  const field = textInput({
    label: `All ${expected} basis states (separate them with spaces or commas)`,
    placeholder: `${outcomes(n).slice(0, 2).join(", ")}, …`,
    onInput: (text) => {
      const tokens = basisTokens(text);
      if (!tokens.length) { mount(out); return; }
      const wrong = [...new Set(tokens.filter((t) => t.length !== n))].sort();
      const goodList = tokens.filter((t) => t.length === n);
      const good = new Set(goodList);
      const repeats = goodList.length - good.size;
      const notes = [];
      if (wrong.length) notes.push(`each state has exactly ${n} bits, so ${wrong.join(", ")} can't be one`);
      if (repeats) notes.push("some states are listed more than once");
      if (good.size < expected) notes.push(`${expected - good.size} of the ${expected} are still missing`);
      if (notes.length) { mount(out, feedback("info", `Almost: ${notes.join("; ")}.`)); return; }
      mount(out, feedback("success", "All eight! In Qiskit's order the state vector entries are "
        + outcomes(n).map((o, i) => `|${o}⟩ = entry ${i}`).join(", ") + "."));
      ctx.done();
    },
  });
  mount(el, doneNote(ctx), field, out);
}

const PRODUCT_FACTORS = ["0", "1", "+", "-"];
const FACTOR_AMPS = { 0: [1, 0], 1: [0, 1], "+": [S2, S2], "-": [S2, -S2] };

// Amplitude of each basis state of the product state `labels` (leftmost label = highest qubit).
function productAmplitudes(labels) {
  return outcomes(labels.length).map((o) => [...o].reduce((acc, bit, j) => acc * FACTOR_AMPS[labels[j]][Number(bit)], 1));
}

function productStatePredict(el, spec, ctx) {
  const factors = ["0", "+", "0"]; // qubit 2, 1, 0
  const predictions = {}; // by labels
  const out = live();
  const latex = h("div", {});
  let boxes = null;
  const labels = () => factors.join("");

  function drawLatex() {
    mount(latex, md(`$$|${factors[0]}\\rangle \\otimes |${factors[1]}\\rangle \\otimes |${factors[2]}\\rangle$$`));
  }
  const selects = [2, 1, 0].map((q, i) => {
    const wrap = plainSelect(`Qubit ${q}`, PRODUCT_FACTORS.map((s) => `|${s}⟩`), (k) => {
      factors[i] = PRODUCT_FACTORS[k];
      wrap.sel.value = String(k);
      drawLatex();
      drawPredictor();
      mount(out);
    });
    wrap.sel.value = String(PRODUCT_FACTORS.indexOf(factors[i]));
    return wrap;
  });
  const predictorBox = h("div", {});
  function drawPredictor() {
    const key = labels();
    boxes = checkGroup("Basis states with a nonzero amplitude", outcomes(3), (o) => `|${o}⟩`, (v) => { predictions[key] = v; mount(out); });
    (predictions[key] ?? []).forEach((v) => { boxes.querySelector(`input[value="${v}"]`).checked = true; });
    mount(predictorBox, boxes);
  }

  function checkIt() {
    const key = labels();
    const amps = productAmplitudes(key);
    const support = outcomes(3).filter((o, k) => Math.abs(amps[k]) > 1e-9);
    const prediction = [...(predictions[key] ?? [])].sort();
    if (prediction.join() !== support.join()) {
      mount(out, feedback("warning", "Not quite. Expand the product one qubit at a time: |+⟩ and |−⟩ each split into a |0⟩ part and a |1⟩ part."));
      return;
    }
    const parts = [feedback("success", `Correct: ${support.map((o) => `|${o}⟩`).join(", ")}. Here are the amplitudes from the simulator.`),
      table(["Basis state", "Amplitude"], support.map((o) => [`|${o}⟩`, signed(amps[parseInt(o, 2)])]))];
    if (![...key].some((s) => s === "+" || s === "-")) {
      parts.push(feedback("info", "Now try it with at least one |+⟩ or |−⟩ factor, so more than one basis state appears."));
      mount(out, parts);
      return;
    }
    mount(out, parts);
    ctx.done();
  }

  drawLatex();
  drawPredictor();
  mount(el, doneNote(ctx), h("div", { class: "qp-aa-slots" }, selects), latex, predictorBox,
    button("Check my prediction", checkIt, { primary: true }), out);
}

// ---------------------------------------------------------------------------
// Erudite: entanglement
// ---------------------------------------------------------------------------

const BELL_RECIPES = {
  "φ⁺": [["h", 0], ["cx", 0, 1]],
  "φ⁻": [["h", 0], ["cx", 0, 1], ["z", 0]],
  "ψ⁺": [["h", 0], ["cx", 0, 1], ["x", 0]],
  "ψ⁻": [["h", 0], ["cx", 0, 1], ["z", 0], ["x", 0]],
};
const BELL_SHOTS = [10, 100, 1000];

// Fractions of the tracked outcome, five runs at each shot count, as an SVG (log x axis, dotted theory line).
function bellChart(fractions, tracked, title) {
  const W = 480, H = 240, left = 52, right = 16, top = 16, bottom = 44;
  const x = (s) => left + ((Math.log10(s) - 0.7) / 2.6) * (W - left - right); // 10^0.7 .. 10^3.3
  const y = (f) => top + (1 - f) * (H - top - bottom);
  let svg = `<line class="qp-chart-axis" x1="${left}" x2="${W - right}" y1="${y(0)}" y2="${y(0)}"/>`
    + `<line class="qp-chart-axis" x1="${left}" x2="${left}" y1="${y(0)}" y2="${y(1)}"/>`
    + `<line class="qp-aa-theory" x1="${left}" x2="${W - right}" y1="${y(0.5)}" y2="${y(0.5)}"/>`
    + `<text class="qp-chart-label qp-aa-end" x="${W - right}" y="${y(0.5) - 5}">theory 0.5</text>`;
  [0, 0.5, 1].forEach((f) => { svg += `<text class="qp-chart-label qp-aa-end" x="${left - 6}" y="${y(f) + 4}">${f}</text>`; });
  BELL_SHOTS.forEach((s, i) => {
    svg += `<text class="qp-chart-label" x="${x(s)}" y="${H - 22}">${s}</text>`;
    fractions[s].forEach((f) => { svg += `<circle class="qp-aa-dot qp-aa-dot${i}" cx="${x(s)}" cy="${y(f)}" r="6"/>`; });
  });
  svg += `<text class="qp-chart-label" x="${(left + W - right) / 2}" y="${H - 4}">Shots per run (log scale)</text>`;
  const summary = `${title}. Fraction of ${tracked} per run: ` + BELL_SHOTS.map((s) => `${s} shots: ${fractions[s].map((f) => f.toFixed(2)).join(", ")}`).join("; ");
  return h("figure", { class: "qp-chart" }, h("figcaption", {}, title),
    h("div", { role: "img", "aria-label": summary, html: `<svg viewBox="0 0 ${W} ${H}" width="100%" preserveAspectRatio="xMidYMid meet">${svg}</svg>` }));
}

function bellStatistics(el, spec, ctx) {
  let name = Object.keys(BELL_RECIPES)[0];
  let result = null; // { name, runs }
  let finished = false;
  const out = live();

  function draw() {
    if (!result || result.name !== name) { mount(out); return; }
    const ops = BELL_RECIPES[name];
    const probs = idealProbabilities(2, ops);
    const support = outcomes(2).filter((o) => probs[o] > 1e-9);
    const tracked = support[0];
    const runs = result.runs;
    const fractions = Object.fromEntries(BELL_SHOTS.map((s) => [s, runs[s].map((r) => r[tracked] / s)]));
    const impossible = BELL_SHOTS.reduce((sum, s) => sum + runs[s].reduce((a, r) =>
      a + outcomes(2).filter((o) => !support.includes(o)).reduce((b, o) => b + r[o], 0), 0), 0);
    const total = 5 * BELL_SHOTS.reduce((a, b) => a + b, 0);
    mount(out,
      bellChart(fractions, tracked, `${name}: five runs at each shot count`),
      table(["Shots", `Fractions of ${tracked} in the 5 runs`, "Spread (max − min)"], BELL_SHOTS.map((s) => [
        s, fractions[s].map((f) => f.toFixed(2)).join(", "),
        (Math.max(...fractions[s]) - Math.min(...fractions[s])).toFixed(3)])),
      md(`Outcomes outside {${support.join(", ")}} appeared **${impossible}** times in ${total} shots.`));
    if (!finished) { finished = true; ctx.done(); }
  }

  const group = radioGroup({ legend: "Bell state", options: Object.keys(BELL_RECIPES), horizontal: true, value: name,
    onChange: (v) => { name = v; draw(); } });
  const run = button("Run 5 times each at 10, 100 and 1000 shots", () => {
    const ops = BELL_RECIPES[name];
    const runs = {};
    BELL_SHOTS.forEach((s) => { runs[s] = Array.from({ length: 5 }, () => sampleCounts(2, ops, s)); });
    result = { name, runs };
    draw();
  }, { primary: true });
  mount(el, doneNote(ctx), group, run, out);
}

export const WIDGETS = {
  coin_race: coinRace,
  partner_game: partnerGame,
  percent_challenge: percentChallenge,
  circuit_builder: circuitBuilder,
  born_rule_drill: bornRuleDrill,
  basis_list: basisList,
  product_state_predict: productStatePredict,
  bell_statistics: bellStatistics,
};
