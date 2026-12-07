// Quiz & Games (#/quiz): the level's quiz, with the reason behind every answer, and a mini-game
// (app.py "Quiz & Games" page).

import { LEVELS, ERUDITE_TRACKS, QUIZZES, XP } from "../../data/content.js";
import { h, mount, pageHeader, button, feedback, radioGroup, uniqueId, mdInline } from "../ui.js";
import * as store from "../state.js";

// A labelled <select>; options are strings. onChange(value).
function choice(label, options, value, onChange) {
  const id = uniqueId("quiz-select");
  const sel = h("select", { id }, options.map((o) => h("option", { value: o, selected: o === value }, o)));
  sel.addEventListener("change", () => onChange(sel.value));
  return h("div", { class: "qp-field" }, h("label", { for: id }, label), sel);
}

// The quiz form for one set of questions. quizKey names the XP tokens (quiz:<key>:<n>).
function quizForm(items, quizKey, quizLevel) {
  const answers = items.map(() => null);
  const result = h("div", { "aria-live": "polite" });
  const groups = items.map((item, k) => {
    const g = radioGroup({
      legend: `${k + 1}. ${item.q}`, options: item.options.map((label, i) => ({ label, value: i })),
      onChange: (v) => { answers[k] = v; },
    });
    g.classList.add("qp-quiz-q");
    return g;
  });

  const submit = () => {
    const left = answers.filter((a) => a === null).length;
    if (left) {
      mount(result, feedback("warning", `Answer all ${items.length} questions before submitting (${left} left).`));
      return;
    }
    const details = items.map((item, k) => ({ question: item.q, correct: answers[k] === item.answer, explanation: item.why }));
    const correct = details.filter((d) => d.correct).length;
    store.recordQuiz({ level: quizLevel, correct, score_pct: (100 * correct) / items.length });
    let gained = 0;
    details.forEach((d, k) => { if (d.correct) gained += store.awardOnce(`quiz:${quizKey}:${k + 1}`, XP.quiz); });
    mount(result,
      h("div", { class: "qp-quiz-score" }, h("span", { class: "qp-muted" }, "Quiz score"),
        h("b", {}, `${correct}/${items.length}`), gained ? h("span", {}, `+${gained} XP`) : null),
      h("p", { class: "qp-muted" }, `Each question earns ${XP.quiz} XP the first time you answer it correctly.`),
      details.map((d) => (d.correct
        ? feedback("success", `✓ ${d.question} — ${d.explanation}`)
        : feedback("error", `Review: ${d.question} — ${d.explanation}`))));
  };

  return h("form", { onsubmit: (e) => { e.preventDefault(); submit(); } },
    groups, button("Submit quiz", submit, { primary: true, cls: "qp-quiz-block" }), result);
}

// Elementary mini-game: guess the winner of 10 coin spins.
function spinGame() {
  let guess = "Heads";
  const out = h("div", { "aria-live": "polite" });
  const spin = () => {
    let heads = 0;
    for (let i = 0; i < 10; i++) if (Math.random() < 0.5) heads += 1;
    const tails = 10 - heads;
    const winner = heads > tails ? "Heads" : tails > heads ? "Tails" : "It'll be close!";
    mount(out, h("p", {}, `Result: 🙂 Heads ${heads} — Tails ${tails} 🙃`),
      guess === winner
        ? feedback("success", "Nice guess! Quantum coins are random, so that's a fun coincidence.")
        : feedback("info", "No match this time — that's expected, since each spin is random."));
  };
  return h("section", { class: "qp-quiz-game" },
    h("h2", {}, "Spin-the-Qubit mini-game"),
    h("p", {}, "Guess which side you think will win, then spin 10 magic coins and see who was right — you or chance!"),
    choice("Your guess: which side wins?", ["Heads", "Tails", "It'll be close!"], guess, (v) => { guess = v; }),
    button("Spin 10 coins", spin, { cls: "qp-quiz-block" }), out);
}

// Proficient and Erudite mini-game: pick the gate that does the job.
const SOLUTIONS = { "Turn |0> into |1>": "X", "Create equal probabilities from |0>": "H", "Add a phase flip to |1>": "Z" };

function gateGame() {
  let challenge = Object.keys(SOLUTIONS)[0], gate = "X";
  const out = h("div", { "aria-live": "polite" });
  const check = () => {
    const solution = SOLUTIONS[challenge];
    mount(out, gate === solution
      ? feedback("success", "Correct. The selected gate matches the target transformation.")
      : feedback("warning", `Try again. The best match is the ${solution} gate.`));
  };
  return h("section", { class: "qp-quiz-game" },
    h("h2", {}, "Gate-matching mini-game"),
    h("div", { class: "qp-quiz-row" },
      choice("Target transformation", Object.keys(SOLUTIONS), challenge, (v) => { challenge = v; mount(out); }),
      choice("Choose a gate", ["X", "H", "Z"], gate, (v) => { gate = v; mount(out); })),
    button("Check gate", check, { cls: "qp-quiz-block" }), out);
}

export function render(root, { level }) {
  let quizLevel = level;
  let track = ERUDITE_TRACKS[0];
  const body = h("div");

  const draw = () => {
    let items = QUIZZES[quizLevel], quizKey = quizLevel;
    const parts = [];
    if (quizLevel === "Erudite") {
      parts.push(radioGroup({
        legend: "Quiz track", horizontal: true, value: track, options: ERUDITE_TRACKS.map((t) => ({ label: t, value: t })),
        onChange: (v) => { track = v; draw(); },
      }));
      items = QUIZZES.Erudite[track];
      quizKey = `Erudite_${track}`;
    }
    mount(body, parts, quizForm(items, quizKey, quizLevel), quizLevel === "Elementary" ? spinGame() : gateGame());
  };

  mount(root, h("div", {},
    pageHeader("Quizzes and mini-games", "Check understanding immediately and turn practice into an active learning loop."),
    choice("Quiz level", LEVELS, quizLevel, (v) => { quizLevel = v; draw(); }),
    body));
  draw();
}
